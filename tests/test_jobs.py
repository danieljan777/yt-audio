import sqlite3

import pytest

from jobs import JobQueue

URL = "https://www.youtube.com/watch?v=jNQXAC9IVRw"


@pytest.fixture
def db(tmp_path):
    return tmp_path / "jobs.db"


@pytest.fixture
def run(db):
    def _run(download, url=URL):
        queue = JobQueue(download, db)
        queue.start()
        job_id = queue.submit(url).id
        queue.close(drain=True)  # czeka na zakończenie zadań
        return queue.get(job_id)
    return _run


def test_successful_download_is_done(run):
    seen = []
    job = run(lambda urls, progress: seen.extend(urls) or 0)
    assert (job.status, job.error, seen) == ("done", None, [URL])


def test_nonzero_exit_code_is_error(run):
    assert run(lambda urls, progress: 1).status == "error"


def test_exception_is_reported(run):
    def boom(urls, progress):
        raise RuntimeError("brak sieci")

    job = run(boom)
    assert (job.status, job.error) == ("error", "brak sieci")


@pytest.mark.parametrize("url", [
    "https://youtu.be/jNQXAC9IVRw",
    "https://music.youtube.com/watch?v=jNQXAC9IVRw",
])
def test_accepts_youtube_hosts(run, url):
    assert run(lambda urls, progress: 0, url).status == "done"


@pytest.mark.parametrize("url", [
    "http://127.0.0.1:8000/admin",
    "https://youtube.com.evil.example/watch?v=x",
    "file:///etc/passwd",
    "watch?v=x",
])
def test_rejects_other_addresses(db, url):
    with pytest.raises(ValueError):
        JobQueue(lambda urls, progress: 0, db).submit(url)


def test_unknown_job_is_none(db):
    queue = JobQueue(lambda urls, progress: 0, db)
    queue.start()
    assert queue.get("nie-ma") is None


def test_runs_batch_in_order(db):
    seen = []
    queue = JobQueue(lambda urls, progress: seen.extend(urls) or 0, db)
    queue.start()
    urls = [f"https://youtu.be/{n}" for n in "abc"]
    queue.submit_many(urls)
    queue.close(drain=True)
    assert seen == urls


def test_batch_with_bad_url_adds_nothing(db):
    seen = []
    queue = JobQueue(lambda urls, progress: seen.extend(urls) or 0, db)
    queue.start()
    with pytest.raises(ValueError):
        queue.submit_many([URL, "file:///etc/passwd"])
    queue.close(drain=True)
    assert seen == []


@pytest.mark.parametrize("status", ["queued", "running"])
def test_unfinished_jobs_resume_after_restart(db, status):
    first = JobQueue(lambda urls, progress: 0, db)
    first.start()
    first.close(drain=True)
    with sqlite3.connect(db) as con:  # stan po przerwanym serwerze
        con.execute("INSERT INTO jobs (id, url, status) VALUES ('x', ?, ?)", (URL, status))
    second = JobQueue(lambda urls, progress: 0, db)
    second.start()
    second.close(drain=True)
    assert second.get("x").status == "done"


def test_progress_and_title_are_reported(run):
    def fake(urls, progress):
        progress(40.0, "Utwór")
        return 0

    job = run(fake)
    assert (job.progress, job.title) == (40.0, "Utwór")


def test_recent_lists_newest_first(db):
    queue = JobQueue(lambda urls, progress: 0, db)
    queue.start()
    queue.submit_many(["https://youtu.be/a", "https://youtu.be/b"])
    queue.close(drain=True)
    assert [j.url[-1] for j in queue.recent()] == ["b", "a"]


def test_album_reaches_downloader(db):
    seen = []
    queue = JobQueue(lambda urls, progress, album=None: seen.append(album) or 0, db)
    queue.start()
    queue.submit_many([URL], album="Lato")
    queue.submit_many([URL])
    queue.close(drain=True)
    assert seen == ["Lato", None]


def test_old_database_gets_album_column(db):
    with sqlite3.connect(db) as con:
        con.execute("CREATE TABLE jobs (id TEXT PRIMARY KEY, url TEXT NOT NULL,"
                    " status TEXT NOT NULL, error TEXT)")
        con.execute("INSERT INTO jobs VALUES ('x', ?, 'done', NULL)", (URL,))
    queue = JobQueue(lambda urls, progress: 0, db)
    queue.start()
    assert queue.get("x").album is None
    queue.close()
