"""Museo: recorrido público por las series del catálogo y escuela de numismática."""
import re
from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import HTMLResponse
from sqlalchemy.orm import Session, selectinload

from ..templates_config import templates
from ..database import get_db
from ..auth import get_current_user_optional
from ..models.serie import Serie
from .. import museo_contenido as C
from .main import _EPOCAS, _epoca_de

router = APIRouter(prefix="/museo", tags=["museo"])

_ROMANOS = ["I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX", "X"]
_NIVEL = {c: i for i, (c, *_rest) in enumerate(C.RAREZAS)}  # 0 = la más rara


def rareza(nota: str | None) -> str | None:
    """Código de rareza a partir de la nota libre de una variante."""
    n = (nota or "").lower()
    if not n:
        return None
    if "una conocida" in n or "única" in n or "unica" in n:
        return "U"
    if "extremadamente" in n:
        return "ER"
    if "rarísima" in n or "rarisima" in n:
        return "RR"
    if "muy rara" in n:
        return "MR"
    if "rara" in n:
        return "R"
    if "escasa" in n:
        return "E"
    if "muy común" in n or "muy comun" in n:
        return "MC"
    if "común" in n or "comun" in n:
        return "C"
    return None


_RAR_RE = re.compile(r"\b(una conocida|[úu]nica|extremadamente rara|rar[íi]sima|muy rara|rara|escasa|muy com[úu]n|com[úu]n)\b\??\.?", re.I)


def sin_rareza(nota: str | None) -> str:
    """La nota sin la palabra de rareza, que ya se muestra como chip."""
    if len(nota or "") > 60:  # descripción larga: la rareza va dentro de la frase
        return nota
    return _RAR_RE.sub("", nota or "").strip(" .").strip()


def _anios(nombre: str) -> list[int]:
    return [int(a) for a in re.findall(r"\b1[89]\d\d\b|\b20\d\d\b", nombre)]


