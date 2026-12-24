from fastapi.templating import Jinja2Templates
from markupsafe import Markup
from pathlib import Path
import markdown as md
import json
import os
import threading
import nh3

from . import formato
from .csrf import firma_formulario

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
    return Markup(f'<input type="hidden" name="csrf_token" value="{firma_formulario(request)}">')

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
templates.env.filters["mes_anio"] = formato.mes_anio
templates.env.filters["fecha_larga"] = formato.fecha_larga
templates.env.filters["telefono"] = formato.telefono


def url_abs(request, ruta: str) -> str:
    """Dirección completa, para compartir: WhatsApp no entiende rutas sueltas."""
    from .config import get_settings
    esquema = "https" if get_settings().https_only else request.url.scheme
    return f"{esquema}://{request.url.netloc}{ruta if ruta.startswith('/') else '/' + ruta}"

templates.env.globals["url_abs"] = url_abs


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

def miniatura(url: str, lado: int = 480, ext: str = "webp") -> str:
    """URL de una copia chica de una foto subida; se genera la primera vez que se pide.
    En "jpg" es para compartir: varias apps no muestran la vista previa de un WebP."""
    if not url or not url.startswith("/static/img/uploads/") or "/t/" in url:
        return url or ""
    clave = f"{url}@{lado}.{ext}"
    if clave in _miniaturas:
        return _miniaturas[clave]
    nombre = url.split("?", 1)[0].rsplit("/", 1)[-1]
    origen = _UPLOADS / nombre
    destino = _UPLOADS / "t" / f"{lado}-{Path(nombre).stem}.{ext}"
    resultado = url
    try:
        if not destino.exists() or destino.stat().st_mtime < origen.stat().st_mtime:
            from PIL import Image
            destino.parent.mkdir(parents=True, exist_ok=True)
            with Image.open(origen) as img:
                img.thumbnail((lado, lado), Image.LANCZOS)
                tmp = destino.with_suffix(f".{os.getpid()}-{threading.get_ident()}.tmp")
                if ext == "jpg":
                    if img.mode != "RGB":   # moneda recortada: el fondo transparente va oscuro
                        fondo = Image.new("RGB", img.size, (22, 23, 27))
                        img = img.convert("RGBA")
                        fondo.paste(img, mask=img.getchannel("A"))
                        img = fondo
                    img.save(tmp, "JPEG", quality=82, optimize=True)
                else:
                    img.save(tmp, "WEBP", quality=80, method=4)
                tmp.replace(destino)
        resultado = f"/static/img/uploads/t/{destino.name}"
    except Exception:
        resultado = url
    _miniaturas[clave] = resultado
    return resultado

templates.env.globals["miniatura"] = miniatura
