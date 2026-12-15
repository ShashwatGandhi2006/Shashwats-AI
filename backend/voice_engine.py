
import threading
import re
from pathlib import Path

import pyttsx3
from faster_whisper import WhisperModel


MODEL_SIZE = "base"
DEVICE = "cpu"
COMPUTE_TYPE = "int8"

speech_model = None

model_lock = threading.Lock()
recognition_lock = threading.Lock()
speech_lock = threading.Lock()


def get_speech_model():
    global speech_model

    with model_lock:
        if speech_model is None:
            speech_model = WhisperModel(
                MODEL_SIZE,
                device=DEVICE,
                compute_type=COMPUTE_TYPE,
                cpu_threads=2,
                num_workers=1,
                local_files_only=True
            )

    return speech_model


def transcribe_audio(audio_path, language=None):
    path = Path(audio_path)

    if not path.is_file():
        raise FileNotFoundError("Audio file not found.")

    with recognition_lock:
        model = get_speech_model()

        segments, info = model.transcribe(
            str(path),
            language=language,
            beam_size=3,
            vad_filter=True,
            condition_on_previous_text=False
        )

        text = " ".join(
            segment.text.strip()
            for segment in segments
        ).strip()

        return {
            "success": True,
            "text": text,
            "language": info.language,
            "language_probability": round(
                info.language_probability, 4
            ),
            "duration": round(info.duration, 2)
        }


def clean_speech_text(text):
    text = re.sub(
        r"```[\s\S]*?```",
        "Code is available on your screen.",
        text
    )

    text = re.sub(
        r"!\[[^\]]*\]\([^)]*\)",
        "",
        text
    )

    text = re.sub(
        r"\[([^\]]+)\]\([^)]*\)",
        r"\1",
        text
    )

    text = re.sub(r"https?://\S+", "", text)
    text = re.sub(r"[#*_`~|]", "", text)
    text = re.sub(r"\s+", " ", text)

    return text.strip()


def get_available_voices():
    with speech_lock:
        engine = pyttsx3.init(driverName="sapi5")

        try:
            return [
                {
                    "id": voice.id,
                    "name": voice.name
                }
                for voice in engine.getProperty("voices")
            ]
        finally:
            engine.stop()


def speak_text(
    text,
    rate=170,
    volume=1.0,
    voice_id=None
):
    text = clean_speech_text(text)

    if not text:
        return {
            "success": False,
            "message": "No text to speak."
        }

    with speech_lock:
        engine = pyttsx3.init(driverName="sapi5")

        try:
            engine.setProperty(
                "rate",
                max(100, min(250, int(rate)))
            )

            engine.setProperty(
                "volume",
                max(0.0, min(1.0, float(volume)))
            )

            if voice_id:
                engine.setProperty("voice", voice_id)

            engine.say(text)
            engine.runAndWait()

            return {
                "success": True,
                "message": "Speech completed."
            }

        finally:
            engine.stop()


def get_voice_status():
    return {
        "speech_to_text": "Faster-Whisper",
        "speech_model": MODEL_SIZE,
        "device": DEVICE,
        "compute_type": COMPUTE_TYPE,
        "text_to_speech": "Windows SAPI5",
        "model_loaded": speech_model is not None,
        "offline": True
    }