def _medalla(nombre: str) -> list[str]:
    """Texto para la medalla dibujada: ['8 S', '1827', 'REPUBLICA BOLIVIANA'],
    o la ruta de una foto si la serie ya la tiene."""
    up = nombre.upper()
    if up.startswith("8 SOLES 1859 TOSTONES FRIAS VARIEDAD 1"):
        return "img/home/soles1859_8_bt_r.webp"  # la cara de la fecha por defecto
    if up.startswith("4 SOLES 1859 TOSTONES FRIAS VARIEDAD 1"):
        return "img/home/soles1859_4_bt_r.webp"  # la cara de la fecha por defecto
    if up.startswith("REALES") and "1825" in up:
        return "img/home/reales1825_a.webp"
    if up.startswith("8 SOLES 1827"):
        return "img/home/soles1827_8_a.webp"
    if up.startswith("4 SOLES 1827"):
        return "img/home/soles1827_4_r.webp"  # la cara de la fecha, como en los 8 soles
    if up.startswith("2 SOLES 1827"):
        return "img/home/soles1827_2_r.webp"  # la cara de la fecha por defecto
    if up.startswith("1 SOL 1849 ORURO"):
        return "img/home/soles1849_1_r.webp"  # la cara de la fecha por defecto
    if up.startswith("1 SOL 1855 LA PAZ ESTILO POTOSI"):
        return "img/home/lapaz1855_1_r.webp"  # la cara de la fecha por defecto
    if up.startswith("1/2 SOL 1858 - 1859 LA PAZ"):
        return "img/home/lapaz1858_half_r.webp"  # la cara de la fecha por defecto
    if up.startswith("1 SOL 1857 - 1859 LA PAZ"):
        return "img/home/lapaz1857_1_r.webp"  # la cara de la fecha por defecto
    if up.startswith("1/2 SOL 1855 - 1856 LA PAZ"):
        return "img/home/lapaz1856_half_r.webp"  # la cara de la fecha por defecto
    if up.startswith("1 SOL 1855 - 1856 LA PAZ"):
        return "img/home/lapaz1856_1_r.webp"  # la cara de la fecha por defecto
    if up.startswith("2 SOLES 1855 - 1856 LA PAZ"):
        return "img/home/lapaz1855_2_r.webp"  # la cara de la fecha por defecto
    if up.startswith("4 SOLES 1855 - 1859 LA PAZ"):
        return "img/home/lapaz1855_4_r.webp"  # la cara de la fecha por defecto
    if up.startswith("2 SOLES 1854 LA PAZ ESTILO POTOSI"):
        return "img/home/lapaz1854_2_r.webp"  # la cara de la fecha por defecto
    if up.startswith("4 SOLES 1853 - 1855 LA PAZ"):
        return "img/home/lapaz1853_4p_r.webp"  # la cara de la fecha por defecto
    if up.startswith("2 SOLES 1853 LA PAZ CABEZA"):
        return "img/home/lapaz1853_2_r.webp"  # la cara de la fecha por defecto
    if up.startswith("4 SOLES 1853 LA PAZ CABEZA"):
        return "img/home/lapaz1853_4_r.webp"  # la cara de la fecha por defecto
    if up.startswith("1/2 SOL 1856 - 1858"):
        return "img/home/soles1856_half_r.webp"  # la cara de la fecha por defecto
    if up.startswith("1 SOL 1855 - 1858"):
        return "img/home/soles1855_1_r.webp"  # la cara de la fecha por defecto
    if up.startswith("2 SOLES 1854 - 1858"):
        return "img/home/soles1854_2_r.webp"  # la cara de la fecha por defecto
    if up.startswith("4 SOLES 1853 - 1858"):
        return "img/home/soles1853_4d_r.webp"  # la cara de la fecha por defecto
    if up.startswith("8 SOLES 1854"):
        return "img/home/soles1854_8d_r.webp"  # la cara de la fecha por defecto
    if up.startswith("1/2 SOL 1854"):
        return "img/home/soles1854_half_r.webp"  # la cara de la fecha por defecto
    if up.startswith("1 SOL 1854"):
        return "img/home/soles1854_1_r.webp"  # la cara de la fecha por defecto
    if up.startswith("1/4 SOL 1852"):
        return "img/home/cuartillo1852_a.webp"  # la cara de la fecha por defecto
    if up == "1/2 SOL 1853":
        return "img/home/soles1853_half_r.webp"  # la cara de la fecha por defecto
    if up == "1 SOL 1853":
        return "img/home/soles1853_1_r.webp"  # la cara de la fecha por defecto
    if up == "2 SOLES 1853":
        return "img/home/soles1853_2_r.webp"  # la cara de la fecha por defecto
    if up == "4 SOLES 1853":
        return "img/home/soles1853_4_r.webp"  # la cara de la fecha por defecto
    if up.startswith("8 SOLES 1852"):
        return "img/home/soles1852_8_r.webp"  # la cara de la fecha por defecto
    if up.startswith("8 SOLES 1848"):
        return "img/home/soles1848_8_r.webp"  # la cara de la fecha por defecto
    if up.startswith("8 SOLES 1840"):
        return "img/home/soles1840_8_r.webp"  # la cara de la fecha por defecto
    if up.startswith("1/2 SOL 1830"):
        return "img/home/soles1830_half_r.webp"  # la cara de la fecha por defecto
    if up.startswith("1 SOL 1830"):
        return "img/home/soles1830_1_r.webp"  # la cara de la fecha por defecto
    if up.startswith("2 SOLES 1830"):
        return "img/home/soles1830_2_r.webp"  # la cara de la fecha por defecto
    if up.startswith("4 SOLES 1830"):
        return "img/home/soles1830_4_r.webp"  # la cara de la fecha por defecto
    if up.startswith("1 SOL 1849 ORURO"):
        return "img/home/oruro1849_4_r.webp"  # el 4 soles único; la cara de la fecha por defecto
    if up.startswith("1/2 SOL 1827"):
        return "img/home/soles1827_half_r.webp"  # la cara de la fecha por defecto
    if up.startswith("1 SOL 1827"):
        return "img/home/soles1827_1_r.webp"  # la cara de la fecha por defecto
    m = re.match(r"\s*(\d+(?:/\d+)?)\s+([A-ZÁÉÍÓÚ]+)", nombre.upper())
    den = f"{m.group(1)} {m.group(2)[:3] if m.group(2).startswith('CENT') else m.group(2)[0]}" if m else nombre.split()[0][:6]
    a = _anios(nombre)
    return [den, str(a[0]) if a else "", "REPUBLICA BOLIVIANA"]


