import secrets
from datetime import datetime, timedelta, timezone
from ..templates_config import templates
from fastapi import APIRouter, Depends, Request, Form
from fastapi.responses import HTMLResponse, RedirectResponse
from sqlalchemy.orm import Session
from ..database import get_db
from ..models.user import User
from ..models.password_reset import PasswordResetToken
from ..auth import hash_password, get_current_user_optional

router = APIRouter(prefix="/auth", tags=["recovery"])

TOKEN_EXPIRE_HOURS = 2


def crear_enlace(db: Session, user: User) -> str:
    """Ruta de un solo uso para poner una contraseña nueva. Solo la genera un admin
    (panel de usuarios) y se la pasa a la persona: nunca se muestra en una página pública."""
    db.query(PasswordResetToken).filter(PasswordResetToken.user_id == user.id).delete()
    token = secrets.token_urlsafe(32)
    db.add(PasswordResetToken(
        user_id=user.id, token=token,
        expires_at=datetime.now(timezone.utc) + timedelta(hours=TOKEN_EXPIRE_HOURS),
    ))
    db.commit()
    return f"/auth/nueva-contrasena/{token}"


# ── Paso 1: cómo pedirla ─────────────────────────────────────
@router.get("/recuperar", response_class=HTMLResponse)
def recuperar_page(request: Request, db: Session = Depends(get_db)):
    user = get_current_user_optional(request, db)
    if user:
        return RedirectResponse(url="/", status_code=302)
    return templates.TemplateResponse(request, "auth/recuperar.html", {"hide_footer": True})


# ── Paso 2: Nueva contraseña ──────────────────────────────────
@router.get("/nueva-contrasena/{token}", response_class=HTMLResponse)
def nueva_contrasena_page(
    token: str,
    request: Request,
    db: Session = Depends(get_db),
):
    reset = _get_valid_token(db, token)
    if not reset:
        return templates.TemplateResponse(request, "auth/recuperar.html", {
            "error": "El enlace no es válido o ya expiró. Pedí uno nuevo.", "hide_footer": True,
        })
    return templates.TemplateResponse(request, "auth/nueva_contrasena.html", {
        "token": token, "hide_footer": True,
    })


@router.post("/nueva-contrasena/{token}", response_class=HTMLResponse)
def nueva_contrasena_post(
    token: str,
    request: Request,
    password: str = Form(""),
    password2: str = Form(""),
    db: Session = Depends(get_db),
):
    reset = _get_valid_token(db, token)
    if not reset:
        return templates.TemplateResponse(request, "auth/recuperar.html", {
            "error": "El enlace no es válido o ya expiró. Pedí uno nuevo.", "hide_footer": True,
        })

    # Igual que al registrarse e iniciar sesión: sin los espacios de los costados.
    password, password2 = password.strip(), password2.strip()
    errors = []
    if len(password) < 8:
        errors.append("La contraseña debe tener al menos 8 caracteres.")
    if password != password2:
        errors.append("Las contraseñas no coinciden.")

    if errors:
        return templates.TemplateResponse(request, "auth/nueva_contrasena.html", {
            "token": token, "errors": errors, "hide_footer": True,
        }, status_code=422)

    # Actualizar contraseña
    user = db.query(User).filter(User.id == reset.user_id).first()
    user.hashed_password = hash_password(password)

    # Marcar token como usado
    reset.used = True
    db.commit()

    return templates.TemplateResponse(request, "auth/nueva_contrasena.html", {
        "done": True, "hide_footer": True,
    })


def _get_valid_token(db: Session, token: str):
    now = datetime.now(timezone.utc)
    reset = db.query(PasswordResetToken).filter(
        PasswordResetToken.token == token,
        PasswordResetToken.used  == False,       # noqa
        PasswordResetToken.expires_at > now,
    ).first()
    return reset
