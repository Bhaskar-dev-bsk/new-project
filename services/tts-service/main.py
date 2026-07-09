import io
import os
import hashlib
from fastapi import FastAPI
from fastapi.responses import Response
from pydantic import BaseModel

app = FastAPI(title="SignTalk TTS Service", version="1.0.0")

_DEFAULT_AUDIO_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "audio_output")
AUDIO_DIR = os.environ.get("AUDIO_OUTPUT_DIR", _DEFAULT_AUDIO_DIR)
os.makedirs(AUDIO_DIR, exist_ok=True)

GTTS_LANG_MAP = {
    "en": "en",
    "hi": "hi",
    "kn": "kn",
    "ml": "ml",
}


class SpeakRequest(BaseModel):
    text: str
    language: str = "en"
    engine: str = "gtts"


def generate_gtts(text: str, language: str) -> bytes:
    from gtts import gTTS

    lang = GTTS_LANG_MAP.get(language, "en")
    tts = gTTS(text=text, lang=lang, slow=False)
    buffer = io.BytesIO()
    tts.write_to_fp(buffer)
    buffer.seek(0)
    audio = buffer.read()
    if not audio:
        raise ValueError(f"gTTS returned empty audio for language={lang}")
    return audio


def generate_pyttsx3(text: str) -> bytes:
    import pyttsx3
    import tempfile

    engine = pyttsx3.init()
    with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as f:
        engine.save_to_file(text, f.name)
        engine.runAndWait()
        with open(f.name, "rb") as audio_file:
            return audio_file.read()


@app.get("/health")
async def health():
    return {"status": "healthy", "languages": list(GTTS_LANG_MAP.keys())}


@app.post("/speak")
async def speak(request: SpeakRequest):
    text = (request.text or "").strip()
    if not text:
        return Response(content=b"", media_type="audio/mpeg", status_code=400)

    language = request.language if request.language in GTTS_LANG_MAP else "en"
    text_hash = hashlib.md5(f"{text}:{language}".encode()).hexdigest()
    cache_path = os.path.join(AUDIO_DIR, f"{text_hash}.mp3")

    if os.path.exists(cache_path):
        with open(cache_path, "rb") as f:
            audio = f.read()
        if audio:
            return Response(content=audio, media_type="audio/mpeg")

    try:
        if request.engine == "pyttsx3":
            audio = generate_pyttsx3(text)
        else:
            audio = generate_gtts(text, language)
    except Exception as e:
        if language != "en":
            try:
                audio = generate_gtts(text, "en")
            except Exception:
                return Response(
                    content=str(e).encode(),
                    media_type="text/plain",
                    status_code=503,
                )
        else:
            return Response(
                content=str(e).encode(),
                media_type="text/plain",
                status_code=503,
            )

    with open(cache_path, "wb") as f:
        f.write(audio)

    return Response(content=audio, media_type="audio/mpeg")
