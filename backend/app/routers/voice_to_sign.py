import json
import re
from pathlib import Path

from fastapi import APIRouter, HTTPException

from app.schemas import VoiceToSignRequest, VoiceToSignResponse, SignGloss
from app.services.client import llm_client, translation_client

router = APIRouter(prefix="/voice-to-sign", tags=["Voice to Sign"])

_VOCAB_PATH = Path(__file__).resolve().parent.parent / "data" / "isl_vocabulary.json"


def _load_vocab_data() -> dict:
    if _VOCAB_PATH.exists():
        return json.loads(_VOCAB_PATH.read_text(encoding="utf-8"))
    return {}


def _load_sign_descriptions() -> dict[str, str]:
    data = _load_vocab_data()
    return {k.upper(): v for k, v in data.get("sign_descriptions", {}).items()}


def _known_word_signs() -> set[str]:
    data = _load_vocab_data()
    words: set[str] = set()
    for key in ("camera_signs", "voice_only_signs"):
        for sign in data.get(key, []):
            upper = str(sign).upper()
            if len(upper) > 1 and "_" not in upper:
                words.add(upper)
    return words


SIGN_DESCRIPTIONS = _load_sign_descriptions()


@router.post("/convert", response_model=VoiceToSignResponse)
async def convert_voice_to_sign(request: VoiceToSignRequest):
    text = request.text.strip()
    if not text:
        raise HTTPException(status_code=400, detail="Text is required")

    if request.source_language != "en":
        try:
            result = await translation_client.post("/translate", json={
                "text": text,
                "source_language": request.source_language,
                "target_language": "en",
            })
            text = result.get("translated", text)
        except Exception:
            pass

    try:
        result = await llm_client.post("/text-to-signs", json={
            "text": text,
            "language": "en",
        })
    except Exception as e:
        raise HTTPException(status_code=503, detail=f"Sign conversion unavailable: {e}")

    glosses = _normalize_glosses(result.get("glosses", []), text)
    signs = [_gloss_to_sign(g) for g in glosses]

    return VoiceToSignResponse(
        transcript=request.text.strip(),
        glosses=glosses,
        signs=signs,
        source_language=request.source_language,
    )


def _gloss_to_sign(gloss: str) -> SignGloss:
    upper = gloss.upper()
    if len(upper) == 1 and upper.isalpha():
        return SignGloss(
            gloss=upper,
            type="letter",
            description=f"Fingerspell letter {upper}",
        )
    return SignGloss(
        gloss=upper,
        type="word",
        description=SIGN_DESCRIPTIONS.get(upper, f"Perform the ISL sign for {upper.replace('_', ' ').title()}"),
    )


def _normalize_glosses(glosses: list[str], source_text: str) -> list[str]:
    """
    Prefer known ISL word-signs over fingerspelled letters when possible.
    Example: C A L L -> CALL if source text contains "call".
    """
    normalized = [str(g).upper() for g in glosses if str(g).strip()]
    if not normalized:
        return normalized

    words = re.findall(r"[A-Za-z]+", source_text.upper())
    known_words = _known_word_signs()
    preferred = [w for w in words if w in known_words and len(w) > 1]

    for word in preferred:
        letters = list(word)
        i = 0
        collapsed: list[str] = []
        while i < len(normalized):
            if normalized[i : i + len(letters)] == letters:
                collapsed.append(word)
                i += len(letters)
            else:
                collapsed.append(normalized[i])
                i += 1
        normalized = collapsed

    return normalized
