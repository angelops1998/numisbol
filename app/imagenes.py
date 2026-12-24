"""Guardado de imágenes subidas: todo se convierte a WebP comprimido y sin metadatos."""
import io
import os
import shutil
import threading
import uuid
from typing import Optional

from fastapi import HTTPException, UploadFile
from PIL import Image, ImageOps, UnidentifiedImageError

UPLOAD_DIR = "app/static/img/uploads"
os.makedirs(UPLOAD_DIR, exist_ok=True)

MAX_UPLOAD_BYTES = 15 * 1024 * 1024  # lo que se acepta del navegador (se comprime después)
WEBP_QUALITY = 82
Image.MAX_IMAGE_PIXELS = 60_000_000

# "Bombas": un archivo chico que al abrirse ocupa gigas. El JPEG se decodifica ya
# achicado, así que aguanta fotos de 60 MP; los demás se abren enteros en memoria.
FORMATOS = ("JPEG", "PNG", "WEBP", "GIF")   # las MPO (fotos dobles de algunos celulares) entran como JPEG
MAX_PIXELES = {"JPEG": 60_000_000, "MPO": 60_000_000}
MAX_PIXELES_OTROS = 25_000_000
# Con menos espacio libre que esto no se aceptan fotos: un disco lleno tira la base.
MIN_DISCO_LIBRE = 2 * 1024 ** 3
_una_a_la_vez = threading.Lock()


class ImagenDemasiadoGrande(ValueError):
    pass


def comprimir(data: bytes, max_side: int = 1600) -> bytes:
    """Devuelve la imagen como WebP: rotada según EXIF, achicada y sin metadatos."""
    img = Image.open(io.BytesIO(data), formats=FORMATOS)
    if img.width * img.height > MAX_PIXELES.get(img.format, MAX_PIXELES_OTROS):
        raise ImagenDemasiadoGrande(img.size)
    img.draft("RGB", (max_side, max_side))   # solo JPEG: decodifica a 1/2, 1/4 o 1/8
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
    if shutil.disk_usage(UPLOAD_DIR).free < MIN_DISCO_LIBRE:
        raise HTTPException(status_code=503, detail="Por ahora no se pueden subir fotos.")
    try:
        with _una_a_la_vez:
            webp = comprimir(data, max_side)
    except (ImagenDemasiadoGrande, Image.DecompressionBombError):
        raise HTTPException(status_code=413, detail="La imagen tiene demasiada resolución.")
    except (UnidentifiedImageError, OSError, ValueError, SyntaxError):
        # Antes se guardaba todo sin la foto y sin avisar.
        raise HTTPException(status_code=422, detail="No pudimos leer una de las fotos. Probá con una en JPG o PNG.")
    filename = f"{uuid.uuid4().hex}.webp"
    with open(os.path.join(UPLOAD_DIR, filename), "wb") as f:
        f.write(webp)
    return f"/static/img/uploads/{filename}"
