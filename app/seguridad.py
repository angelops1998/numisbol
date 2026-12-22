"""Defensas comunes a todo el sitio: cabeceras, límites de tamaño y redirecciones seguras."""
import math
from urllib.parse import urlsplit

from fastapi import HTTPException
from sqlalchemy import Integer, Numeric, String, Text, event, inspect

# ── Cabeceras ────────────────────────────────────────────────────────────────
# Las páginas usan scripts en línea, por eso 'unsafe-inline'; lo que se corta es
# cargar código de otros sitios, mandar formularios afuera y embeber la página.
_CSP = "; ".join([
    "default-src 'self'",
    "script-src 'self' 'unsafe-inline'",
    "style-src 'self' 'unsafe-inline' https://fonts.googleapis.com",
    "font-src 'self' https://fonts.gstatic.com",
    "img-src 'self' data: blob: https:",
    "connect-src 'self'",
    "object-src 'none'",
    "base-uri 'self'",
    "form-action 'self'",
    "frame-ancestors 'self'",
])
CABECERAS = {
    "Content-Security-Policy": _CSP,
    "X-Content-Type-Options": "nosniff",
    "X-Frame-Options": "SAMEORIGIN",
    "Referrer-Policy": "strict-origin-when-cross-origin",
    "Permissions-Policy": "geolocation=(), microphone=(), payment=()",
}
HSTS = "max-age=31536000"

# ── Tamaño de los envíos ─────────────────────────────────────────────────────
MAX_BODY_ANONIMO = 64 * 1024          # login y registro: texto corto
MAX_BODY = 11 * 1024 * 1024           # con sesión: fotos (nginx corta en 10 MB)


def tamano_excedido(request, con_sesion: bool) -> bool:
    if "chunked" in request.headers.get("transfer-encoding", "").lower():
        return True   # nginx siempre manda Content-Length
    try:
        n = int(request.headers.get("content-length") or 0)
    except ValueError:
        return True
    return n < 0 or n > (MAX_BODY if con_sesion else MAX_BODY_ANONIMO)


# ── Redirecciones ────────────────────────────────────────────────────────────
def ruta_interna(url: str | None, defecto: str = "/") -> str:
    """La url si es una ruta de este sitio; si no, defecto (evita ?next=https://otro)."""
    u = (url or "").strip()
    if not u.startswith("/") or u.startswith("//") or "\\" in u or any(ord(c) < 32 for c in u):
        return defecto
    try:
        p = urlsplit(u)
    except ValueError:
        return defecto
    return defecto if p.scheme or p.netloc else u


# ── Límites de lo que se guarda ──────────────────────────────────────────────
MAX_TEXTO = 20_000
MAX_TEXTO_COLUMNA = {"blog_posts.contenido": 200_000}
_MAX_INT = 2_147_483_647


def _revisar(columna, valor):
    if isinstance(valor, str):
        if "\x00" in valor:
            raise HTTPException(422, "El texto tiene caracteres no permitidos.")
        if isinstance(columna.type, String):   # Text hereda de String
            tope = columna.type.length
            if tope is None or isinstance(columna.type, Text):
                tope = MAX_TEXTO_COLUMNA.get(f"{columna.table.name}.{columna.name}", MAX_TEXTO)
            if len(valor) > tope:
                raise HTTPException(422, f"El texto es demasiado largo (máximo {tope} caracteres).")
    elif isinstance(valor, (int, float)) and not isinstance(valor, bool):
        if not math.isfinite(valor):
            raise HTTPException(422, "El número no es válido.")
        if isinstance(columna.type, Integer) and abs(valor) > _MAX_INT:
            raise HTTPException(422, "El número es demasiado grande.")
        if isinstance(columna.type, Numeric) and columna.type.precision:
            if abs(valor) >= 10 ** (columna.type.precision - (columna.type.scale or 0)):
                raise HTTPException(422, "El número es demasiado grande.")


def _antes_de_guardar(mapper, connection, target):
    estado = inspect(target)
    for attr in mapper.column_attrs:
        if estado.attrs[attr.key].history.has_changes():
            _revisar(attr.columns[0], getattr(target, attr.key))


def activar_limites(base) -> None:
    event.listen(base, "before_insert", _antes_de_guardar, propagate=True)
    event.listen(base, "before_update", _antes_de_guardar, propagate=True)
