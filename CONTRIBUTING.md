# Contributing

Bug reports and pull requests are welcome. For a video that won't transcribe, include the link, the
response and the server log.

## Set up

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -e '.[dev]'
```

## Check your change

```bash
ruff format . && ruff check .
pytest                      # fast, needs no network
pytest -m network -s        # real speech model and real videos
```

The network tests need `ffmpeg` and `espeak-ng`.

## Layout

| File | Role |
|------|------|
| `transcript_api/main.py` | HTTP endpoints |
| `transcript_api/platforms.py` | Which links are accepted |
| `transcript_api/downloader.py` | yt-dlp |
| `transcript_api/transcriber.py` | faster-whisper |
| `transcript_api/config.py` | Environment variables |

## Security

Please report security problems privately through the repository's **Security** tab instead of a
public issue.
