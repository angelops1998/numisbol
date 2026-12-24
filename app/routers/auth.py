import re
from ..templates_config import templates
from ..formato import telefono
from ..seguridad import ruta_interna
from fastapi import APIRouter, Depends, Request, Form
from fastapi.responses import HTMLResponse, RedirectResponse
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError
from ..database import get_db
from ..models.user import User
from ..auth import (
    hash_password,
    authenticate_user,
    set_session_cookie,
    get_current_user_optional,
)

router = APIRouter(prefix="/auth", tags=["auth"])

_USUARIO = re.compile(r"[a-z0-9_.-]{3,30}")
_EMAIL = re.compile(r"[^@\s<>\"'(),;:\\]{1,64}@[a-z0-9-]+(\.[a-z0-9-]+)+")


@router.get("/registro", response_class=HTMLResponse)
def registro_page(request: Request, db: Session = Depends(get_db)):
    user = get_current_user_optional(request, db)
    if user:
        return RedirectResponse(url="/", status_code=302)
    return templates.TemplateResponse(request, "auth/registro.html", {
        "next": ruta_interna(request.query_params.get("next")), "hide_footer": True})


@router.post("/registro", response_class=HTMLResponse)
def registro(
    request: Request,
    username: str = Form(""),
    email: str = Form(""),
    password: str = Form(""),
    full_name: str = Form(""),
    whatsapp: str = Form(""),
    sitio_web: str = Form(""),
    next: str = Form("/"),
    db: Session = Depends(get_db),
):
    next = ruta_interna(next)
    if sitio_web:   # solo un bot completa el campo oculto
        return RedirectResponse(url="/", status_code=302)
    errors = []

    if not username.strip():
        errors.append("El nombre de usuario es obligatorio.")
    elif len(username.strip()) < 3:
        errors.append("El nombre de usuario debe tener al menos 3 caracteres.")
    elif not _USUARIO.fullmatch(username.strip().lower()):
        errors.append("El nombre de usuario puede tener hasta 30 letras sin tilde, números, puntos y guiones.")
    if not email.strip():
        errors.append("El correo electrónico es obligatorio.")
    elif len(email.strip()) > 255 or not _EMAIL.fullmatch(email.strip().lower()):
        errors.append("El correo electrónico no es válido.")
    if len(full_name.strip()) > 100:
        errors.append("El nombre completo es demasiado largo.")
    password = password.strip()
    if not password:
        errors.append("La contraseña es obligatoria.")
    elif len(password) < 8:
        errors.append("La contraseña debe tener al menos 8 caracteres.")

    if errors:
        return templates.TemplateResponse(
            request, "auth/registro.html",
            {"errors": errors, "form": {"username": username, "email": email, "full_name": full_name, "whatsapp": whatsapp}, "next": next, "hide_footer": True},
            status_code=422,
        )

    hashed = hash_password(password)
    new_user = User(
        username=username.lower().strip(),
        email=email.lower().strip(),
        hashed_password=hashed,
        full_name=full_name.strip() or None,
        whatsapp=telefono(whatsapp),
    )
    try:
        db.add(new_user)
        db.commit()
        db.refresh(new_user)
    except IntegrityError:
        db.rollback()
        errors.append("El nombre de usuario o email ya está en uso.")
        return templates.TemplateResponse(
            request, "auth/registro.html",
            {"errors": errors, "form": {"username": username, "email": email, "full_name": full_name, "whatsapp": whatsapp}, "next": next, "hide_footer": True},
            status_code=422,
        )

    response = RedirectResponse(url=next, status_code=302)
    set_session_cookie(response, new_user)
    return response


@router.get("/login", response_class=HTMLResponse)
def login_page(request: Request, db: Session = Depends(get_db)):
    user = get_current_user_optional(request, db)
    if user:
        return RedirectResponse(url="/", status_code=302)
    next_url = ruta_interna(request.query_params.get("next"))
    return templates.TemplateResponse(request, "auth/login.html", {"next": next_url, "hide_footer": True})


@router.post("/login", response_class=HTMLResponse)
def login(
    request: Request,
    email: str = Form(""),
    password: str = Form(""),
    next: str = Form("/"),
    db: Session = Depends(get_db),
):
    # Validación manual para mostrar errores en HTML, no JSON
    next = ruta_interna(next)
    if not email.strip() or not password.strip():
        return templates.TemplateResponse(
            request, "auth/login.html",
            {"error": "Completá el correo y la contraseña.", "next": next, "form": {"email": email}, "hide_footer": True},
            status_code=422,
        )

    # El teclado del celular suele agregar un espacio al final.
    user = authenticate_user(db, email, password.strip())
    if not user and password != password.strip():
        user = authenticate_user(db, email, password)
    if not user:
        return templates.TemplateResponse(
            request, "auth/login.html",
            {"error": "Email o contraseña incorrectos.", "next": next, "form": {"email": email}, "hide_footer": True},
            status_code=401,
        )
    if not user.is_active:
        return templates.TemplateResponse(
            request, "auth/login.html",
            {"error": "Tu cuenta está desactivada.", "next": next, "hide_footer": True},
            status_code=401,
        )

    response = RedirectResponse(url=next, status_code=302)
    set_session_cookie(response, user)
    return response


@router.get("/logout")
def logout():
    response = RedirectResponse(url="/auth/login", status_code=302)
    response.delete_cookie("access_token")
    return response
