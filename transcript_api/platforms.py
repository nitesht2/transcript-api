"""URL validation.

Only links to a single video on a known host get through. The URL comes from the caller and is
handed to a downloader, so matching on the parsed host matters: a substring check would accept
things like ``http://10.0.0.1/?tiktok.com`` or ``--some-option=tiktok.com``.
"""

import re
from dataclasses import dataclass
from urllib.parse import urlsplit

from .errors import TranscriptError

_TIKTOK_HOSTS = {"tiktok.com", "www.tiktok.com", "m.tiktok.com"}
_TIKTOK_SHORT_HOSTS = {"vm.tiktok.com", "vt.tiktok.com"}
_INSTAGRAM_HOSTS = {"instagram.com", "www.instagram.com", "m.instagram.com", "instagr.am"}

_TIKTOK_VIDEO = re.compile(r"/(@[\w.-]*|share)/video/\d+/?")
_TIKTOK_SHORT = re.compile(r"/t/\w+/?")
_SHORT_CODE = re.compile(r"/\w+/?")
_INSTAGRAM_VIDEO = re.compile(r"(/(?!share/)[\w.]+)?/(p|tv|reels?)/(?!audio/)[\w-]+/?")


@dataclass(frozen=True)
class VideoLink:
    platform: str
    url: str  # canonical https URL, without query string or fragment


def parse_video_url(raw: str) -> VideoLink:
    """Return the platform and canonical URL, or raise a 400 TranscriptError."""
    try:
        parts = urlsplit(raw.strip())
        host = (parts.hostname or "").lower()
    except ValueError:
        raise TranscriptError("That is not a valid URL.", 400) from None

    if parts.scheme not in ("http", "https"):
        raise TranscriptError("The URL must start with https://", 400)

    path = parts.path
    if host in _TIKTOK_HOSTS:
        if _TIKTOK_VIDEO.fullmatch(path) or _TIKTOK_SHORT.fullmatch(path):
            return VideoLink("tiktok", f"https://www.tiktok.com{path}")
        raise TranscriptError(
            "Not a TikTok video link. Expected https://www.tiktok.com/@user/video/<id> "
            "or a short share link. Profiles and photo posts are not supported.",
            400,
        )
    if host in _TIKTOK_SHORT_HOSTS and _SHORT_CODE.fullmatch(path):
        return VideoLink("tiktok", f"https://{host}{path}")
    if host in _INSTAGRAM_HOSTS:
        if _INSTAGRAM_VIDEO.fullmatch(path):
            return VideoLink("instagram", f"https://www.instagram.com{path}")
        raise TranscriptError(
            "Not an Instagram video link. Expected https://www.instagram.com/reel/<id>/ "
            "or /p/<id>/. For a /share/ link, open it and copy the address it leads to.",
            400,
        )
    raise TranscriptError("Unsupported URL. Supported platforms: TikTok, Instagram.", 400)
