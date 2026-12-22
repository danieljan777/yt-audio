import json
import time

import pytest
from fastapi.testclient import TestClient

from app import create_app

URL = "https://www.youtube.com/watch?v=jNQXAC9IVRw"


@pytest.fixture
def client(tmp_path):
    def _client(download=lambda urls, progress: 0, base="http://127.0.0.1"):
        app = create_app(download, tmp_path / "jobs.db", stream_seconds=0)
        return TestClient(app, base_url=base)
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
                       "progress": None, "title": None}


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
