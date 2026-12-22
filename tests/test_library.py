import base64
import shutil
import subprocess

import pytest
from fastapi.testclient import TestClient
from mutagen.flac import Picture
from mutagen.oggopus import OggOpus

from app import create_app
from library import Library

PNG = base64.b64decode(
    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg==")


@pytest.fixture(scope="module")
def silence(tmp_path_factory):
    path = tmp_path_factory.mktemp("audio") / "silence.opus"
    subprocess.run(["ffmpeg", "-loglevel", "error", "-f", "lavfi", "-i", "anullsrc=r=48000",
                    "-t", "0.1", "-c:a", "libopus", str(path)], check=True)
    return path


@pytest.fixture
def add(tmp_path, silence):
    def _add(relative, cover=None, mime="image/png", **tags):
        path = tmp_path / "music" / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(silence, path)
        audio = OggOpus(path)
        audio.delete()
        audio.update(tags)
        if cover:
            picture = Picture()
            picture.data, picture.mime, picture.type = cover, mime, 3
            audio["metadata_block_picture"] = [base64.b64encode(picture.write()).decode()]
        audio.save()
        return path
    return _add


def test_albums_come_from_tags(tmp_path, add):
    add("Kanal/Folder/01.opus", artist="Modrzew", album="Nocny kurs", title="Świt")
    add("Kanal/Folder/02.opus", artist="Modrzew", album="Nocny kurs", title="Bruk")
    [album] = Library(tmp_path / "music").albums()
    assert (album["artist"], album["title"], album["cover"]) == ("Modrzew", "Nocny kurs", False)
    assert album["tracks"] == ["Bruk", "Świt"]


def test_without_tags_folder_and_file_names_are_used(tmp_path, add):
    add("Lena Far/Przypływ/Fala.opus")
    [album] = Library(tmp_path / "music").albums()
    assert (album["artist"], album["title"], album["tracks"]) == ("Lena Far", "Przypływ", ["Fala"])


def test_damaged_and_unfinished_files(tmp_path, add):
    folder = add("A/B/dobry.opus", title="Dobry").parent
    (folder / "zepsuty.opus").write_bytes(b"to nie jest audio")
    (folder / "w trakcie.temp.opus").write_bytes(b"")
    (folder / "okladka.png").write_bytes(PNG)
    [album] = Library(tmp_path / "music").albums()
    assert album["tracks"] == ["Dobry", "zepsuty"]


def test_missing_folder_is_empty_collection(tmp_path):
    assert Library(tmp_path / "nie ma").albums() == []


def test_new_files_appear_without_restart(tmp_path, add):
    library = Library(tmp_path / "music")
    add("A/Jeden/x.opus")
    assert len(library.albums()) == 1
    add("A/Dwa/y.opus")
    assert [a["title"] for a in library.albums()] == ["Dwa", "Jeden"]


def test_cover(tmp_path, add):
    add("A/B/x.opus", cover=PNG)
    library = Library(tmp_path / "music")
    [album] = library.albums()
    assert album["cover"] and library.cover(album["id"]) == (PNG, "image/png")


def test_cover_of_unexpected_type_is_ignored(tmp_path, add):
    add("A/B/x.opus", cover=b"<svg onload=alert(1)>", mime="image/svg+xml")
    library = Library(tmp_path / "music")
    [album] = library.albums()
    assert not album["cover"] and library.cover(album["id"]) is None


@pytest.fixture
def client(tmp_path):
    def _client(source="127.0.0.1"):
        app = create_app(lambda urls, progress: 0, tmp_path / "jobs.db", stream_seconds=0,
                         password_file=tmp_path / "none", library_root=tmp_path / "music")
        return TestClient(app, base_url="http://127.0.0.1", client=(source, 50000))
    return _client


def test_library_and_cover_api(client, add):
    add("A/B/x.opus", cover=PNG)
    with client() as c:
        [album] = c.get("/library").json()
        cover = c.get(f"/cover/{album['id']}")
        assert cover.content == PNG and cover.headers["content-type"] == "image/png"
        assert cover.headers["x-content-type-options"] == "nosniff"
        assert c.get("/cover/..%2F..%2Fetc%2Fpasswd").status_code == 404


@pytest.mark.parametrize("path", ["/", "/app.css", "/app.js", "/font.ttf", "/library", "/cover/x"])
def test_new_routes_need_login_from_network(client, path):
    with client(source="192.168.20.50") as c:
        assert c.get(path).status_code == 403


@pytest.mark.parametrize("path", ["/", "/app.css", "/app.js", "/font.ttf"])
def test_page_files_are_served(client, path):
    with client() as c:
        assert c.get(path).status_code == 200
