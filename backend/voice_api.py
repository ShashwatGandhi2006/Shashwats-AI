
import asyncio
import tempfile
import subprocess
import sys
from pathlib import Path
from typing import Optional, Literal

from fastapi import APIRouter, UploadFile, File, Form
from fastapi import HTTPException
from fastapi.responses import Response
from pydantic import BaseModel, Field

from voice_engine import (
    transcribe_audio,
    clean_speech_text,
    get_voice_status
)


router = APIRouter(
    prefix="/voice",
    tags=["Voice Intelligence"]
)

MAX_AUDIO_SIZE = 10 * 1024 * 1024

voice_lock = asyncio.Lock()

ALLOWED_EXTENSIONS = {
    ".wav",
    ".mp3",
    ".m4a",
    ".webm",
    ".ogg",
    ".mp4",
    ".flac"
}


class SpeechRequest(BaseModel):
    text: str = Field(min_length=1, max_length=5000)
    rate: int = Field(default=170, ge=100, le=250)
    volume: float = Field(default=1.0, ge=0, le=1)
    voice_id: Optional[str] = Field(
        default=None,
        max_length=500
    )


async def run_blocking(function, *args):
    task = asyncio.create_task(
        asyncio.to_thread(function, *args)
    )

    try:
        return await asyncio.shield(task)
    except asyncio.CancelledError:
        await task
        raise


@router.get("/status")
async def voice_status():
    return get_voice_status()


@router.get("/voices")
async def available_voices():
    script = """
import json
from voice_engine import get_available_voices
print(json.dumps(get_available_voices()))
"""

    def fetch_voices():
        import json

        result = subprocess.run(
            [sys.executable, "-c", script],
            capture_output=True,
            text=True,
            timeout=30,
            cwd=str(Path(__file__).resolve().parent)
        )

        if result.returncode != 0:
            raise RuntimeError("Unable to load Windows voices.")

        return json.loads(result.stdout)

    try:
        async with voice_lock:
            voices = await run_blocking(fetch_voices)

        return {"voices": voices}

    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail=str(error)
        )


@router.post("/transcribe")
async def transcribe(
    file: UploadFile = File(...),
    language: Literal[
        "auto", "en", "hi", "mr"
    ] = Form("auto")
):
    try:
        extension = Path(
            file.filename or ""
        ).suffix.lower()

        if extension not in ALLOWED_EXTENSIONS:
            raise HTTPException(
                status_code=400,
                detail="Unsupported audio format."
            )

        audio = await file.read(MAX_AUDIO_SIZE + 1)

        if len(audio) > MAX_AUDIO_SIZE:
            raise HTTPException(
                status_code=413,
                detail="Audio exceeds the 10 MB limit."
            )

        if not audio:
            raise HTTPException(
                status_code=400,
                detail="Audio file is empty."
            )

        selected_language = (
            None if language == "auto" else language
        )

        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / (
                "recording" + extension
            )

            path.write_bytes(audio)

            async with voice_lock:
                result = await run_blocking(
                    transcribe_audio,
                    str(path),
                    selected_language
                )

        return result

    except HTTPException:
        raise

    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail=str(error)
        )

    finally:
        await file.close()


def generate_speech(text, rate, volume, voice_id):
    script = """
import json
import sys
import pyttsx3

data = json.loads(sys.stdin.read())

engine = pyttsx3.init(driverName="sapi5")

try:
    engine.setProperty("rate", data["rate"])
    engine.setProperty("volume", data["volume"])

    if data["voice_id"]:
        voices = engine.getProperty("voices")

        if not any(
            v.id == data["voice_id"] for v in voices
        ):
            raise ValueError("Invalid voice selection.")

        engine.setProperty("voice", data["voice_id"])

    engine.save_to_file(data["text"], data["path"])
    engine.runAndWait()

finally:
    engine.stop()
"""

    import json
    import wave

    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / "speech.wav"

        payload = json.dumps({
            "text": text,
            "rate": rate,
            "volume": volume,
            "voice_id": voice_id,
            "path": str(path)
        })

        result = subprocess.run(
            [sys.executable, "-c", script],
            input=payload,
            capture_output=True,
            text=True,
            timeout=120
        )

        if result.returncode != 0:
            raise RuntimeError(
                "Speech generation failed: "
                + result.stderr[-500:]
            )

        if not path.exists():
            raise RuntimeError(
                "Speech audio was not generated."
            )

        with wave.open(str(path), "rb") as audio:
            if audio.getnframes() == 0:
                raise RuntimeError(
                    "Generated audio is empty."
                )

        return path.read_bytes()


@router.post("/speak")
async def speak(request: SpeechRequest):
    text = clean_speech_text(request.text)

    if not text:
        raise HTTPException(
            status_code=400,
            detail="No readable text to speak."
        )

    try:
        async with voice_lock:
            audio = await run_blocking(
                generate_speech,
                text,
                request.rate,
                request.volume,
                request.voice_id
            )

        return Response(
            content=audio,
            media_type="audio/wav",
            headers={
                "Cache-Control": "no-store"
            }
        )

    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail=str(error)
        )
