import pytest

from transcript_api.config import ConfigError, Settings


def test_defaults():
    settings = Settings.from_env({"API_KEY": "k"})
    assert settings == Settings(api_key="k")


def test_reads_values(tmp_path):
    cookies = tmp_path / "cookies.txt"
    cookies.touch()
    settings = Settings.from_env(
        {
            "API_KEY": "k",
            "WHISPER_MODEL": "small",
            "WHISPER_LANGUAGE": "es",
            "MAX_DURATION_SECONDS": "60",
            "MAX_CONCURRENT_JOBS": "4",
            "DOWNLOAD_TIMEOUT_SECONDS": "30",
            "COOKIES_FILE": str(cookies),
            "CORS_ORIGINS": "https://a.example, https://b.example",
        }
    )
    assert settings == Settings(
        "k", "small", "es", 60, 4, 30, str(cookies), ("https://a.example", "https://b.example")
    )


@pytest.mark.parametrize(
    "env",
    [
        {},
        {"API_KEY": "  "},
        {"API_KEY": "k", "MAX_DURATION_SECONDS": "ten"},
        {"API_KEY": "k", "MAX_CONCURRENT_JOBS": "0"},
        {"API_KEY": "k", "COOKIES_FILE": "/does/not/exist"},
    ],
)
def test_refuses_bad_configuration(env):
    with pytest.raises(ConfigError):
        Settings.from_env(env)
