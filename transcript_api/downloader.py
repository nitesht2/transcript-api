"""Download a video with yt-dlp."""

import logging
import shutil
import subprocess
import sys
from pathlib import Path

from .config import Settings
from .errors import TranscriptError

logger = logging.getLogger(__name__)

# Never fall through to yt-dlp's generic extractor, which would fetch whatever page a short link
# redirects to.
_EXTRACTORS = "TikTok,vm.tiktok,Instagram"

# TikTok's audio-only format is the backing track, not the video's sound, so always start from a
# format that has the picture and take a separate audio stream only to go with a silent picture.
_FORMAT = "b/bv*+ba"

_BLOCKED_SIGNS = (
    "ip address is blocked",
    "rate-limit",
    "login page",
    "log in",
    "logged-in",
    "logged in",
    "registered users",
    "cookies",
    "http error 403",
    "http error 429",
    "unable to download webpage",
)


def build_command(url: str, workdir: Path, settings: Settings) -> list[str]:
    command = [
        sys.executable, "-m", "yt_dlp",
        "--ignore-config",
        "--no-progress",
        "--use-extractors", _EXTRACTORS,
        "--playlist-items", "1",
        "--format", _FORMAT,
        "--match-filters", f"!is_live & duration<=?{settings.max_duration_seconds}",
        "--max-filesize", "500M",
        "--socket-timeout", "20",
        "--output", str(workdir / "video.%(ext)s"),
    ]  # fmt: skip
    if settings.cookies_file:
        # yt-dlp rewrites its cookie file, so give it a copy.
        cookies = workdir / "cookies.txt"
        shutil.copyfile(settings.cookies_file, cookies)
        command += ["--cookies", str(cookies)]
    return [*command, "--", url]


def download_video(url: str, workdir: Path, settings: Settings) -> Path:
    """Download ``url`` into ``workdir`` and return the file, or raise TranscriptError."""
    try:
        result = subprocess.run(
            build_command(url, workdir, settings),
            capture_output=True,
            text=True,
            timeout=settings.download_timeout_seconds,
        )
    except subprocess.TimeoutExpired:
        logger.warning("Download timed out: %s", url)
        raise TranscriptError("Downloading the video took too long. Try again.", 504) from None

    videos = [p for p in workdir.glob("video.*") if p.suffix != ".part" and p.stat().st_size]
    if result.returncode == 0 and videos:
        return videos[0]

    output = f"{result.stdout}\n{result.stderr}".strip()
    logger.warning("Download failed (exit %s): %s\n%s", result.returncode, url, output[-2000:])
    raise _explain_failure(output, settings)


def _explain_failure(output: str, settings: Settings) -> TranscriptError:
    text = output.lower()
    if "does not pass filter" in text or "larger than max-filesize" in text:
        return TranscriptError(
            f"The video is live or too long. The limit is {settings.max_duration_seconds} seconds."
        )
    if "no video in this post" in text:
        return TranscriptError("There is no video in this post.")
    if "requested format is not available" in text:
        return TranscriptError("The video has no sound.")
    if any(sign in text for sign in _BLOCKED_SIGNS):
        return TranscriptError(
            "The platform refused the download or could not be reached. The video may be "
            "private, or the platform may be limiting this server. Setting COOKIES_FILE can help.",
            502,
        )
    return TranscriptError(
        "Could not download the video. It may be private, deleted or region-restricted."
    )
