from fastapi import FastAPI, Request
from fastapi.exceptions import HTTPException
from fastapi.staticfiles import StaticFiles
from fastapi.responses import PlainTextResponse, RedirectResponse
from starlette.middleware.base import BaseHTTPMiddleware
from .database import Base, SessionLocal
from .routers import auth, main as main_router, coleccion, recovery, mercado, perfil, anuncios, blog, moneda_publica, admin, preguntas, museo
from .auth import NotAuthenticatedException, refresh_session_cookie, sesion_firmada
from .config import get_settings
from . import seguridad
from .csrf import get_csrf_token, set_csrf_cookie, validate_csrf
from contextlib import asynccontextmanager
from urllib.parse import quote
import asyncio, logging, re, secrets
import anyio.to_thread
from sqlalchemy.exc import DataError, OperationalError

from .templates_config import templates as _templates

seguridad.activar_limites(Base)

# Las rutas corren en hilos: una lenta (foto, contraseña, búsqueda) no frena a
# las demás. Son menos que las conexiones a la base, así nunca se quedan sin una.
HILOS = 8


@asynccontextmanager
async def _arranque(app):
    anyio.to_thread.current_default_thread_limiter().total_tokens = HILOS
    yield


app = FastAPI(
    lifespan=_arranque,
    # Sin documentación pública: era el mapa completo de rutas para cualquiera.
    docs_url=None, redoc_url=None, openapi_url=None,
    title="NumisColect",
    description="Plataforma para coleccionistas de monedas",
    version="0.1.0",
)

# Rutas POST excluidas de CSRF (login/registro manejan su propio flujo)
_CSRF_EXEMPT = {"/auth/login", "/auth/registro", "/auth/token"}

_CSRF_MULTIPART = re.compile(rb'name="csrf_token"\r\n\r\n([^\r\n]{1,200})')
# Los envíos con fotos se leen enteros en memoria: de a pocos a la vez.
_ENVIOS_GRANDES = asyncio.Semaphore(3)
_GRANDE = 512 * 1024


def _con_cabeceras(response):
    for k, v in seguridad.CABECERAS.items():
        response.headers.setdefault(k, v)
    if get_settings().https_only:
        response.headers.setdefault("Strict-Transport-Security", seguridad.HSTS)
    return response


class CSRFMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        # Un byte nulo no aparece en ninguna dirección real y Postgres lo rechaza.
        if "\x00" in request.url.path or "%00" in request.url.query:
            return _con_cabeceras(PlainTextResponse("Dirección inválida.", status_code=400))
        if request.method in ("POST", "PUT", "PATCH", "DELETE"):
            if seguridad.tamano_excedido(request, sesion_firmada(request)):
                return _con_cabeceras(PlainTextResponse("El envío es demasiado grande.", status_code=413))
            if int(request.headers.get("content-length") or 0) > _GRANDE:
                async with _ENVIOS_GRANDES:
                    return _con_cabeceras(await self._procesar(request, call_next))
        return _con_cabeceras(await self._procesar(request, call_next))

    async def _procesar(self, request: Request, call_next):
        if request.method == "POST" and request.url.path not in _CSRF_EXEMPT:
            # Leer y cachear el body para que el router pueda leerlo después
            body = await request.body()
            async def receive():
                return {"type": "http.request", "body": body, "more_body": False}
            request._receive = receive

            from urllib.parse import parse_qs
            content_type = request.headers.get("content-type", "")
            form_token = ""
            if "application/x-www-form-urlencoded" in content_type:
                parsed = parse_qs(body.decode("utf-8", errors="replace"))
                form_token = parsed.get("csrf_token", [""])[0]
            elif "multipart/form-data" in content_type:
                # Buscar el token en el body crudo del multipart
                m = _CSRF_MULTIPART.search(body)
                form_token = m.group(1).decode("ascii", errors="replace") if m else ""

            try:
                validate_csrf(request, form_token)
            except HTTPException:
                return _templates.TemplateResponse(
                    request, "403.html", _error_ctx(request), status_code=403
                )

        response = await call_next(request)
        refresh_session_cookie(request, response)
        if "csrf_token" not in request.cookies:
            token = secrets.token_hex(32)
            set_csrf_cookie(response, token)
        return response

app.add_middleware(CSRFMiddleware)

@app.exception_handler(NotAuthenticatedException)
async def not_authenticated_handler(request: Request, exc: NotAuthenticatedException):
    return RedirectResponse(url=f"/auth/login?next={quote(exc.next_url)}", status_code=302)

def _error_ctx(request: Request) -> dict:
    """Las páginas de error también muestran la barra con la sesión iniciada."""
    from .auth import get_current_user_optional
    db = SessionLocal()
    try:
        return {"user": get_current_user_optional(request, db)}
    except Exception:
        return {}
    finally:
        db.close()


@app.exception_handler(DataError)
async def dato_invalido_handler(request: Request, exc: DataError):
    """Un número o texto que no entra en la base es un pedido inválido, no un error del sitio."""
    return PlainTextResponse("Alguno de los datos no es válido.", status_code=422)


@app.exception_handler(OperationalError)
async def base_ocupada_handler(request: Request, exc: OperationalError):
    logging.getLogger("uvicorn.error").error("Base de datos: %s", exc.orig)
    return PlainTextResponse("El sitio está ocupado. Probá de nuevo en unos segundos.",
                             status_code=503, headers={"Retry-After": "5"})


@app.exception_handler(404)
async def not_found_handler(request: Request, exc: HTTPException):
    return _templates.TemplateResponse(request, "404.html", _error_ctx(request), status_code=404)

app.mount("/static", StaticFiles(directory="app/static"), name="static")

app.include_router(main_router.router)
app.include_router(auth.router)
app.include_router(coleccion.router)
app.include_router(recovery.router)
app.include_router(mercado.router)
app.include_router(perfil.router)
app.include_router(anuncios.router)
app.include_router(blog.router)
app.include_router(moneda_publica.router)
app.include_router(moneda_publica.galeria_router)
app.include_router(admin.router)
app.include_router(preguntas.router)
app.include_router(museo.router)
