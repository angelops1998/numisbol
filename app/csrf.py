import hmac
import hashlib
import secrets
from fastapi import Request, HTTPException
from .config import get_settings

_COOKIE = "csrf_token"
_DURACION = 60 * 60 * 24 * 400   # como la sesión: un formulario abierto hace días sigue sirviendo


def _sign(token: str) -> str:
    key = get_settings().secret_key.encode()
    return hmac.new(key, token.encode(), hashlib.sha256).hexdigest()


def firma_formulario(request: Request) -> str:
    """Valor del campo oculto. En la primera visita todavía no hay cookie: se crea el
    token acá y el middleware lo manda con la misma página, así el primer envío vale."""
    token = request.cookies.get(_COOKIE)
    if not token:
        token = getattr(request.state, "csrf_nuevo", None)
        if not token:
            token = request.state.csrf_nuevo = secrets.token_hex(32)
    return _sign(token)


def guardar_cookie(request: Request, response) -> None:
    token = getattr(request.state, "csrf_nuevo", None)
    if token:
        # Lax: con Strict el navegador no la manda al llegar desde un enlace de WhatsApp.
        response.set_cookie(_COOKIE, token, httponly=True, samesite="lax", max_age=_DURACION,
                            secure=get_settings().https_only)


def validate_csrf(request: Request, form_token: str):
    cookie_token = request.cookies.get(_COOKIE)
    if not cookie_token or not form_token:
        raise HTTPException(status_code=403, detail="Token CSRF inválido.")
    expected = _sign(cookie_token)
    if not hmac.compare_digest(expected.encode(), form_token.encode()):
        raise HTTPException(status_code=403, detail="Token CSRF inválido.")
