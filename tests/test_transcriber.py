import wave
from types import SimpleNamespace

import av
import pytest

from transcript_api import transcriber
from transcript_api.errors import TranscriptError


class FakeModel:
    loads = 0
    words = (" Hello there. ", " Bye. ")

    def __init__(self, *_, **__):
        type(self).loads += 1

    def transcribe(self, audio, **_):
        segments = (SimpleNamespace(text=text) for text in self.words)
        return segments, SimpleNamespace(language="en")


@pytest.fixture
def audio_file(tmp_path):
    path = tmp_path / "video.wav"
    with wave.open(str(path), "wb") as file:
        file.setnchannels(1)
        file.setsampwidth(2)
        file.setframerate(16_000)
        file.writeframes(b"\0\0" * 32_000)
    return path


def test_joins_segments_and_loads_the_model_once(audio_file, monkeypatch):
    monkeypatch.setattr(transcriber, "WhisperModel", FakeModel)
    FakeModel.loads = 0
    subject = transcriber.Transcriber("base.en")
    result = subject.transcribe(audio_file)
    subject.transcribe(audio_file)
    assert (result.text, result.language) == ("Hello there. Bye.", "en")
    assert result.duration_seconds == 2.0
    assert FakeModel.loads == 1


def test_no_speech(audio_file, monkeypatch):
    monkeypatch.setattr(transcriber, "WhisperModel", FakeModel)
    monkeypatch.setattr(FakeModel, "words", ())
    with pytest.raises(TranscriptError, match="No speech"):
        transcriber.Transcriber("base.en").transcribe(audio_file)


def test_unreadable_file(tmp_path):
    path = tmp_path / "video.mp4"
    path.write_bytes(b"not a video")
    with pytest.raises(TranscriptError, match="audio track"):
        transcriber.Transcriber("base.en").transcribe(path)


def test_video_without_sound(tmp_path):
    path = tmp_path / "video.mp4"
    with av.open(str(path), "w") as container:
        stream = container.add_stream("mpeg4", rate=1)
        stream.width = stream.height = 64
        stream.pix_fmt = "yuv420p"
        container.mux(stream.encode(av.VideoFrame(64, 64, "yuv420p")))
        container.mux(stream.encode())
    with pytest.raises(TranscriptError, match="audio track"):
        transcriber.Transcriber("base.en").transcribe(path)


def test_model_that_cannot_load(audio_file, monkeypatch):
    def broken(*_, **__):
        raise OSError("no network")

    monkeypatch.setattr(transcriber, "WhisperModel", broken)
    with pytest.raises(TranscriptError) as error:
        transcriber.Transcriber("base.en").transcribe(audio_file)
    assert error.value.status_code == 503
