"""Speech to text with faster-whisper, on the CPU."""

import logging
import threading
from dataclasses import dataclass
from pathlib import Path

from av.error import FFmpegError
from faster_whisper import WhisperModel, decode_audio

from .errors import TranscriptError

logger = logging.getLogger(__name__)

_SAMPLE_RATE = 16_000


@dataclass(frozen=True)
class Transcript:
    text: str
    language: str
    duration_seconds: float


class Transcriber:
    """Loads the model on first use, then keeps it in memory."""

    def __init__(self, model_name: str, language: str | None = None):
        self._model_name = model_name
        self._language = language
        self._model: WhisperModel | None = None
        self._lock = threading.Lock()

    def _get_model(self) -> WhisperModel:
        with self._lock:
            if self._model is None:
                logger.info("Loading Whisper model %s", self._model_name)
                try:
                    self._model = WhisperModel(self._model_name, device="cpu", compute_type="int8")
                except Exception:
                    logger.exception("Could not load Whisper model %s", self._model_name)
                    raise TranscriptError(
                        "The speech model could not be loaded. Check the server logs.", 503
                    ) from None
            return self._model

    def transcribe(self, video: Path) -> Transcript:
        try:
            audio = decode_audio(str(video), sampling_rate=_SAMPLE_RATE)
        except (FFmpegError, IndexError):  # IndexError: the file has no audio stream
            logger.warning("No readable audio in %s", video, exc_info=True)
            raise TranscriptError("The video has no readable audio track.") from None
        if not len(audio):
            raise TranscriptError("The video has no readable audio track.")

        # The voice filter skips music and silence, where Whisper tends to invent words.
        segments, info = self._get_model().transcribe(
            audio, language=self._language, vad_filter=True
        )
        text = " ".join(segment.text.strip() for segment in segments).strip()
        if not text:
            raise TranscriptError("No speech was found in the video.")
        return Transcript(text, info.language, round(len(audio) / _SAMPLE_RATE, 1))
