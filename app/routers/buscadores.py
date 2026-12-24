"""Lo que piden Google y los navegadores en direcciones fijas: robots, mapa del sitio e ícono."""
from xml.sax.saxutils import escape

from fastapi import APIRouter, Depends, Request
from fastapi.responses import FileResponse, PlainTextResponse, Response
from sqlalchemy.orm import Session

from .. import museo_contenido as C
from ..database import get_db
from ..models.blog import BlogPost
from ..models.serie import Serie
from ..templates_config import url_abs

router = APIRouter(tags=["buscadores"])


@router.get("/robots.txt")
def robots(request: Request):
    # Lo personal pide iniciar sesión: los buscadores solo encontrarían el login.
    return PlainTextResponse(
        "User-agent: *\n"
        "Disallow: /auth/\n"
        "Disallow: /coleccion\n"
        "Disallow: /perfil\n"
        f"\nSitemap: {url_abs(request, '/sitemap.xml')}\n"
    )


@router.get("/sitemap.xml")
def mapa_del_sitio(request: Request, db: Session = Depends(get_db)):
    paginas = [("/", None), ("/museo", None), ("/monedas", None), ("/monedas/mas-gustadas", None), ("/blog", None)]
    paginas += [(f"/museo/escuela/{l['slug']}", None) for l in C.LECCIONES]
    paginas += [(f"/museo/serie/{i}", None)
                for (i,) in db.query(Serie.id).filter(Serie.activo == True).order_by(Serie.orden, Serie.id)]
    paginas += [(f"/blog/{slug}", editado or creado) for slug, creado, editado in
                db.query(BlogPost.slug, BlogPost.created_at, BlogPost.updated_at)
                  .filter(BlogPost.publicado == True).order_by(BlogPost.created_at.desc())]
    urls = "".join(
        f"<url><loc>{escape(url_abs(request, ruta))}</loc>"
        + (f"<lastmod>{fecha.date().isoformat()}</lastmod>" if fecha else "") + "</url>\n"
        for ruta, fecha in paginas)
    return Response('<?xml version="1.0" encoding="UTF-8"?>\n'
                    '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + urls + "</urlset>\n",
                    media_type="application/xml")


@router.get("/favicon.ico")
def icono():
    return FileResponse("app/static/img/icons/favicon-white.ico", media_type="image/x-icon",
                        headers={"Cache-Control": "public, max-age=604800"})
