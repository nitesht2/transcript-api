"""Settings, read from environment variables."""

import os
from collections.abc import Mapping
from dataclasses import dataclass


class ConfigError(ValueError):
    """An environment variable is missing or invalid."""


def _positive_int(env: Mapping[str, str], name: str, default: int) -> int:
    raw = env.get(name, "").strip()
    if not raw:
        return default
    try:
        value = int(raw)
    except ValueError:
        value = 0
    if value < 1:
        raise ConfigError(f"{name} must be a positive whole number, got {raw!r}")
    return value


@dataclass(frozen=True)
class Settings:
    api_key: str
    whisper_model: str = "base.en"
    whisper_language: str | None = None
    max_duration_seconds: int = 600
    max_concurrent_jobs: int = 2
    download_timeout_seconds: int = 120
    cookies_file: str | None = None
    cors_origins: tuple[str, ...] = ("*",)

    @classmethod
    def from_env(cls, env: Mapping[str, str] = os.environ) -> "Settings":
        api_key = env.get("API_KEY", "").strip()
        if not api_key:
            raise ConfigError(
                "API_KEY is not set. Choose a secret value and start the server with "
                "API_KEY=<your secret>."
            )

        cookies_file = env.get("COOKIES_FILE", "").strip() or None
        if cookies_file and not os.path.isfile(cookies_file):
            raise ConfigError(f"COOKIES_FILE does not exist: {cookies_file}")

        origins = tuple(o.strip() for o in env.get("CORS_ORIGINS", "*").split(",") if o.strip())
        return cls(
            api_key=api_key,
            whisper_model=env.get("WHISPER_MODEL", "").strip() or cls.whisper_model,
            whisper_language=env.get("WHISPER_LANGUAGE", "").strip() or None,
            max_duration_seconds=_positive_int(
                env, "MAX_DURATION_SECONDS", cls.max_duration_seconds
            ),
            max_concurrent_jobs=_positive_int(env, "MAX_CONCURRENT_JOBS", cls.max_concurrent_jobs),
            download_timeout_seconds=_positive_int(
                env, "DOWNLOAD_TIMEOUT_SECONDS", cls.download_timeout_seconds
            ),
            cookies_file=cookies_file,
            cors_origins=origins,
        )
