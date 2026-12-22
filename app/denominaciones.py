"""Denominaciones: "8 soles", "1/2 sol", "20 centavos".

Sirven para filtrar la colección y las series con un select. La denominación
se saca de los campos de la moneda (denomination + currency_unit) y, si están
vacíos, del nombre ("1Boliviano", "Mil pesos bolivianos", "50 bolivianod"…),
porque mucha gente carga todo en el nombre.

Cada denominación tiene una clave corta para la URL y el HTML: "sol:8",
"sol:1/2", "peso-boliviano:1". "sol:" es "todos los soles".
"""
import re
import unicodedata
from fractions import Fraction
from functools import lru_cache

# Primero las unidades de Bolivia, en orden histórico; el resto va alfabético.
ORDEN_BOLIVIA = ["Real", "Escudo", "Sol", "Boliviano", "Centavo", "Peso boliviano"]

NUMEROS = {
    "un": "1", "uno": "1", "una": "1", "medio": "1/2", "media": "1/2",
    "cuarto": "1/4", "dos": "2", "tres": "3", "cuatro": "4", "cinco": "5",
    "ocho": "8", "diez": "10", "veinte": "20", "cincuenta": "50",
    "cien": "100", "mil": "1000",
}


def norm(s: str | None) -> str:
    s = unicodedata.normalize("NFD", s or "")
    return "".join(c for c in s if unicodedata.category(c) != "Mn").lower().strip()


