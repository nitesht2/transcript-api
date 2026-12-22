import threading
from concurrent.futures import ThreadPoolExecutor

import pytest
from fastapi.testclient import TestClient

from transcript_api import main
from transcript_api.config import Settings
from transcript_api.errors import TranscriptError
from transcript_api.transcriber import Transcript

HEADERS = {"X-API-Key": "secret"}
BODY = {"url": "https://www.tiktok.com/@a/video/1?lang=en"}


class FakeTranscriber:
    def transcribe(self, video):
        return Transcript("one two three", "en", 4.2)


@pytest.fixture
def client(monkeypatch):
    monkeypatch.setattr(main, "download_video", lambda url, workdir, _: workdir / "video.mp4")
    settings = Settings(api_key="secret", max_concurrent_jobs=1)
    return TestClient(main.create_app(settings, FakeTranscriber()))


def test_health_needs_no_key(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_transcribe(client):
    response = client.post("/transcribe", json=BODY, headers=HEADERS)
    assert response.status_code == 200
    assert response.json() == {
        "url": BODY["url"],
        "platform": "tiktok",
        "transcript": "one two three",
        "word_count": 3,
        "language": "en",
        "duration_seconds": 4.2,
        "method": "yt-dlp",
    }


@pytest.mark.parametrize("headers", [{}, {"X-API-Key": "wrong"}, {"X-API-Key": ""}])
def test_rejects_bad_keys(client, headers):
    assert client.post("/transcribe", json=BODY, headers=headers).status_code == 403


def test_rejects_unsupported_url(client):
    response = client.post("/transcribe", json={"url": "https://example.com"}, headers=HEADERS)
    assert response.status_code == 400
    assert "Supported platforms" in response.json()["detail"]


def test_reports_download_errors_and_frees_the_slot(client, monkeypatch):
    def fail(*_):
        raise TranscriptError("nope", 502)

    monkeypatch.setattr(main, "download_video", fail)
    for _ in range(3):
        response = client.post("/transcribe", json=BODY, headers=HEADERS)
        assert (response.status_code, response.json()) == (502, {"detail": "nope"})


def test_busy_server_says_so(client, monkeypatch):
    started, finish = threading.Event(), threading.Event()

    def slow(url, workdir, _):
        started.set()
        finish.wait(10)
        return workdir / "video.mp4"

    monkeypatch.setattr(main, "download_video", slow)
    with ThreadPoolExecutor() as pool:
        first = pool.submit(client.post, "/transcribe", json=BODY, headers=HEADERS)
        assert started.wait(10)
        second = client.post("/transcribe", json=BODY, headers=HEADERS)
        finish.set()
        assert first.result().status_code == 200
    assert second.status_code == 503
    assert second.headers["Retry-After"] == "15"
