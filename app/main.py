from fastapi import FastAPI, Request
from fastapi.exception_handlers import http_exception_handler, request_validation_exception_handler
from fastapi.exceptions import HTTPException, RequestValidationError
from fastapi.staticfiles import StaticFiles
from fastapi.responses import PlainTextResponse, RedirectResponse
from starlette.exceptions import HTTPException as StarletteHTTPException
from starlette.middleware.base import BaseHTTPMiddleware
from .database import Base, SessionLocal
from .routers import auth, main as main_router, coleccion, recovery, mercado, perfil, anuncios, blog, moneda_publica, admin, preguntas, museo, buscadores
from .auth import NotAuthenticatedException, refresh_session_cookie, sesion_firmada
from .config import get_settings
from . import seguridad
from .csrf import guardar_cookie, validate_csrf
from contextlib import asynccontextmanager
from urllib.parse import parse_qs, quote, urlencode
import asyncio, logging, re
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
                return _con_cabeceras(pagina_error(request, 413))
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
                return pagina_error(request, 403, "El formulario venció",
                                    "Volvé atrás, recargá la página y envialo de nuevo.")

        response = await call_next(request)
        refresh_session_cookie(request, response)
        guardar_cookie(request, response)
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


# ── Páginas de error ─────────────────────────────────────────────────────────
_ERRORES = {
    400: ("Pedido inválido", "Alguno de los datos no es válido."),
    403: ("Acceso denegado", "Esta sección no está disponible para tu cuenta."),
    404: ("Página no encontrada", "La dirección que ingresaste no existe o fue movida."),
    405: ("Página no encontrada", "La dirección que ingresaste no existe o fue movida."),
    413: ("El envío es demasiado grande", "Probá con menos fotos o con fotos más livianas."),
    422: ("Faltan datos", "Falta completar algo o hay un dato que no es válido."),
    503: ("El sitio está ocupado", "Probá de nuevo en unos segundos."),
}


def _es_navegacion(request: Request) -> bool:
    """Una persona abriendo una página, no un fetch del sitio (que espera JSON)."""
    return "text/html" in request.headers.get("accept", "") and request.headers.get("x-fetch") != "1"


def pagina_error(request: Request, status: int, titulo: str = "", detalle: str = ""):
    t, d = _ERRORES.get(status, ("Algo salió mal", "Probá de nuevo en unos segundos."))
    return _templates.TemplateResponse(
        request, "error.html",
        {**_error_ctx(request), "codigo": status, "titulo": titulo or t, "detalle": detalle or d},
        status_code=status,
    )


@app.exception_handler(StarletteHTTPException)
async def http_error_handler(request: Request, exc: StarletteHTTPException):
    if exc.status_code in (404, 405):
        return pagina_error(request, exc.status_code)
    if not _es_navegacion(request):
        return await http_exception_handler(request, exc)
    # Se muestra el motivo si lo escribió el sitio (los de la librería están en inglés, sin punto final).
    propio = exc.detail if isinstance(exc.detail, str) and exc.detail.endswith(".") else ""
    return pagina_error(request, exc.status_code, detalle=propio)


@app.exception_handler(RequestValidationError)
async def pedido_invalido_handler(request: Request, exc: RequestValidationError):
    if not _es_navegacion(request):
        return await request_validation_exception_handler(request, exc)
    if request.method != "GET":
        return pagina_error(request, 422)
    # ?pagina=xx o ?anio=: se saca el filtro roto y se sigue con el resto.
    malos = {str(e["loc"][1]) for e in exc.errors() if e["loc"][0] == "query" and len(e["loc"]) > 1}
    if malos and malos <= set(request.query_params):
        qs = urlencode([(k, v) for k, v in request.query_params.multi_items() if k not in malos])
        return RedirectResponse(url=request.url.path + (f"?{qs}" if qs else ""), status_code=302)
    return pagina_error(request, 404)


@app.exception_handler(DataError)
async def dato_invalido_handler(request: Request, exc: DataError):
    """Un número o texto que no entra en la base es un pedido inválido, no un error del sitio."""
    if not _es_navegacion(request):
        return PlainTextResponse("Alguno de los datos no es válido.", status_code=422)
    return pagina_error(request, 422, "Dato inválido", "Alguno de los datos no es válido.")


@app.exception_handler(OperationalError)
async def base_ocupada_handler(request: Request, exc: OperationalError):
    logging.getLogger("uvicorn.error").error("Base de datos: %s", exc.orig)
    if not _es_navegacion(request):
        return PlainTextResponse("El sitio está ocupado. Probá de nuevo en unos segundos.",
                                 status_code=503, headers={"Retry-After": "5"})
    return _templates.TemplateResponse(request, "ocupado.html", {}, status_code=503,
                                       headers={"Retry-After": "5"})


@app.exception_handler(Exception)
async def fallo_handler(request: Request, exc: Exception):
    """El error queda en el registro; a la persona se le muestra una página, no texto en inglés."""
    if not _es_navegacion(request):
        return _con_cabeceras(PlainTextResponse("Error del servidor.", status_code=500))
    return _con_cabeceras(_templates.TemplateResponse(request, "ocupado.html", {"fallo": True}, status_code=500))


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
app.include_router(buscadores.router)
