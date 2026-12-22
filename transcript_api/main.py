"""The HTTP API.

Run with: ``uvicorn --factory transcript_api.main:create_app``
"""

import secrets
import tempfile
import threading
from pathlib import Path
from typing import Annotated

from fastapi import Depends, FastAPI, HTTPException, Request, Security
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.security import APIKeyHeader
from pydantic import BaseModel, ConfigDict, Field

from . import __version__
from .config import Settings
from .downloader import download_video
from .errors import TranscriptError
from .platforms import parse_video_url
from .transcriber import Transcriber


class TranscribeRequest(BaseModel):
    model_config = ConfigDict(
        json_schema_extra={"example": {"url": "https://www.tiktok.com/@user/video/123456789"}}
    )

    url: str = Field(max_length=2048, description="Link to a public TikTok or Instagram video")


class TranscribeResponse(BaseModel):
    url: str
    platform: str
    transcript: str
    word_count: int
    language: str
    duration_seconds: float
    method: str = "yt-dlp"


class ErrorResponse(BaseModel):
    detail: str


class HealthResponse(BaseModel):
    status: str
    version: str


_ERRORS = {
    400: "The URL is not a supported video link",
    403: "Missing or wrong API key",
    422: "The video is unavailable, too long or has no speech",
    502: "The platform refused the download",
    503: "The server is busy or its speech model is unavailable",
    504: "The download timed out",
}


def create_app(settings: Settings | None = None, transcriber: Transcriber | None = None) -> FastAPI:
    settings = settings or Settings.from_env()
    transcriber = transcriber or Transcriber(settings.whisper_model, settings.whisper_language)
    job_slots = threading.BoundedSemaphore(settings.max_concurrent_jobs)

    app = FastAPI(
        title="Transcript API",
        description="Transcribe any public TikTok or Instagram video. Send a URL, get the text.",
        version=__version__,
    )
    app.add_middleware(
        CORSMiddleware,
        allow_origins=list(settings.cors_origins),
        allow_methods=["GET", "POST"],
        allow_headers=["*"],
    )

    @app.exception_handler(TranscriptError)
    def show_error(_: Request, error: TranscriptError) -> JSONResponse:
        return JSONResponse({"detail": error.message}, status_code=error.status_code)

    api_key_header = APIKeyHeader(name="X-API-Key", auto_error=False)

    def require_api_key(key: Annotated[str | None, Security(api_key_header)]) -> None:
        if not secrets.compare_digest((key or "").encode(), settings.api_key.encode()):
            raise HTTPException(403, "Invalid or missing API key. Pass the X-API-Key header.")

    @app.get("/health")
    def health() -> HealthResponse:
        """Report that the server is up."""
        return HealthResponse(status="ok", version=__version__)

    @app.post(
        "/transcribe",
        dependencies=[Depends(require_api_key)],
        responses={
            code: {"model": ErrorResponse, "description": text} for code, text in _ERRORS.items()
        },
    )
    def transcribe(request: TranscribeRequest) -> TranscribeResponse:
        """Download a public TikTok or Instagram video and return what is said in it."""
        link = parse_video_url(request.url)

        if not job_slots.acquire(blocking=False):
            raise HTTPException(
                503, "The server is busy. Try again shortly.", headers={"Retry-After": "15"}
            )
        try:
            with tempfile.TemporaryDirectory(prefix="transcript-api-") as workdir:
                video = download_video(link.url, Path(workdir), settings)
                result = transcriber.transcribe(video)
        finally:
            job_slots.release()

        return TranscribeResponse(
            url=request.url.strip(),
            platform=link.platform,
            transcript=result.text,
            word_count=len(result.text.split()),
            language=result.language,
            duration_seconds=result.duration_seconds,
        )

    return app
