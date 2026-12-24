from datetime import datetime, timedelta, timezone
from typing import Optional
from urllib.parse import urlsplit
import hashlib
import hmac
import jwt
import bcrypt
from fastapi import Depends, HTTPException, status, Request
from fastapi.responses import RedirectResponse
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session
from .database import get_db
from .models.user import User
from .config import get_settings

settings = get_settings()

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/auth/token", auto_error=False)


def _bytes(password: str) -> bytes:
    """bcrypt usa hasta 72 bytes; con más, la librería tira error."""
    return password.encode("utf-8", "replace").replace(b"\x00", b"")[:72]


def verify_password(plain_password: str, hashed_password: str) -> bool:
    return bcrypt.checkpw(_bytes(plain_password), hashed_password.encode())


def hash_password(password: str) -> str:
    return bcrypt.hashpw(_bytes(password), bcrypt.gensalt()).decode()


# Duración de la sesión: 400 días es el máximo que aceptan los navegadores
# para una cookie. Se renueva sola con el uso (ver refresh_session_cookie).
SESSION_DAYS = 400


def create_access_token(data: dict, expires_delta: Optional[timedelta] = None) -> str:
    to_encode = data.copy()
    expire = datetime.now(timezone.utc) + (expires_delta or timedelta(days=SESSION_DAYS))
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, settings.secret_key, algorithm=settings.algorithm)


def huella(user: User) -> str:
    """Marca de la contraseña actual dentro de la sesión: al cambiarla, todas las
    sesiones abiertas (también una robada) dejan de servir."""
    return hmac.new(settings.secret_key.encode(), user.hashed_password.encode(), hashlib.sha256).hexdigest()[:20]


# Las sesiones de antes de este cambio no traen huella. Se aceptan hasta esta
# fecha y se renuevan solas en la primera visita, sin echar a nadie.
_SIN_HUELLA_HASTA = datetime(2027, 2, 1, tzinfo=timezone.utc)


def _leer_token(request: Request) -> Optional[dict]:
    token = get_token_from_cookie(request)
    if not token:
        return None
    try:
        payload = jwt.decode(token, settings.secret_key, algorithms=[settings.algorithm])
    except jwt.PyJWTError:
        return None
    return payload if payload.get("sub") else None


def sesion_firmada(request: Request) -> bool:
    """¿Trae una sesión emitida por el sitio? No consulta la base."""
    return _leer_token(request) is not None


def set_session_cookie(response, user: User) -> None:
    _poner_cookie(response, user.username, huella(user))


def _poner_cookie(response, username: str, pv: str) -> None:
    response.set_cookie(
        key="access_token",
        value=create_access_token(data={"sub": username, "pv": pv}),
        httponly=True,
        max_age=60 * 60 * 24 * SESSION_DAYS,
        samesite="lax",
        secure=settings.https_only,
    )


def refresh_session_cookie(request: Request, response) -> None:
    """Renueva la sesión (como mucho una vez al día) mientras el usuario la use."""
    sesion = getattr(request.state, "sesion", None)   # la deja get_current_user_optional
    if not sesion:
        return
    if any(k == b"set-cookie" and v.startswith(b"access_token=") for k, v in response.raw_headers):
        return  # login/logout ya manejan la cookie
    username, pv, vence, tenia_huella = sesion
    remaining = datetime.fromtimestamp(vence, timezone.utc) - datetime.now(timezone.utc)
    if not tenia_huella or remaining < timedelta(days=SESSION_DAYS - 1):
        _poner_cookie(response, username, pv)


def get_user_by_email(db: Session, email: str) -> Optional[User]:
    return db.query(User).filter(User.email == email).first()


def get_user_by_username(db: Session, username: str) -> Optional[User]:
    return db.query(User).filter(User.username == username).first()


def get_user_by_alias(db: Session, alias: str) -> Optional[User]:
    """Por el nombre público que va en los enlaces (User.alias)."""
    return get_user_by_username(db, alias) or (
        db.query(User).filter(User.username.startswith(alias + "@", autoescape=True)).order_by(User.id).first())


_CLAVE_FALSA = hash_password("sin-usuario")


def authenticate_user(db: Session, email: str, password: str) -> Optional[User]:
    user = get_user_by_email(db, email.strip().lower())
    # Sin usuario se compara igual contra una clave falsa: si no, la demora
    # delata qué correos están registrados.
    ok = verify_password(password, user.hashed_password if user else _CLAVE_FALSA)
    return user if user and ok else None


def get_token_from_cookie(request: Request) -> Optional[str]:
    return request.cookies.get("access_token")


def get_current_user_optional(
    request: Request,
    db: Session = Depends(get_db),
) -> Optional[User]:
    """Devuelve el usuario actual si está autenticado, o None."""
    payload = _leer_token(request)
    if not payload:
        return None
    user = get_user_by_username(db, payload["sub"])
    if not user or user.is_active is False:
        return None
    pv, actual = payload.get("pv"), huella(user)
    if pv is None:
        if datetime.now(timezone.utc) > _SIN_HUELLA_HASTA:
            return None
    elif not hmac.compare_digest(str(pv).encode(), actual.encode()):
        return None
    request.state.sesion = (user.username, actual, payload.get("exp", 0), pv is not None)
    return user


class NotAuthenticatedException(Exception):
    def __init__(self, next_url: str = "/"):
        self.next_url = next_url


def _volver_a(request: Request) -> str:
    """Adónde seguir después de iniciar sesión: la misma página con sus filtros o, si
    la sesión venció al enviar un formulario, la página donde estaba ese formulario."""
    if request.method == "GET":
        return request.url.path + (f"?{request.url.query}" if request.url.query else "")
    origen = urlsplit(request.headers.get("referer", ""))
    return origen.path or "/" if origen.netloc == request.url.netloc else "/"


def get_current_user(
    request: Request,
    db: Session = Depends(get_db),
) -> User:
    """Devuelve el usuario actual o redirige al login."""
    user = get_current_user_optional(request, db)
    if not user:
        raise NotAuthenticatedException(next_url=_volver_a(request))
    if not user.is_active:
        raise HTTPException(status_code=400, detail="Usuario inactivo")
    return user