# Otra cara de las series con foto, para que la moneda de la ficha se dé vuelta.
_REVERSOS = {
    "img/home/soles1859_4_bt_r.webp": "img/home/soles1859_4_bt_a.webp",
    "img/home/soles1859_8_bt_r.webp": "img/home/soles1859_8_bt_a.webp",
    "img/home/reales1825_a.webp": "img/home/reales1825_r.webp",
    "img/home/soles1827_8_a.webp": "img/home/soles1827_8_b.webp",
    "img/home/soles1827_4_r.webp": "img/home/soles1827_4_a.webp",
    "img/home/soles1827_2_r.webp": "img/home/soles1827_2_a.webp",
    "img/home/soles1827_1_r.webp": "img/home/soles1827_1_a.webp",
    "img/home/soles1849_1_r.webp": "img/home/soles1849_1_a.webp",
    "img/home/soles1848_8_r.webp": "img/home/soles1848_8_a.webp",
    "img/home/soles1852_8_r.webp": "img/home/soles1852_8_a.webp",
    "img/home/soles1853_4_r.webp": "img/home/soles1853_4_a.webp",
    "img/home/soles1854_half_r.webp": "img/home/soles1854_half_a.webp",
    "img/home/lapaz1855_1_r.webp": "img/home/lapaz1855_1_a.webp",
    "img/home/lapaz1858_half_r.webp": "img/home/lapaz1858_half_a.webp",
    "img/home/lapaz1857_1_r.webp": "img/home/lapaz1857_1_a.webp",
    "img/home/lapaz1856_half_r.webp": "img/home/lapaz1856_half_a.webp",
    "img/home/lapaz1856_1_r.webp": "img/home/lapaz1856_1_a.webp",
    "img/home/lapaz1855_2_r.webp": "img/home/lapaz1855_2_a.webp",
    "img/home/lapaz1855_4_r.webp": "img/home/lapaz1855_4_a.webp",
    "img/home/lapaz1854_2_r.webp": "img/home/lapaz1854_2_a.webp",
    "img/home/lapaz1853_4p_r.webp": "img/home/lapaz1853_4p_a.webp",
    "img/home/lapaz1853_2_r.webp": "img/home/lapaz1853_2_a.webp",
    "img/home/lapaz1853_4_r.webp": "img/home/lapaz1853_4_a.webp",
    "img/home/soles1856_half_r.webp": "img/home/soles1856_half_a.webp",
    "img/home/soles1855_1_r.webp": "img/home/soles1855_1_a.webp",
    "img/home/soles1854_2_r.webp": "img/home/soles1854_2_a.webp",
    "img/home/soles1853_4d_r.webp": "img/home/soles1853_4d_a.webp",
    "img/home/soles1854_8d_r.webp": "img/home/soles1854_8d_a.webp",
    "img/home/soles1854_1_r.webp": "img/home/soles1854_1_a.webp",
    "img/home/cuartillo1852_a.webp": "img/home/cuartillo1852_r.webp",
    "img/home/soles1853_half_r.webp": "img/home/soles1853_half_a.webp",
    "img/home/soles1853_1_r.webp": "img/home/soles1853_1_a.webp",
    "img/home/soles1853_2_r.webp": "img/home/soles1853_2_a.webp",
    "img/home/soles1840_8_r.webp": "img/home/soles1840_8_a.webp",
    "img/home/soles1830_half_r.webp": "img/home/soles1830_half_a.webp",
    "img/home/soles1830_1_r.webp": "img/home/soles1830_1_a.webp",
    "img/home/soles1830_2_r.webp": "img/home/soles1830_2_a.webp",
    "img/home/soles1830_4_r.webp": "img/home/soles1830_4_a.webp",
    "img/home/soles1827_half_r.webp": "img/home/soles1827_half_a.webp",
    "img/home/oruro1849_4_r.webp": "img/home/oruro1849_4_a.webp",
}


