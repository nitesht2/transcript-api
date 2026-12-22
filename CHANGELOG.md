# Changelog

## 1.1.0

### Changed

- **The start command is now** `uvicorn --factory transcript_api.main:create_app`.
- **`API_KEY` is required.** The `dev` and `changeme` defaults are gone.
- Dependencies are declared in `pyproject.toml`, which replaces `requirements.txt`.
- `deploy.sh` uses a virtual environment and an unprivileged user instead of system packages and root.
- openai-whisper is no longer used as a fallback.

### Added

- `language` and `duration_seconds` in the response.
- Settings for duration, concurrency, timeout, cookies, language and CORS.
- Dockerfile, tests, CI and license file.

### Fixed

- A fresh install could not transcribe: yt-dlp and requests were missing, and installing failed on
  Python 3.13.
- TikTok and Instagram downloads lacked the browser impersonation that yt-dlp needs for them.
- The speech model was loaded again for every request.
- Videos in other languages were always treated as English, even with a multilingual model.
- Error messages now give the real reason, and downloads under 100 KB no longer count as failures.

### Security

- URLs were matched by substring, so a caller with a key could make the server fetch other addresses
  or pass options to yt-dlp. Only links to a video on a known host are accepted now.
