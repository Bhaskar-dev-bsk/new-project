import uuid
from datetime import datetime

from app.schemas import FrameDetectionResponse, HandLandmarks
from app.services.client import vision_client, recognition_client

_word_buffers: dict[str, list[str]] = {}


def get_word_buffer(session_id: str) -> list[str]:
    return _word_buffers.get(session_id, [])


def clear_word_buffer(session_id: str) -> None:
    _word_buffers.pop(session_id, None)


def append_words_to_buffer(session_id: str, words: list[str]) -> list[str]:
    buffer = _word_buffers.setdefault(session_id, [])
    for word in words:
        if word and (not buffer or buffer[-1] != word):
            buffer.append(word)
    return buffer


async def detect_from_image_bytes(
    contents: bytes,
    filename: str,
    content_type: str,
    session_id: str,
    *,
    update_buffer: bool = True,
    upload_mode: bool = False,
) -> FrameDetectionResponse:
    if not session_id:
        session_id = f"sess_{uuid.uuid4().hex[:12]}"

    files = {"file": (filename or "frame.jpg", contents, content_type or "image/jpeg")}

    vision_params = {"upload_mode": "true"} if upload_mode else None
    vision_result = await vision_client.post("/landmarks", files=files, params=vision_params)

    landmarks = HandLandmarks(
        left_hand=vision_result.get("left_hand"),
        right_hand=vision_result.get("right_hand"),
    )

    detected_sign = None
    confidence = 0.0
    hands_detected = vision_result.get("hands_detected", 0)
    brightness = vision_result.get("brightness")
    hint = vision_result.get("hint")

    if vision_result.get("left_hand") or vision_result.get("right_hand"):
        rec_result = await recognition_client.post("/classify", json={
            "left_hand": vision_result.get("left_hand"),
            "right_hand": vision_result.get("right_hand"),
        })
        detected_sign = rec_result.get("sign")
        confidence = rec_result.get("confidence", 0.0)

        if (
            update_buffer
            and detected_sign
            and detected_sign != "UNKNOWN"
            and confidence >= 0.55
        ):
            buffer = _word_buffers.setdefault(session_id, [])
            if not buffer or buffer[-1] != detected_sign:
                buffer.append(detected_sign)

    return FrameDetectionResponse(
        session_id=session_id,
        landmarks=landmarks,
        detected_sign=detected_sign,
        confidence=confidence,
        timestamp=datetime.utcnow(),
        hands_detected=int(hands_detected or 0),
        brightness=brightness,
        hint=hint,
    )