# Fotos propias de una variante concreta (id en serie_variantes): (cara, otra cara).
_FOTOS_VARIANTE = {
    183: ("img/home/lapaz1856_4_r.webp", "img/home/lapaz1856_4_a.webp"),
    235: ("img/home/soles1849_4c_r.webp", "img/home/soles1849_4c_a.webp"),
    127: ("img/home/soles1849_socn_a.webp", "img/home/soles1849_socn_r.webp"),
    169: ("img/home/soles1841_costitucin_a.webp", "img/home/soles1841_costitucin_r.webp"),
    35: ("img/home/soles1830_half_5p_r.webp", "img/home/soles1830_half_5p_a.webp"),
    151: ("img/home/soles1854_4d_prueba_r.webp", "img/home/soles1854_4d_prueba_a.webp"),
    138: ("img/home/cuartillo1853_a.webp", "img/home/cuartillo1853_r.webp"),
    236: ("img/home/oruro1849_prueba_a.webp", "img/home/oruro1849_prueba_r.webp"),
}


# Detalle ampliado de una variante concreta: (imagen, texto al pie).
_DETALLE_VARIANTE = {
    186: (("img/home/lapaz1859_4_ngc_a.webp", "img/home/lapaz1859_4_ngc_r.webp"),
          "El ejemplar de 1859 certificado por la NGC (Fine Details, anverso rayado), en su encapsulado: anverso y reverso."),
    175: (("img/home/lapaz1853_4p_ngc_a.webp", "img/home/lapaz1853_4p_ngc_r.webp"),
          "El ejemplar certificado por la NGC como VF30, en su encapsulado: anverso y reverso."),
    237: ("img/home/soles1853_1_error.webp",
          "Detalle del reverso: donde debería estar la I de BOLIVIANA, el cuño trae una L."),
}


def _ficha(s: Serie, epocas: dict) -> dict:
    anios = _anios(s.nombre) or [v.anio for v in s.variantes if v.anio]
    rars = [r for r in (rareza(v.nota) for v in s.variantes) if r]
    top = min(rars, key=_NIVEL.get) if rars else None
    key = _epoca_de(s.nombre, anios)
    return {
        "id": s.id, "nombre": s.nombre, "descripcion": s.descripcion or "",
        "desde": min(anios) if anios else None, "hasta": max(anios) if anios else None,
        "n": len(s.variantes), "top": top, "medalla": _medalla(s.nombre),
        "reverso": _REVERSOS.get(m) if isinstance(m := _medalla(s.nombre), str) else None,
        "epoca": key, "sala": epocas.get(key),
    }


