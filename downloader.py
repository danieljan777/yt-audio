"""Pobieranie najlepszej ścieżki audio z YouTube bez ponownego kodowania."""
import os
import re
import sys
from pathlib import Path

from yt_dlp import YoutubeDL
from yt_dlp.postprocessor import PostProcessor

LIBRARY = Path.home() / "Muzyka"
ARCHIVE = Path(__file__).resolve().parent / "data" / "archive.txt"

FORMAT = (
    "bestaudio[acodec=opus][format_id!*=drc]"
    "/bestaudio[ext=m4a][format_id!*=drc]"
    "/bestaudio[format_id!*=drc]"
    "/bestaudio"
)
TEMPLATE = "%(artist,uploader)s/%(album,playlist_title|Singles)s/%(title)s.%(ext)s"

# dopiski typu "(Official Video)" czy "[4K]"; "(Extended Mix)" i podobne zostają
NOISE = re.compile(r"\s*[(\[][^()\[\]]*\b(official|video|audio|lyrics?|visuali[sz]er|hd|4k)\b[^()\[\]]*[)\]]",
                   re.IGNORECASE)


class FillTags(PostProcessor):
    """Uzupełnia artist i title z nazwy filmu "Artysta - Utwór" oraz brakujący album."""

    def run(self, info):
        if not info.get("artist") and not info.get("artists"):
            parts = re.split(r"\s+[-–—]\s+", NOISE.sub("", info.get("title") or "").strip(), maxsplit=1)
            if len(parts) == 2 and all(parts):
                info["artist"], info["title"] = parts
        # bez tagu album odtwarzacze pokazują "Unknown Album"
        info["album"] = info.get("album") or info.get("playlist_title") or "Singles"
        info.pop("description", None)  # inaczej cały opis z YouTube ląduje w tagach
        return [], info


def build_options(library: Path, archive: Path, progress=None) -> dict:
    def hook(d):
        total = d.get("total_bytes") or d.get("total_bytes_estimate")
        percent = 100.0 if d["status"] == "finished" else None
        if d["status"] == "downloading" and total:
            percent = 100.0 * d.get("downloaded_bytes", 0) / total
        progress(percent, d.get("info_dict", {}).get("title"))

    # np. YT_AUDIO_BROWSER=chrome: pobieraj jako zalogowany użytkownik tej przeglądarki
    browser = os.environ.get("YT_AUDIO_BROWSER")

    return {
        **({"cookiesfrombrowser": (browser,)} if browser else {}),
        "color": "never",  # błędy trafiają na stronę, bez kodów ANSI
        "progress_hooks": [hook] if progress else [],
        "format": FORMAT,
        "outtmpl": str(library / TEMPLATE),
        "download_archive": str(archive),
        "noplaylist": True,  # link do filmu z &list=... pobiera tylko ten film
        "js_runtimes": {"node": {}},
        "writethumbnail": True,
        # okładka: środkowy kwadrat z miniatury 16:9
        "postprocessor_args": {"thumbnailsconvertor+ffmpeg_o": ["-vf", "crop='min(iw,ih)':'min(iw,ih)'"]},
        "postprocessors": [
            {"key": "FFmpegExtractAudio", "preferredcodec": "best"},  # remux
            {"key": "FFmpegMetadata"},
            {"key": "FFmpegThumbnailsConvertor", "format": "png"},
            {"key": "EmbedThumbnail"},
        ],
    }


def make_ydl(library: Path, archive: Path, progress=None) -> YoutubeDL:
    ydl = YoutubeDL(build_options(library, archive, progress))
    ydl.add_post_processor(FillTags(), when="pre_process")  # przed nazwą pliku i tagami
    return ydl


def download(urls: list[str], library: Path = LIBRARY, archive: Path = ARCHIVE,
             progress=None) -> int:
    archive.parent.mkdir(parents=True, exist_ok=True)
    with make_ydl(library, archive, progress) as ydl:
        return ydl.download(urls)


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit("użycie: python downloader.py URL [URL ...]")
    sys.exit(download(sys.argv[1:]))
