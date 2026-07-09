from __future__ import annotations

import imghdr
from io import BytesIO
from pathlib import Path

from fastapi import HTTPException
from PIL import Image, UnidentifiedImageError

GENERIC_CONTENT_TYPES = {
    "",
    "application/octet-stream",
    "binary/octet-stream",
}

EXTENSION_TO_MIME = {
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".jpe": "image/jpeg",
    ".png": "image/png",
    ".webp": "image/webp",
    ".bmp": "image/bmp",
    ".gif": "image/gif",
    ".heic": "image/heic",
    ".heif": "image/heif",
}


def _guess_mime_from_bytes(contents: bytes) -> str | None:
    kind = imghdr.what(None, h=contents)
    if kind == "jpeg":
        return "image/jpeg"
    if kind:
        return f"image/{kind}"
    return None


def prepare_image_upload(
    contents: bytes,
    filename: str | None,
    content_type: str | None,
) -> tuple[bytes, str, str]:
    """Validate and normalize uploads to JPEG bytes for the vision pipeline."""
    if not contents:
        raise HTTPException(status_code=400, detail="Empty image file.")

    ext = Path(filename or "").suffix.lower()
    mime = (content_type or "").split(";")[0].strip().lower()

    if mime in GENERIC_CONTENT_TYPES:
        mime = EXTENSION_TO_MIME.get(ext, "") or _guess_mime_from_bytes(contents) or ""

    if not mime and ext in EXTENSION_TO_MIME:
        mime = EXTENSION_TO_MIME[ext]

    if ext in {".heic", ".heif"} or mime in {"image/heic", "image/heif"}:
        raise HTTPException(
            status_code=400,
            detail="HEIC/HEIF not supported. Save as JPEG or PNG and upload again.",
        )

    try:
        image = Image.open(BytesIO(contents))
        image.load()
    except UnidentifiedImageError as exc:
        raise HTTPException(
            status_code=400,
            detail="Unsupported image format. Use JPEG, PNG, WebP, BMP, or GIF.",
        ) from exc
    except Exception as exc:
        raise HTTPException(
            status_code=400,
            detail=f"Could not read image: {exc}",
        ) from exc

    if image.mode not in ("RGB", "L"):
        image = image.convert("RGB")
    elif image.mode == "L":
        image = image.convert("RGB")

    output = BytesIO()
    image.save(output, format="JPEG", quality=90)
    normalized = output.getvalue()
    safe_name = Path(filename or "upload.jpg").name or "upload.jpg"
    if not safe_name.lower().endswith((".jpg", ".jpeg")):
        safe_name = f"{Path(safe_name).stem}.jpg"

    return normalized, "image/jpeg", safe_name