# Historia extra de algunas salas (párrafos propios, se muestran bajo el título).
_SALA_HISTORIA = {
    "frias": [
        "Primero, qué era el feble: moneda con menos plata de la que su valor dice, es decir, de ley baja. Las primeras monedas de la república (1827-1829) tenían 0.903 de fino, unos 10 dineros 20 granos. Desde la ley de 1829 el fino bajó a 8 dineros, o sea 0.667, y esas monedas \"feble\" siguieron saliendo más de veinte años. Al Estado le dejaba ganancia, pero cada moneda valía menos por su metal.",
        "Con José María Linares en el gobierno, su ministro Tomás Frías impulsó la reforma del 17 de agosto de 1859: plata de 10 dineros 20 granos y un peso fuerte de 400 granos. La idea era terminar con casi treinta años de moneda feble, de baja ley, que Potosí, La Paz y Oruro venían acuñando desde la ley de 1829.",
        "Todos los valores salieron en plata de buena ley, más chicos y livianos: el 8 soles baja a unos 20 g. Se acuñaron en Potosí hasta 1863 y son las últimas monedas de plata del siglo XIX con Bolívar, ahora en un busto muy estilizado.",
        "El nombre: \"Frías\" es el apellido del ministro que hizo la reforma. \"Tostón\" viene del italiano testone, \"cabeza grande\", palabra que se usó para monedas de plata con una cabeza grabada y que en el mundo hispano terminó nombrando piezas grandes de plata, como las de 4 reales. En Bolivia el apodo se quedó en las monedas gruesas de plata, y a las de 1859 se les sumó el apellido para distinguirlas de los tostones febles anteriores.",
        "El año 1859 tiene varias variedades, algunas muy raras, sobre todo en 8 soles. Por eso esta sala se ordena por variedades: con peso, sin peso y con Pº. Las dos mulas de la serie se exponen en la sala VII, junto a otras mulas.",
    ],
    "lapaz": [
        "La Casa de Moneda de La Paz nació por decreto en 1851, bajo el gobierno de Manuel Isidoro Belzu, y empezó a acuñar en 1853. Funcionaba en una casona antigua en pleno centro de la ciudad. Fue la tercera ceca del país: antes estuvieron Potosí (la de siempre) y Oruro, que trabajó solo en 1849.",
        "Acuñó únicamente plata: monedas de 4 soles, 2 soles, 1 sol y 1/2 sol, además de seis medallas conmemorativas. Le dejaba al Estado unos 32.656 pesos de ganancia al año en promedio. Aun así, el gobierno de Linares la cerró en 1859 porque las utilidades eran pocas y mantener las máquinas y el edificio salía caro. La plata en pasta y lo que quedaba se mandó a la Tesorería de Potosí, y algunos empleados pasaron a la ceca potosina.",
        "Por eso las monedas de 1859 son tan raras. Ese año Bolivia vivía una crisis: los precios se habían disparado por tanta moneda feble, y la ceca estaba casi sin fondos. En marzo se rebajaron los sueldos en un tercio por falta de trabajo, y el edificio estaba tan deteriorado que el director temía su destrucción. A fines de junio ya no había plata ni para comprar pastas, y los mineros vendían su producción a particulares para cobrar al contado. La reforma monetaria del 17 de agosto dio un respiro: la ceca pidió cuños nuevos y en octubre recibió plata (438 marcos enviados y 420 confiscados como contrabando) para volver a acuñar. Pero el 24 de octubre el ministro Tomás Frías ordenó cerrarla. Casi no alcanzó a producir con esa ley nueva, y de ahí la escasez de las piezas de 1859.",
        "El edificio siguió su camino: fue colegio (el Ayacucho), facultad de Derecho, cuartel y luego propiedad de la Sociedad Católica San José. En 1972 se expropió el terreno para levantar el Palacio de Telecomunicaciones. Gran parte de estos datos salió a la luz en 2016, en el libro «Casa de Moneda de La Paz» del municipio paceño (Jorge Silva Candia y Ricardo Quiroga), armado con documentos de los archivos de Potosí y Sucre. La crisis de 1859 sigue el relato de Horace P. Flatt en «The troubled history of the La Paz Mint».",
    ],
}


# Texto de una sala cuando en el museo difiere del de la época en el inicio.
_SALA_TEXTO = {
    "frias": "Con peso, sin peso y con Pº: las variedades de un capítulo corto, lleno de detalles para el ojo entrenado. Sus dos mulas están en la sala VII, junto a otras mulas.",
}


