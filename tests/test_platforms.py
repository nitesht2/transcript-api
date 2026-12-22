import pytest

from transcript_api.errors import TranscriptError
from transcript_api.platforms import parse_video_url


@pytest.mark.parametrize(
    ("raw", "platform", "canonical"),
    [
        (
            "https://www.tiktok.com/@a.b-c_1/video/123?lang=en",
            "tiktok",
            "https://www.tiktok.com/@a.b-c_1/video/123",
        ),
        ("https://tiktok.com/@a/video/123", "tiktok", "https://www.tiktok.com/@a/video/123"),
        ("https://m.tiktok.com/@a/video/1/", "tiktok", "https://www.tiktok.com/@a/video/1/"),
        ("https://www.tiktok.com/t/ZT8abc/", "tiktok", "https://www.tiktok.com/t/ZT8abc/"),
        ("https://vm.tiktok.com/ZM8abc/", "tiktok", "https://vm.tiktok.com/ZM8abc/"),
        ("  https://vt.tiktok.com/ZS8abc ", "tiktok", "https://vt.tiktok.com/ZS8abc"),
        (
            "https://www.instagram.com/reel/C-a_1/?igsh=x",
            "instagram",
            "https://www.instagram.com/reel/C-a_1/",
        ),
        ("https://instagr.am/p/abc/", "instagram", "https://www.instagram.com/p/abc/"),
        (
            "https://www.instagram.com/some.user/reel/abc/",
            "instagram",
            "https://www.instagram.com/some.user/reel/abc/",
        ),
        ("HTTPS://WWW.INSTAGRAM.COM/reels/abc", "instagram", "https://www.instagram.com/reels/abc"),
    ],
)
def test_accepts_video_links(raw, platform, canonical):
    link = parse_video_url(raw)
    assert (link.platform, link.url) == (platform, canonical)


@pytest.mark.parametrize(
    "raw",
    [
        "",
        "not a url",
        "https://",
        "http://[bad",
        "https://www.youtube.com/watch?v=1",
        # look-alikes and attempts to reach something else
        "http://169.254.169.254/latest?x=tiktok.com",
        "https://eviltiktok.com/@a/video/1",
        "https://tiktok.com.evil.com/@a/video/1",
        "https://tiktok.com@evil.com/@a/video/1",
        "--config-locations=/tmp/tiktok.com",
        "file:///etc/passwd?tiktok.com",
        # right site, not a video
        "https://www.tiktok.com/@a",
        "https://www.tiktok.com/@a/photo/1",
        "https://www.instagram.com/someone/",
        "https://www.instagram.com/reels/audio/123/",
        "https://www.instagram.com/share/reel/abc/",
    ],
)
def test_rejects_everything_else(raw):
    with pytest.raises(TranscriptError) as error:
        parse_video_url(raw)
    assert error.value.status_code == 400