def slug(unidad: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", norm(unidad)).strip("-")


@lru_cache(maxsize=1)
def _unidades() -> dict:
    """{forma normalizada (singular y plural): unidad canónica}."""
    from .routers.coleccion import CURRENCY_UNITS
    m = {}
    for u in CURRENCY_UNITS:
        n = norm(u)
        for f in (n, n + "s", n + "es"):
            m.setdefault(f, u)
    return m


def unidad(texto: str | None) -> str | None:
    """'soles' → 'Sol', 'Pesos bolivianos' → 'Peso boliviano', 'bolivianod' → 'Boliviano'."""
    n = norm(texto)
    if not n:
        return None
    if re.match(r"pesos?\s+bolivian", n):
        return "Peso boliviano"
    m = _unidades()
    if n in m:
        return m[n]
    w = n.split()[0]
    if w in m:
        return m[w]
    # Erratas al final: "bolivianod", "centavoss".
    cand = [f for f in m if len(f) >= 4 and w.startswith(f) and len(w) - len(f) <= 2]
    return m[max(cand, key=len)] if cand else None


def valor(texto: str | None) -> str | None:
    """'8' → '8', '1.000' → '1000', '½' → '1/2', 'medio' → '1/2'."""
    n = norm(texto).replace("½", "1/2").replace("¼", "1/4").replace(" ", "")
    if not n:
        return None
    if n in NUMEROS:
        return NUMEROS[n]
    if re.fullmatch(r"\d{1,3}(\.\d{3})+", n):
        n = n.replace(".", "")
    if re.fullmatch(r"\d+/\d+", n):
        a, b = n.split("/")
        return f"{int(a)}/{int(b)}" if int(b) else None
    if re.fullmatch(r"\d+", n):
        return str(int(n))
    if re.fullmatch(r"\d+[.,]\d+", n):
        f = Fraction(n.replace(",", "."))
        return str(f.numerator) if f.denominator == 1 else f"{f.numerator}/{f.denominator}"
    return None


_NUM_RE = r"\d{1,3}(?:\.\d{3})+|\d+/\d+|\d+(?:[.,]\d+)?|" + "|".join(sorted(NUMEROS, key=len, reverse=True))
_FRASE = re.compile(rf"^\s*({_NUM_RE})\s*([a-z]+(?:\s+bolivian[oa]s?)?)")


def de_texto(texto: str | None) -> tuple[str | None, str | None]:
    """Denominación al principio de un texto: '8 SOLES 1827' → ('8', 'Sol')."""
    m = _FRASE.match(norm(texto))
    if not m:
        return None, None
    u = unidad(m.group(2))
    return (valor(m.group(1)), u) if u else (None, None)


def de_moneda(c) -> tuple[str | None, str | None]:
    """(valor, unidad) de una moneda; cualquiera puede faltar."""
    u = unidad(c.currency_unit) if c.currency_unit else None
    if c.currency_unit and not u:
        u = c.currency_unit.strip().capitalize()   # unidad personalizada
    v = valor(c.denomination)
    if v is None and c.denomination:
        v2, u2 = de_texto(c.denomination)          # "8 soles" escrito en la denominación
        if v2 and (not u or u2 == u):
            v, u = v2, u2
    if v is None or u is None:
        v2, u2 = de_texto(c.name)
        if u2 and (u is None or u2 == u):
            u = u or u2
            v = v or v2
    if u is None and c.name:
        u = unidad(c.name)                         # "Pesos colombianos", "Guaraníes"
    return v, u


def clave(v: str | None, u: str | None) -> str:
    return f"{slug(u)}:{v or ''}" if u else ""


def _num(v: str) -> Fraction:
    try:
        return Fraction(v)
    except (ValueError, ZeroDivisionError):
        return Fraction(10 ** 9)


def plural(u: str) -> str:
    n = u.lower()
    if n == "peso boliviano":
        return "pesos bolivianos"
    if n[-1] in "aeiouáéíóú":
        return n + "s"
    if n[-1] in "lrnd" and n not in ("pound", "rand"):
        return n + "es"
    return n + "s"


def etiqueta(v: str, u: str) -> str:
    """'8 soles', '1 sol', '1/2 sol'."""
    return f"{v} {u.lower() if _num(v) <= 1 else plural(u)}"


def opciones(pares) -> list[dict]:
    """Grupos para el select a partir de [(valor, unidad, peso)], peso = cuántas
    monedas o series cuentan. → [{clave, titulo, n, opciones: [{clave, texto, n}]}]."""
    grupos = {}
    for v, u, peso in pares:
        if not u:
            continue
        g = grupos.setdefault(u, {"clave": clave(None, u), "titulo": plural(u).capitalize(),
                                  "todos": ("Todas las " if u.lower().endswith("a") else "Todos los ") + plural(u),
                                  "n": 0, "opciones": {}})
        g["n"] += peso
        if v:
            it = g["opciones"].setdefault(v, {"clave": clave(v, u), "texto": etiqueta(v, u), "n": 0})
            it["n"] += peso

    def orden(u):
        return (0, ORDEN_BOLIVIA.index(u), "") if u in ORDEN_BOLIVIA else (1, 0, norm(u))

    out = []
    for u in sorted(grupos, key=orden):
        g = grupos[u]
        g["opciones"] = sorted(g["opciones"].values(), key=lambda it: _num(it["clave"].split(":", 1)[1]))
        out.append(g)
    return out


def coincide(k: str, filtro: str) -> bool:
    """¿La clave k pasa el filtro? 'sol:' deja pasar cualquier sol."""
    if not filtro:
        return True
    return k.startswith(filtro) if filtro.endswith(":") else k == filtro


def nombre_filtro(filtro: str, grupos: list[dict]) -> str:
    for g in grupos:
        if g["clave"] == filtro:
            return g["todos"]
        for it in g["opciones"]:
            if it["clave"] == filtro:
                return it["texto"]
    return ""


# ── Búsqueda por palabras ──────────────────────────────────────
SINONIMOS = {
    "ctvs": "centavo", "ctv": "centavo", "cvs": "centavo", "cts": "centavo", "cent": "centavo",
    "bs": "boliviano", "bob": "boliviano",
    "pts": "potosi", "ptsi": "potosi",
}


# Cada palabra se busca en todos los campos: sin tope, una búsqueda de miles de
# palabras dejaba la base trabajando sola.
MAX_BUSQUEDA = 120
MAX_PALABRAS = 10


def palabras(q: str) -> list[str]:
    """Palabras de una búsqueda: sin tildes, con '1/2' y '1.69g' enteras."""
    ws = [w.strip("/.") for w in re.split(r"[^a-z0-9/.]+", norm(q[:MAX_BUSQUEDA]))]
    return [w for w in ws if re.search(r"[a-z0-9]", w)][:MAX_PALABRAS]


def raiz(w: str) -> str:
    """Singular aproximado: 'soles' → 'sol', 'pesos' → 'peso', 'reales' → 'real'."""
    if re.fullmatch(r"[a-z]+", w):
        w = SINONIMOS.get(w, w)
        if len(w) >= 5 and w.endswith("es") and w[-3] in "lrnd":
            return w[:-2]
        if len(w) >= 4 and w.endswith("s"):
            return w[:-1]
    return w
