from fastapi import APIRouter, HTTPException
from fastapi.responses import Response
from app.schemas import TranslateRequest, TranslateResponse, TTSRequest
from app.services.client import translation_client, tts_client

router = APIRouter(tags=["Translation & TTS"])


@router.post("/translate", response_model=TranslateResponse)
async def translate_text(request: TranslateRequest):
    supported = {"en", "hi", "kn", "ml"}
    if request.target_language not in supported:
        raise HTTPException(status_code=400, detail=f"Unsupported language: {request.target_language}")

    try:
        result = await translation_client.post("/translate", json={
            "text": request.text,
            "source_language": request.source_language,
            "target_language": request.target_language,
        })
    except Exception as e:
        raise HTTPException(status_code=503, detail=f"Translation service unavailable: {e}")

    return TranslateResponse(
        original=request.text,
        translated=result.get("translated", request.text),
        source_language=request.source_language,
        target_language=request.target_language,
    )


@router.post("/tts/speak")
async def speak_text(request: TTSRequest):
    text = (request.text or "").strip()
    if not text:
        raise HTTPException(status_code=400, detail="Text is required for speech")

    try:
        audio_bytes = await tts_client.post_bytes("/speak", json={
            "text": text,
            "language": request.language or "en",
            "engine": request.engine or "gtts",
        })
    except Exception as e:
        raise HTTPException(status_code=503, detail=f"TTS service unavailable: {e}")

    return Response(
        content=audio_bytes,
        media_type="audio/mpeg",
        headers={"Content-Disposition": "inline; filename=speak.mp3"},
    )