def _salas(db: Session):
    series = (db.query(Serie).filter(Serie.activo == True)
              .options(selectinload(Serie.variantes)).order_by(Serie.orden, Serie.id).all())
    salas, por_key = [], {}
    for i, (key, titulo, texto, visual) in enumerate(_EPOCAS):
        sala = {"key": key, "num": _ROMANOS[i], "titulo": titulo, "texto": texto, "historia": _SALA_HISTORIA.get(key),
                "visual": visual, "series": []}
        salas.append(sala)
        por_key[key] = sala
    fichas = [_ficha(s, por_key) for s in series]
    for f in fichas:
        por_key[f["epoca"]]["series"].append(f)
    salas = [s for s in salas if s["series"]]
    for s in salas:
        a = [x for f in s["series"] for x in (f["desde"], f["hasta"]) if x]
        s["cuando"] = (f"{min(a)}–{max(a)}" if min(a) != max(a) else str(min(a))) if a else ""
        s["variantes"] = sum(f["n"] for f in s["series"])
    return salas, series, fichas


def _con_curiosidades(salas: list[dict], fichas: list[dict]) -> list[dict]:
    """Las salas del catálogo más la de mulas, errores, pruebas y conmemorativas. Las series que
    esa sala expone (piezas con "serie") salen de la sala de su época, salvo las marcadas con "queda". Va solo en
    el museo: el avance por series de la colección las sigue contando en su época."""
    cur = C.CURIOSIDADES
    piezas = [p for g in cur["grupos"] for p in g["piezas"]]
    sala = {**cur, "num": _ROMANOS[len(salas)], "especial": True, "series": [], "piezas": len(piezas)}
    movidas = {p["serie"] for p in piezas if p.get("serie") and not p.get("queda")}
    for f in fichas:
        if f["id"] in movidas:
            f["sala"] = sala
    for s in salas:
        s["series"] = [f for f in s["series"] if f["id"] not in movidas]
        s["variantes"] = sum(f["n"] for f in s["series"])
        s["texto"] = _SALA_TEXTO.get(s["key"], s["texto"])
    return salas + [sala]


def _detalle(nota: str | None) -> str:
    """Rasgo corto de la variante (denominación, mula, tipo) sacado de su nota."""
    for parte in re.split(r"[.\r\n]+", _RAR_RE.sub("", nota or "")):
        parte = parte.strip(" ,;?")
        if parte:
            if len(parte) > 40:
                return ""
            if parte.isupper():  # en mayúsculas: se baja todo menos lo citado entre comillas
                parte = re.sub(r'"[^"]*"|[^"]+', lambda m: m.group() if m.group().startswith('"') else m.group().lower(), parte)
                parte = parte[0].upper() + parte[1:]
            return parte
    return ""


def _mas_raras(series, fichas, codigo: str) -> list[dict]:
    """Series con variantes de la rareza dada, en el orden del catálogo."""
    out = []
    for s, f in zip(series, fichas):
        vs = [v for v in s.variantes if rareza(v.nota) == codigo]
        if vs:
            out.append({"ficha": f, "variantes": [{
                "anio": v.anio or "", "det": _detalle(v.nota),
                "lugar": " · ".join(p for p in ((v.ensayador or "").split(" — ")[0].strip(), v.ceca or "") if p),
            } for v in vs]})
    return out


def _ctx(request, db, **kw):
    return {"user": get_current_user_optional(request, db), "rarezas": C.RAREZAS, **kw}


