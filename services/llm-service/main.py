import os
import json
from pathlib import Path
from fastapi import FastAPI
from pydantic import BaseModel
import httpx

app = FastAPI(title="SignTalk LLM Service", version="1.0.0")

LLM_PROVIDER = os.getenv("LLM_PROVIDER", "openai")
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")
OPENAI_MODEL = os.getenv("OPENAI_MODEL", "gpt-4o-mini")
OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "llama3")

_VOCAB_PATH = Path(__file__).parent / "isl_vocabulary.json"


def _load_vocabulary() -> list[str]:
    if _VOCAB_PATH.exists():
        data = json.loads(_VOCAB_PATH.read_text(encoding="utf-8"))
        camera = [str(s).upper() for s in data.get("camera_signs", [])]
        voice_only = [str(s).upper() for s in data.get("voice_only_signs", [])]
        return camera + voice_only
    return [
        "A", "B", "C", "D", "E", "F", "G", "H", "I", "J", "K", "L", "M",
        "N", "O", "P", "Q", "R", "S", "T", "U", "V", "W", "X", "Y", "Z",
        "WATER", "HELP", "DOCTOR", "FOOD", "YES", "NO", "THANK_YOU",
        "PLEASE", "HELLO", "CALL", "ME",
    ]


ISL_VOCABULARY = _load_vocabulary()

TEXT_TO_SIGN_PROMPT = """You convert spoken/natural language into Indian Sign Language (ISL) gloss tokens.
Respond with ONLY a JSON array of uppercase gloss strings, no other text.

Rules:
- Use signs from this vocabulary when possible: {vocabulary}
- Output gloss order typical for ISL (topic-comment, time before action)
- For words not in vocabulary, fingerspell using single-letter glosses (A-Z)
- Multi-word concepts map to one gloss when available (e.g. "thank you" -> THANK_YOU)
- Example: "I need water" -> ["I", "NEED", "WATER"]
"""

SYSTEM_PROMPT = """You are a sign language sentence generator for Indian Sign Language (ISL).
Given a sequence of sign language words (which may be in non-standard word order),
generate a single natural, grammatically correct sentence in the requested language.

Rules:
- Preserve the original meaning
- Add appropriate punctuation
- Do not add information not implied by the signs
- Keep sentences concise and natural
- Respond with ONLY the generated sentence, nothing else"""


class GenerateRequest(BaseModel):
    words: list[str]
    language: str = "en"
    context: str = "casual"


class TextToSignsRequest(BaseModel):
    text: str
    language: str = "en"


LANGUAGE_NAMES = {
    "en": "English",
    "hi": "Hindi",
    "kn": "Kannada",
    "ml": "Malayalam",
}


async def generate_with_openai(words: list[str], language: str) -> str:
    from openai import AsyncOpenAI

    client = AsyncOpenAI(api_key=OPENAI_API_KEY)
    word_sequence = " ".join(words)
    lang_name = LANGUAGE_NAMES.get(language, "English")

    response = await client.chat.completions.create(
        model=OPENAI_MODEL,
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": f"Sign words: {word_sequence}\nLanguage: {lang_name}"},
        ],
        max_tokens=100,
        temperature=0.3,
    )
    return response.choices[0].message.content.strip()


async def generate_with_ollama(words: list[str], language: str) -> str:
    word_sequence = " ".join(words)
    lang_name = LANGUAGE_NAMES.get(language, "English")

    async with httpx.AsyncClient(timeout=30.0) as client:
        resp = await client.post(f"{OLLAMA_BASE_URL}/api/generate", json={
            "model": OLLAMA_MODEL,
            "prompt": f"{SYSTEM_PROMPT}\n\nSign words: {word_sequence}\nLanguage: {lang_name}",
            "stream": False,
        })
        resp.raise_for_status()
        return resp.json().get("response", word_sequence).strip()


def generate_fallback(words: list[str]) -> str:
    """Simple rule-based sentence when no LLM is available."""
    if not words:
        return ""
    sentence = " ".join(words).lower()
    return sentence[0].upper() + sentence[1:] + "."


def text_to_signs_fallback(text: str) -> list[str]:
    """Map words to glosses; fingerspell unknown tokens."""
    vocab = {s.lower(): s for s in ISL_VOCABULARY}
    phrase_map = {
        "thank you": "THANK_YOU",
        "thankyou": "THANK_YOU",
        "good bye": "GOODBYE",
        "goodbye": "GOODBYE",
    }
    glosses: list[str] = []
    normalized = text.upper().replace(",", " ").replace(".", " ")
    tokens = normalized.split()
    i = 0
    while i < len(tokens):
        pair = f"{tokens[i]} {tokens[i + 1]}".lower() if i + 1 < len(tokens) else ""
        if pair in phrase_map:
            glosses.append(phrase_map[pair])
            i += 2
            continue
        token = tokens[i].lower()
        if token in vocab:
            glosses.append(vocab[token])
        else:
            for char in tokens[i]:
                if char.isalpha():
                    glosses.append(char.upper())
        i += 1
    return glosses


async def text_to_signs_with_openai(text: str) -> list[str]:
    import json
    from openai import AsyncOpenAI

    client = AsyncOpenAI(api_key=OPENAI_API_KEY)
    vocab_str = ", ".join(ISL_VOCABULARY)
    response = await client.chat.completions.create(
        model=OPENAI_MODEL,
        messages=[
            {"role": "system", "content": TEXT_TO_SIGN_PROMPT.format(vocabulary=vocab_str)},
            {"role": "user", "content": text},
        ],
        max_tokens=200,
        temperature=0.2,
    )
    content = response.choices[0].message.content.strip()
    return json.loads(content)


async def text_to_signs_with_ollama(text: str) -> list[str]:
    import json

    vocab_str = ", ".join(ISL_VOCABULARY)
    async with httpx.AsyncClient(timeout=30.0) as client:
        resp = await client.post(f"{OLLAMA_BASE_URL}/api/generate", json={
            "model": OLLAMA_MODEL,
            "prompt": f"{TEXT_TO_SIGN_PROMPT.format(vocabulary=vocab_str)}\n\nText: {text}",
            "stream": False,
        })
        resp.raise_for_status()
        content = resp.json().get("response", "[]").strip()
        return json.loads(content)


@app.get("/health")
async def health():
    return {"status": "healthy", "provider": LLM_PROVIDER}


@app.post("/generate")
async def generate_sentence(request: GenerateRequest):
    try:
        if LLM_PROVIDER == "openai" and OPENAI_API_KEY:
            sentence = await generate_with_openai(request.words, request.language)
        elif LLM_PROVIDER == "ollama":
            sentence = await generate_with_ollama(request.words, request.language)
        else:
            sentence = generate_fallback(request.words)
    except Exception:
        sentence = generate_fallback(request.words)

    return {
        "words": request.words,
        "sentence": sentence,
        "language": request.language,
        "provider": LLM_PROVIDER,
    }


@app.post("/text-to-signs")
async def text_to_signs(request: TextToSignsRequest):
    try:
        if LLM_PROVIDER == "openai" and OPENAI_API_KEY:
            glosses = await text_to_signs_with_openai(request.text)
        elif LLM_PROVIDER == "ollama":
            glosses = await text_to_signs_with_ollama(request.text)
        else:
            glosses = text_to_signs_fallback(request.text)
    except Exception:
        glosses = text_to_signs_fallback(request.text)

    return {
        "text": request.text,
        "glosses": glosses,
        "language": request.language,
        "provider": LLM_PROVIDER,
    }
