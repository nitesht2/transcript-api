import subprocess
import sys

import pytest
import yt_dlp

from transcript_api import downloader
from transcript_api.config import Settings
from transcript_api.errors import TranscriptError

SETTINGS = Settings(api_key="k", max_duration_seconds=60)
URL = "https://www.tiktok.com/@a/video/1"


def fake_yt_dlp(monkeypatch, code=0, stderr="", stdout="", write=None):
    def run(command, **_):
        if write:
            write.write_bytes(b"data")
        return subprocess.CompletedProcess(command, code, stdout, stderr)

    monkeypatch.setattr(downloader.subprocess, "run", run)


def test_yt_dlp_accepts_the_options(tmp_path):
    """Parse the command with the real yt-dlp, so a renamed option fails here."""
    command = downloader.build_command(URL, tmp_path, SETTINGS)
    assert command[:3] == [sys.executable, "-m", "yt_dlp"]
    parsed = yt_dlp.parse_options(command[3:])
    assert parsed.urls == [URL]
    with yt_dlp.YoutubeDL({**parsed.ydl_opts, "quiet": True}) as ydl:
        assert set(ydl._ies) == {"TikTok", "TikTokVM", "Instagram"}


def test_url_can_never_become_an_option(tmp_path):
    command = downloader.build_command("--version", tmp_path, SETTINGS)
    assert command[-2:] == ["--", "--version"]


def test_original_cookies_file_is_not_handed_over(tmp_path):
    original = tmp_path / "original.txt"
    original.write_text("cookies")
    workdir = tmp_path / "work"
    workdir.mkdir()
    command = downloader.build_command(
        URL, workdir, Settings(api_key="k", cookies_file=str(original))
    )
    assert str(original) not in command
    assert (workdir / "cookies.txt").read_text() == "cookies"


def test_returns_the_downloaded_file(tmp_path, monkeypatch):
    fake_yt_dlp(monkeypatch, write=tmp_path / "video.mp4")
    assert downloader.download_video(URL, tmp_path, SETTINGS) == tmp_path / "video.mp4"


@pytest.mark.parametrize(
    ("code", "stdout", "stderr", "status", "words"),
    [
        (0, "[download] x does not pass filter (duration<=?60), skipping ..", "", 422, "too long"),
        (1, "", "ERROR: [Instagram] a: There is no video in this post", 422, "no video"),
        (1, "", "ERROR: [Instagram] a: Requested format is not available.", 422, "no sound"),
        (1, "", "ERROR: [TikTok] 1: Your IP address is blocked from accessing", 502, "refused"),
        (1, "", "ERROR: [Instagram] a: redirected to the login page.", 502, "COOKIES_FILE"),
        (1, "", "ERROR: [TikTok] 1: Unable to download webpage: timed out", 502, "reached"),
        (1, "", "ERROR: [TikTok] 1: Video not available, status code 10204", 422, "deleted"),
    ],
)
def test_explains_failures(tmp_path, monkeypatch, code, stdout, stderr, status, words):
    fake_yt_dlp(monkeypatch, code, stderr, stdout)
    with pytest.raises(TranscriptError) as error:
        downloader.download_video(URL, tmp_path, SETTINGS)
    assert error.value.status_code == status
    assert words in error.value.message


def test_ignores_partial_files(tmp_path, monkeypatch):
    fake_yt_dlp(monkeypatch, code=1, write=tmp_path / "video.mp4.part")
    with pytest.raises(TranscriptError):
        downloader.download_video(URL, tmp_path, SETTINGS)


def test_timeout(tmp_path, monkeypatch):
    def run(command, timeout, **_):
        raise subprocess.TimeoutExpired(command, timeout)

    monkeypatch.setattr(downloader.subprocess, "run", run)
    with pytest.raises(TranscriptError) as error:
        downloader.download_video(URL, tmp_path, SETTINGS)
    assert error.value.status_code == 504