@router.get("", response_class=HTMLResponse)
def museo_index(request: Request, db: Session = Depends(get_db)):
    salas, series, fichas = _salas(db)
    salas = _con_curiosidades(salas, fichas)
    grupos = lambda *gs: [g for g in gs if g["series"]]
    secciones = [s for s in (
        {"id": "piezas-unicas", "kicker": "Ejemplares únicos", "titulo": "Piezas únicas",
         "bajada": "Monedas de las que se conoce un solo ejemplar en el mundo.",
         "grupos": grupos({"id": "unicas", "titulo": "Una conocida", "series": _mas_raras(series, fichas, "U"),
                           "texto": "se conoce un solo ejemplar"})},
        {"id": "mas-raras", "kicker": "Las joyas del catálogo", "titulo": "Las más raras",
         "bajada": "Las variantes más difíciles de conseguir de todo el catálogo boliviano.",
         "grupos": grupos(
             {"id": "extremadamente-raras", "titulo": "Extremadamente raras", "series": _mas_raras(series, fichas, "ER"),
              "texto": "se conoce apenas un puñado de ejemplares"},
             {"id": "rarisimas", "titulo": "Rarísimas", "series": _mas_raras(series, fichas, "RR"),
              "texto": "aparecen muy de vez en cuando en subastas"})},
    ) if s["grupos"]]
    return templates.TemplateResponse(request, "museo/index.html", _ctx(
        request, db, salas=salas, secciones=secciones, piezas=C.PIEZAS, lecciones=C.LECCIONES, modulos=C.MODULOS,
        glosario=C.GLOSARIO, total_series=len(series),
        total_variantes=sum(len(s.variantes) for s in series),
    ))


@router.get("/sala/{key}", response_class=HTMLResponse)
def museo_sala(key: str, request: Request, db: Session = Depends(get_db)):
    salas, _, fichas = _salas(db)
    salas = _con_curiosidades(salas, fichas)
    idx = next((i for i, s in enumerate(salas) if s["key"] == key), None)
    if idx is None:
        raise HTTPException(404)
    return templates.TemplateResponse(request, "museo/sala.html", _ctx(
        request, db, sala=salas[idx], salas=salas,
        prev=salas[idx - 1] if idx > 0 else None,
        next=salas[idx + 1] if idx + 1 < len(salas) else None,
    ))


@router.get("/serie/{serie_id}", response_class=HTMLResponse)
def museo_serie(serie_id: int, request: Request, db: Session = Depends(get_db)):
    salas, series, fichas = _salas(db)
    _con_curiosidades(salas, fichas)   # deja en cada ficha la sala donde se expone
    idx = next((i for i, s in enumerate(series) if s.id == serie_id), None)
    if idx is None:
        raise HTTPException(404)
    s = series[idx]
    variantes = [{"v": v, "r": rareza(v.nota), "nota": sin_rareza(v.nota) if rareza(v.nota) else (v.nota or ""),
                 "fotos": _FOTOS_VARIANTE.get(v.id),
                 "detalle": _DETALLE_VARIANTE.get(v.id)} for v in s.variantes]
    niveles = {x["r"] for x in variantes if x["r"]}
    # Si todas tienen la misma rareza no hay una "más difícil": se oculta el dato.
    top = min(niveles, key=_NIVEL.get) if len(niveles) > 1 else None
    dificiles = [" · ".join(p for p in (str(x["v"].anio or ""), (x["v"].ensayador or "").split(" — ")[0].strip()) if p)
                 for x in variantes if top and x["r"] == top]
    cols = {k: any(getattr(v, k) for v in s.variantes) for k in ("ensayador", "ceca", "mintage")}
    return templates.TemplateResponse(request, "museo/serie.html", _ctx(
        request, db, serie=s, ficha=fichas[idx], variantes=variantes, cols=cols, dificiles=dificiles,
        prev=fichas[idx - 1] if idx > 0 else None,
        next=fichas[idx + 1] if idx + 1 < len(fichas) else None,
    ))


@router.get("/escuela/{slug}", response_class=HTMLResponse)
def museo_leccion(slug: str, request: Request, db: Session = Depends(get_db)):
    idx = next((i for i, l in enumerate(C.LECCIONES) if l["slug"] == slug), None)
    if idx is None:
        raise HTTPException(404)
    L = C.LECCIONES
    return templates.TemplateResponse(request, "museo/leccion.html", _ctx(
        request, db, leccion=L[idx], grados=C.GRADOS,
        prev=L[idx - 1] if idx > 0 else None,
        next=L[idx + 1] if idx + 1 < len(L) else None,
    ))
