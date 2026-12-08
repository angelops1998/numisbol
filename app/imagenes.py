"""Guardado de imágenes subidas: todo se convierte a WebP comprimido y sin metadatos."""
import io
import os
import uuid
from typing import Optional

from fastapi import HTTPException, UploadFile
from PIL import Image, ImageOps, UnidentifiedImageError

UPLOAD_DIR = "app/static/img/uploads"
os.makedirs(UPLOAD_DIR, exist_ok=True)

MAX_UPLOAD_BYTES = 15 * 1024 * 1024  # lo que se acepta del navegador (se comprime después)
WEBP_QUALITY = 82
Image.MAX_IMAGE_PIXELS = 60_000_000  # evita "bombas" de descompresión


def comprimir(data: bytes, max_side: int = 1600) -> bytes:
    """Devuelve la imagen como WebP: rotada según EXIF, achicada y sin metadatos."""
    img = Image.open(io.BytesIO(data))
    img = ImageOps.exif_transpose(img)
    con_alpha = img.mode in ("RGBA", "LA", "PA") or (img.mode == "P" and "transparency" in img.info)
    img = img.convert("RGBA" if con_alpha else "RGB")
    img.thumbnail((max_side, max_side), Image.LANCZOS)
    out = io.BytesIO()
    img.save(out, "WEBP", quality=WEBP_QUALITY, method=6)
    return out.getvalue()


def save_upload(file: UploadFile, max_side: int = 1600) -> Optional[str]:
    if not file or not file.filename:
        return None
    data = file.file.read(MAX_UPLOAD_BYTES + 1)
    if not data:
        return None
    if len(data) > MAX_UPLOAD_BYTES:
        raise HTTPException(status_code=413, detail="La imagen no puede superar 15 MB.")
    try:
        webp = comprimir(data, max_side)
    except (UnidentifiedImageError, OSError, Image.DecompressionBombError):
        return None
    filename = f"{uuid.uuid4().hex}.webp"
    with open(os.path.join(UPLOAD_DIR, filename), "wb") as f:
        f.write(webp)
    return f"/static/img/uploads/{filename}"
