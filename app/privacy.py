"""Privacy safeguards: PII redaction and safe, permission-checked image storage."""
import io
import re
import uuid
from pathlib import Path
from typing import Tuple

from fastapi import HTTPException, UploadFile
from PIL import Image, UnidentifiedImageError

from app.config import settings

# Redact accidental personal identifiers before storing user text
EMAIL_RE = re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")
KG_PHONE_RE = re.compile(
    r"(?:\+?996[\s\-()]*)?(?:0[\s\-()]*)?(?:5\d{2}|7\d{2}|2\d{2}|9\d{2}|312|3222)[\s\-()]*\d{3}[\s\-()]*\d{3}\b"
)
GENERIC_PHONE_RE = re.compile(r"\+\d{1,3}[\s\-()]*(?:\d[\s\-()]*){7,12}\d")
ID_NUMBER_RE = re.compile(r"\b(?:ID|AN)\s*\d{7}\b|\b\d{14}\b", re.IGNORECASE)

ALLOWED_IMAGE_FORMATS = {"JPEG": ".jpg", "PNG": ".png", "WEBP": ".webp"}


def sanitize_text(text: str) -> Tuple[str, bool]:
    """Strip accidental personal contact or national ID info from public text."""
    if not text:
        return "", False
    cleaned = text.strip()
    redacted = False
    for pattern, token in (
        (EMAIL_RE, "[email redacted]"),
        (KG_PHONE_RE, "[phone redacted]"),
        (GENERIC_PHONE_RE, "[phone redacted]"),
        (ID_NUMBER_RE, "[id redacted]"),
    ):
        updated = pattern.sub(token, cleaned)
        if updated != cleaned:
            redacted = True
            cleaned = updated
    return cleaned, redacted


async def save_verified_image(upload: UploadFile, photo_permission: bool) -> str:
    """Validate image, require explicit permission, strip EXIF metadata, and save safely."""
    if not photo_permission:
        raise HTTPException(
            status_code=400,
            detail="Explicit permission is required before uploading a photograph.",
        )

    raw = await upload.read()
    if not raw:
        raise HTTPException(status_code=400, detail="Uploaded image file is empty.")
    if len(raw) > settings.MAX_UPLOAD_BYTES:
        raise HTTPException(status_code=400, detail="Image exceeds the 5 MB size limit.")

    try:
        with Image.open(io.BytesIO(raw)) as img:
            fmt = (img.format or "").upper()
            if fmt not in ALLOWED_IMAGE_FORMATS:
                raise HTTPException(
                    status_code=400,
                    detail="Only JPEG, PNG, and WEBP photographs are supported.",
                )
            # Re-encode pixel data without EXIF/GPS metadata to protect user privacy
            rgb_img = img.convert("RGB") if fmt == "JPEG" else img.convert("RGBA")
            rgb_img.thumbnail((1600, 1600))
            settings.UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
            ext = ALLOWED_IMAGE_FORMATS[fmt]
            filename = f"{uuid.uuid4().hex}{ext}"
            target: Path = settings.UPLOAD_DIR / filename
            save_kwargs = {"quality": 85} if fmt in {"JPEG", "WEBP"} else {}
            rgb_img.save(target, format=fmt, **save_kwargs)
            return filename
    except HTTPException:
        raise
    except (UnidentifiedImageError, OSError):
        raise HTTPException(status_code=400, detail="Invalid or corrupted image file.")


def delete_uploaded_image(filename: str | None) -> None:
    if not filename:
        return
    safe_name = Path(filename).name
    target = settings.UPLOAD_DIR / safe_name
    if target.exists() and target.is_file():
        try:
            target.unlink()
        except OSError:
            pass
