from fastapi.templating import Jinja2Templates
from markupsafe import Markup
from pathlib import Path
import markdown as md
import json
import hmac
import hashlib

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

def render_md(text: str) -> Markup:
    _md.reset()
    return Markup(_md.convert(text or ""))

def tojson_filter(value, indent=None):
    return Markup(json.dumps(value, ensure_ascii=False, default=str))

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
