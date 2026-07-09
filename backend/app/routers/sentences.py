from fastapi import APIRouter, HTTPException
from app.schemas import SentenceGenerateRequest, SentenceGenerateResponse
from app.services.client import llm_client

router = APIRouter(prefix="/sentences", tags=["Sentences"])


@router.post("/generate", response_model=SentenceGenerateResponse)
async def generate_sentence(request: SentenceGenerateRequest):
    raw_input = " ".join(request.words)

    try:
        result = await llm_client.post("/generate", json={
            "words": request.words,
            "language": request.language,
            "context": request.context,
        })
    except Exception as e:
        raise HTTPException(status_code=503, detail=f"LLM service unavailable: {e}")

    return SentenceGenerateResponse(
        raw_input=raw_input,
        generated_sentence=result.get("sentence", raw_input),
        language=request.language,
    )
