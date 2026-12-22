from fastapi.templating import Jinja2Templates
from markupsafe import Markup
from pathlib import Path
import markdown as md
import json
import hmac
import hashlib
import os
import threading
import nh3

templates = Jinja2Templates(directory="app/templates")

_STATIC_DIR = Path("app/static")
_static_versions: dict[str, str] = {}

def static_v(path: str) -> str:
    """URL de un estático con ?v=<mtime> para que el navegador no sirva caché vieja."""
    if path not in _static_versions:
        try:
            _static_versions[path] = str(int((_STATIC_DIR / path).stat().st_mtime))
        except OSError:
            _static_versions[path] = "0"
    return f"/static/{path}?v={_static_versions[path]}"

templates.env.globals["static_v"] = static_v

def _csrf_input(request) -> Markup:
    from .config import get_settings
    cookie_token = request.cookies.get("csrf_token", "")
    signed = hmac.new(get_settings().secret_key.encode(), cookie_token.encode(), hashlib.sha256).hexdigest()
    return Markup(f'<input type="hidden" name="csrf_token" value="{signed}">')

templates.env.globals["csrf_input"] = _csrf_input

_md = md.Markdown(extensions=["extra", "nl2br"])

_md_lock = threading.Lock()   # el conversor guarda estado: de a uno

def render_md(text: str) -> Markup:
    """Markdown → HTML sin scripts, eventos ni enlaces javascript:."""
    with _md_lock:
        _md.reset()
        html = _md.convert(text or "")
    return Markup(nh3.clean(html))

# Dentro de un <script>, un "</script>" en un dato cerraría la etiqueta.
_ESCAPES_JS = {ord("<"): "\\u003c", ord(">"): "\\u003e", ord("&"): "\\u0026",
               ord("'"): "\\u0027", 0x2028: "\\u2028", 0x2029: "\\u2029"}

def tojson_filter(value, indent=None):
    return Markup(json.dumps(value, ensure_ascii=False, default=str).translate(_ESCAPES_JS))

templates.env.filters["markdown"] = render_md
templates.env.filters["tojson"]   = tojson_filter


# ── Aviso al admin: pregunta nueva en la comunidad ───────────────────────────
# Solo este usuario ve el aviso.
AVISO_PREGUNTAS_USUARIO = "angelops"


def _clave_visto(user_id: int) -> str:
    return f"preguntas_visto_{user_id}"


def avisos_preguntas(user) -> list:
    """Preguntas de otros usuarios publicadas después de la última que el admin vio."""
    if not user or not getattr(user, "is_admin", False) or user.username != AVISO_PREGUNTAS_USUARIO:
        return []
    from .database import SessionLocal
    from .models.pregunta import Pregunta
    from .models.setting import AppSetting
    db = SessionLocal()
    try:
        fila = db.get(AppSetting, _clave_visto(user.id))
        if fila is None:
            # Primera vez: arrancar desde la última pregunta existente, sin avisar el pasado.
            ultimo = db.query(Pregunta.id).order_by(Pregunta.id.desc()).limit(1).scalar() or 0
            db.add(AppSetting(key=_clave_visto(user.id), value=str(ultimo)))
            db.commit()
            return []
        visto = int(fila.value or 0)
        return (db.query(Pregunta.id, Pregunta.titulo)
                  .filter(Pregunta.id > visto, Pregunta.user_id != user.id)
                  .order_by(Pregunta.id.desc()).limit(10).all())
    except Exception:
        return []
    finally:
        db.close()


def marcar_preguntas_vistas(db, user) -> None:
    from .models.pregunta import Pregunta
    from .models.setting import AppSetting
    ultimo = db.query(Pregunta.id).order_by(Pregunta.id.desc()).limit(1).scalar() or 0
    fila = db.get(AppSetting, _clave_visto(user.id))
    if fila is None:
        db.add(AppSetting(key=_clave_visto(user.id), value=str(ultimo)))
    else:
        fila.value = str(ultimo)
    db.commit()


templates.env.globals["avisos_preguntas"] = avisos_preguntas


# ── Miniaturas: las tarjetas muestran ~200px, no la foto entera de 1600px ─────
# Decodificar fotos grandes mientras se hace scroll es lo que más traba en el celular.
_UPLOADS = _STATIC_DIR / "img" / "uploads"
_miniaturas: dict[str, str] = {}

def miniatura(url: str, lado: int = 480) -> str:
    """URL de una copia chica (WebP) de una foto subida; se genera la primera vez que se pide."""
    if not url or not url.startswith("/static/img/uploads/") or "/t/" in url:
        return url or ""
    clave = f"{url}@{lado}"
    if clave in _miniaturas:
        return _miniaturas[clave]
    nombre = url.split("?", 1)[0].rsplit("/", 1)[-1]
    origen = _UPLOADS / nombre
    destino = _UPLOADS / "t" / f"{lado}-{Path(nombre).stem}.webp"
    resultado = url
    try:
        if not destino.exists() or destino.stat().st_mtime < origen.stat().st_mtime:
            from PIL import Image
            destino.parent.mkdir(parents=True, exist_ok=True)
            with Image.open(origen) as img:
                img.thumbnail((lado, lado), Image.LANCZOS)
                tmp = destino.with_suffix(f".{os.getpid()}-{threading.get_ident()}.tmp")
                img.save(tmp, "WEBP", quality=80, method=4)
                tmp.replace(destino)
        resultado = f"/static/img/uploads/t/{destino.name}"
    except Exception:
        resultado = url
    _miniaturas[clave] = resultado
    return resultado

templates.env.globals["miniatura"] = miniatura
