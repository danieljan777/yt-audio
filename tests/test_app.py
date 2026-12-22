import json
import time

import pytest
from fastapi.testclient import TestClient

from app import create_app

URL = "https://www.youtube.com/watch?v=jNQXAC9IVRw"


@pytest.fixture
def client(tmp_path):
    def _client(download=lambda urls, progress: 0, base="http://127.0.0.1", password=None, source="127.0.0.1"):
        secret = tmp_path / "password"
        if password:
            secret.write_text(password + "\n")
        app = create_app(download, tmp_path / "jobs.db", stream_seconds=0, password_file=secret)
        return TestClient(app, base_url=base, client=(source, 50000))
    return _client


def test_post_job_then_get_done(client):
    with client() as c:
        created = c.post("/jobs", json={"url": URL})
        assert created.status_code == 202
        job_id = created.json()["job_id"]
        for _ in range(100):
            job = c.get(f"/jobs/{job_id}").json()
            if job["status"] == "done":
                break
            time.sleep(0.01)
        assert job == {"id": job_id, "url": URL, "status": "done", "error": None,
                       "progress": None, "title": None, "album": None}


def test_rejects_non_youtube_url(client):
    with client() as c:
        assert c.post("/jobs", json={"url": "file:///etc/passwd"}).status_code == 422


def test_unknown_job_is_404(client):
    with client() as c:
        assert c.get("/jobs/nie-ma").status_code == 404


def test_rejects_foreign_host_header(client):
    with client(base="http://evil.example") as c:
        assert c.get("/jobs/x").status_code == 400


def test_post_several_urls(client):
    with client() as c:
        res = c.post("/jobs", json={"urls": [URL, "https://youtu.be/b", "https://youtu.be/c"]})
        assert res.status_code == 202
        assert len(res.json()["job_ids"]) == 3


def test_post_without_urls_is_422(client):
    with client() as c:
        assert c.post("/jobs", json={}).status_code == 422


def test_index_page(client):
    with client() as c:
        res = c.get("/")
        assert res.status_code == 200
        assert "<textarea" in res.text


def test_events_stream_sends_job_list(client):
    with client() as c:
        job_id = c.post("/jobs", json={"url": URL}).json()["job_id"]
        res = c.get("/events")
        assert res.headers["content-type"].startswith("text/event-stream")
        data = next(l for l in res.text.splitlines() if l.startswith("data: "))
        assert [j["id"] for j in json.loads(data[6:])] == [job_id]


@pytest.mark.parametrize("path", ["/", "/events", "/jobs/x"])
def test_password_protects_every_page(client, path):
    with client(password="tajne") as c:
        res = c.get(path)
        assert res.status_code == 401
        assert res.headers["www-authenticate"].startswith("Basic")


def test_wrong_password_cannot_add_job(client):
    with client(password="tajne") as c:
        assert c.post("/jobs", json={"url": URL}, auth=("dj", "zle")).status_code == 401


def test_right_password_works(client):
    with client(password="tajne") as c:
        assert c.post("/jobs", json={"url": URL}, auth=("dj", "tajne")).status_code == 202
        assert c.get("/", auth=("ktokolwiek", "tajne")).status_code == 200


@pytest.mark.parametrize("path", ["/docs", "/openapi.json"])
def test_no_unprotected_docs(client, path):
    with client(password="tajne") as c:
        assert c.get(path).status_code == 404


LAN = "http://192.168.20.210"


def test_without_password_network_clients_are_refused(client):
    with client(source="192.168.20.50") as c:  # nawet z podrobionym Host: 127.0.0.1
        assert c.get("/").status_code == 403


def test_lan_address_needs_setting(client, monkeypatch):
    monkeypatch.delenv("YT_AUDIO_LAN_HOST", raising=False)
    with client(base=LAN, password="tajne", source="192.168.20.50") as c:
        assert c.get("/", auth=("dj", "tajne")).status_code == 400


def test_lan_address_with_password(client, monkeypatch):
    monkeypatch.setenv("YT_AUDIO_LAN_HOST", "192.168.20.210")
    with client(base=LAN, password="tajne", source="192.168.20.50") as c:
        assert c.get("/").status_code == 401
        assert c.get("/", auth=("dj", "tajne")).status_code == 200


def playlist_app(tmp_path, fetch):
    app = create_app(lambda urls, progress, album=None: 0, tmp_path / "jobs.db", stream_seconds=0,
                     password_file=tmp_path / "none", list_playlist=fetch)
    return TestClient(app, base_url="http://127.0.0.1", client=("127.0.0.1", 50000))


def test_playlist_is_listed(tmp_path):
    data = {"title": "Lato", "entries": [{"url": URL, "title": "A"}]}
    with playlist_app(tmp_path, lambda url: data) as c:
        res = c.get("/playlist", params={"url": "https://www.youtube.com/playlist?list=PL1"})
        assert res.json() == data


def test_playlist_rejects_other_sites(tmp_path):
    with playlist_app(tmp_path, lambda url: pytest.fail("nie powinno pobierać")) as c:
        assert c.get("/playlist", params={"url": "http://192.168.20.1/"}).status_code == 422


def test_playlist_error_is_reported(tmp_path):
    def boom(url):
        raise RuntimeError("brak sieci")

    with playlist_app(tmp_path, boom) as c:
        res = c.get("/playlist", params={"url": URL})
        assert (res.status_code, res.json()["detail"]) == (502, "brak sieci")


def test_job_keeps_album(client):
    with client() as c:
        job_id = c.post("/jobs", json={"urls": [URL], "album": "Lato"}).json()["job_id"]
        assert c.get(f"/jobs/{job_id}").json()["album"] == "Lato"


def mine_app(tmp_path, fetch):
    app = create_app(lambda urls, progress: 0, tmp_path / "jobs.db", stream_seconds=0,
                     password_file=tmp_path / "none", list_mine=fetch)
    return TestClient(app, base_url="http://127.0.0.1", client=("127.0.0.1", 50000))


def test_my_playlists_are_listed(tmp_path):
    data = [{"title": "Lato", "url": "https://www.youtube.com/playlist?list=PL1"}]
    with mine_app(tmp_path, lambda: data) as c:
        assert c.get("/playlists").json() == data


@pytest.mark.parametrize("error, code", [(ValueError("włącz cookies"), 422), (RuntimeError("sieć"), 502)])
def test_my_playlists_errors(tmp_path, error, code):
    def boom():
        raise error

    with mine_app(tmp_path, boom) as c:
        res = c.get("/playlists")
        assert (res.status_code, res.json()["detail"]) == (code, str(error))
