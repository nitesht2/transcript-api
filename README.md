# Transcript API

[![CI](https://github.com/nitesht2/transcript-api/actions/workflows/ci.yml/badge.svg)](https://github.com/nitesht2/transcript-api/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

**Send a TikTok or Instagram video link, get the spoken words back as text.**

A small FastAPI service you host yourself. It downloads the video with
[yt-dlp](https://github.com/yt-dlp/yt-dlp) and transcribes it on your own CPU with
[faster-whisper](https://github.com/SYSTRAN/faster-whisper). There is no third-party transcription
service and no per-minute fee.

```mermaid
flowchart LR
    C[Client] -->|POST /transcribe| A[Check key and URL]
    A --> D[yt-dlp<br/>download video]
    D --> W[faster-whisper<br/>transcribe]
    W --> C
```

## Quick start

With Docker:

```bash
git clone https://github.com/nitesht2/transcript-api.git
cd transcript-api
docker build -t transcript-api .
docker run -p 8000:8000 -e API_KEY=mykey -v transcript-models:/models transcript-api
```

Or with Python 3.11 to 3.13 and [ffmpeg](https://ffmpeg.org/download.html):

```bash
git clone https://github.com/nitesht2/transcript-api.git
cd transcript-api
python3 -m venv .venv && source .venv/bin/activate
pip install .
API_KEY=mykey uvicorn --factory transcript_api.main:create_app --port 8000
```

Then transcribe a video:

```bash
curl -X POST http://localhost:8000/transcribe \
  -H "X-API-Key: mykey" \
  -H "Content-Type: application/json" \
  -d '{"url": "https://www.tiktok.com/@user/video/123456789"}'
```

```json
{
  "url": "https://www.tiktok.com/@user/video/123456789",
  "platform": "tiktok",
  "transcript": "...",
  "word_count": 142,
  "language": "en",
  "duration_seconds": 48.3,
  "method": "yt-dlp"
}
```

The first request is slower because it downloads the speech model.

## API

| Method | Path | Description |
|--------|------|-------------|
| `POST` | `/transcribe` | Body `{"url": "..."}`. Needs the `X-API-Key` header. |
| `GET` | `/health` | Returns `{"status": "ok", "version": "..."}`. No key needed. |
| `GET` | `/docs` | Interactive API documentation. |

Supported links are single TikTok videos (including `vm.tiktok.com` and `/t/` short links) and
Instagram reels and video posts. For a post with several videos, the first is transcribed.

Errors come back as `{"detail": "..."}`:

| Status | Meaning |
|--------|---------|
| `400` | The URL is not a supported video link |
| `403` | Missing or wrong API key |
| `422` | The video is unavailable, too long or has no speech, or the request body is invalid |
| `502` | The platform refused the download |
| `503` | The server is busy, or the speech model could not be loaded |
| `504` | The download took too long |

## Configuration

| Variable | Default | Notes |
|----------|---------|-------|
| `API_KEY` | none, required | The value callers must send in `X-API-Key` |
| `WHISPER_MODEL` | `base.en` | `tiny.en` is faster, `medium.en` more accurate. Names without `.en`, such as `base`, handle other languages. |
| `WHISPER_LANGUAGE` | detected | Fix the language, for example `es`. Needs a model without `.en`. |
| `MAX_DURATION_SECONDS` | `600` | Longer videos are refused |
| `MAX_CONCURRENT_JOBS` | `2` | Requests beyond this get a `503` |
| `DOWNLOAD_TIMEOUT_SECONDS` | `120` | |
| `COOKIES_FILE` | none | Netscape-format cookies file, for when a platform asks for a login |
| `CORS_ORIGINS` | `*` | Comma-separated list of allowed browser origins |

## Deploy to a server

On Debian 12, Ubuntu 24.04 or later, `deploy.sh` installs the service under systemd, running as an
unprivileged user:

```bash
sudo API_KEY=$(openssl rand -hex 24) ./deploy.sh
```

The key is stored in `/etc/transcript-api.env`, where you can add the other settings. Run
`git pull && sudo ./deploy.sh` to update. Put an HTTPS reverse proxy such as Caddy or nginx in front
before using it over the internet, because the API key is otherwise sent unencrypted.

## When downloads fail

TikTok and Instagram change often and limit traffic from data centers, so some failures are
expected.

- Update first. In Python, run `pip install -U "yt-dlp[default,curl-cffi]"`. With Docker, rebuild
  with `docker build --no-cache`.
- If you get `502` errors on a server but the same link works at home, the platform is limiting the
  server's address. `COOKIES_FILE` can help. Accounts used this way can be restricted, so don't use
  your main one.

Only transcribe videos you have the right to use, and follow the platforms' terms.

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md). Changes are listed in [CHANGELOG.md](CHANGELOG.md).

## License

[MIT](LICENSE)
