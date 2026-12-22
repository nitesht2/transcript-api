"""Checks against the real speech model and the real platforms.

Skipped by default. Run with: pytest -m network -s
"""

import shutil
import subprocess

import pytest
from fastapi.testclient import TestClient

from transcript_api.config import Settings
from transcript_api.main import create_app
from transcript_api.transcriber import Transcriber

pytestmark = pytest.mark.network

# Public videos and some words spoken in each. Replace one here if its owner deletes it.
VIDEOS = [
    ("https://www.tiktok.com/@hankgreen1/video/7047596209028074758", "society"),
    ("https://www.instagram.com/reel/DflCaEumecD/", "air force planes"),
    ("https://www.instagram.com/reel/DP0sBdWCFLj/", "gnocchi"),
]


@pytest.mark.skipif(not shutil.which("espeak-ng"), reason="needs espeak-ng to make speech")
def test_real_model_understands_speech(tmp_path):
    audio = tmp_path / "speech.wav"
    sentence = "The quick brown fox jumps over the lazy dog."
    subprocess.run(["espeak-ng", "-s", "140", "-w", str(audio), sentence], check=True)
    text = Transcriber("base.en").transcribe(audio).text.lower()
    print(text)
    assert "brown fox" in text
    assert "lazy dog" in text


@pytest.mark.parametrize(("url", "words"), VIDEOS)
def test_real_video(url, words):
    client = TestClient(create_app(Settings(api_key="k")))
    response = client.post("/transcribe", json={"url": url}, headers={"X-API-Key": "k"})
    print(response.status_code, response.json())
    assert response.status_code == 200
    assert words in response.json()["transcript"].lower()
