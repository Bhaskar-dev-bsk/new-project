from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

app = FastAPI(title="SignTalk Translation Service", version="1.0.0")

SUPPORTED_LANGUAGES = {
    "en": "english",
    "hi": "hindi",
    "kn": "kannada",
    "ml": "malayalam",
}


class TranslateRequest(BaseModel):
    text: str
    source_language: str = "en"
    target_language: str = "hi"


@app.get("/health")
async def health():
    return {"status": "healthy", "languages": list(SUPPORTED_LANGUAGES.keys())}


@app.get("/languages")
async def list_languages():
    return {
        "languages": [
            {"code": "en", "name": "English"},
            {"code": "hi", "name": "Hindi"},
            {"code": "kn", "name": "Kannada"},
            {"code": "ml", "name": "Malayalam"},
        ]
    }


@app.post("/translate")
async def translate(request: TranslateRequest):
    if request.target_language not in SUPPORTED_LANGUAGES:
        raise HTTPException(status_code=400, detail=f"Unsupported language: {request.target_language}")

    if request.source_language == request.target_language:
        return {"translated": request.text, "source": request.text}

    try:
        from deep_translator import GoogleTranslator

        translator = GoogleTranslator(
            source=SUPPORTED_LANGUAGES[request.source_language],
            target=SUPPORTED_LANGUAGES[request.target_language],
        )
        translated = translator.translate(request.text)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Translation failed: {e}")

    return {
        "original": request.text,
        "translated": translated,
        "source_language": request.source_language,
        "target_language": request.target_language,
    }
