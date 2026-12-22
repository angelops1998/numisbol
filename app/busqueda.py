"""Búsqueda por palabras para todos los buscadores del sitio.

Cada palabra tiene que aparecer en algún campo, sin importar tildes, mayúsculas
ni singular/plural ("soles" encuentra "2 SOL"). Los números van enteros: "8" no
encuentra "1834". "8 soles" o "medio sol" se toman como denominación exacta,
así "2 soles" no encuentra "1/2 sol".
"""
import re
from sqlalchemy import or_, func
from . import denominaciones as D

_SIN_TILDE = ("áéíóúüàèìòùâêîôûÁÉÍÓÚÜ", "aeiouuaeiouaeiouaeiouu")


def _num(n: str) -> str:
    return r"(^|[^0-9/])" + re.escape(n) + r"($|[^0-9/])"


def patron(w: str, prefijo: bool = True) -> str:
    """Expresión regular de Postgres para una palabra ya normalizada."""
    if re.fullmatch(r"[0-9][0-9/.]*", w):
        return _num(w)
    ini = r"\m" if prefijo else ""
    alts = [ini + re.escape(D.raiz(w)), ini + re.escape(w)]
    if w in D.NUMEROS:
        alts.append(_num(D.NUMEROS[w]))
    return "(" + "|".join(dict.fromkeys(alts)) + ")"


def palabra(w: str, campos, anios=(), prefijo: bool = True):
    """Condición: la palabra w está en alguno de los campos (o es el año)."""
    p = patron(w, prefijo)
    conds = [func.translate(func.lower(c), *_SIN_TILDE).op("~")(p) for c in campos]
    if w.isdecimal() and len(w) <= 4:
        conds += [a == int(w) for a in anios]
    return or_(*conds)


def palabras(q: str, campos, anios=(), prefijo: bool = True) -> list:
    """Una condición por palabra de la búsqueda (todas tienen que cumplirse)."""
    return [palabra(w, campos, anios, prefijo) for w in D.palabras(q)]


def frase_denominacion(ws: list[str]) -> tuple[str, list[str]]:
    """Si la búsqueda trae "8 soles" o "medio sol", devuelve su clave y el resto
    de las palabras."""
    for i in range(len(ws) - 1):
        v = D.valor(ws[i])
        if not v or (v.isdecimal() and 1500 <= int(v) <= 2100):   # "1830 sol" es un año
            continue
        for n in (2, 1):   # "1 peso boliviano" antes que "1 peso"
            if i + n < len(ws):
                texto = " ".join(ws[i + 1:i + 1 + n])
                u = D.unidad(texto) if n == 2 else D.unidad(D.raiz(texto))
                if u and (n == 1 or u == "Peso boliviano"):
                    return D.clave(v, u), ws[:i] + ws[i + 1 + n:]
    return "", ws


def filtrar(query, q: str, campos, anios=(), id_col=None, claves: dict | None = None,
            denominacion: str = "", prefijo: bool = True):
    """Aplica la búsqueda q (y el select de denominación) a la query.
    claves = {id: clave de denominación} para resolver "8 soles" y el select."""
    ws = D.palabras(q)
    frase = ""
    if claves is not None:
        frase, ws = frase_denominacion(ws)
    for w in ws:
        query = query.filter(palabra(w, campos, anios, prefijo))
    if claves is not None:
        for f in (frase, denominacion.strip()):
            if f:
                ids = [i for i, k in claves.items() if k and D.coincide(k, f)]
                query = query.filter(id_col.in_(ids or [0]))
    return query


def claves_y_opciones(filas, de, incluir=lambda f: True):
    """filas: objetos con .id; de(f) → (valor, unidad). Devuelve
    ({id: clave}, grupos para el select con las que pasan incluir)."""
    claves, pares = {}, []
    for f in filas:
        v, u = de(f)
        claves[f.id] = D.clave(v, u)
        if u and incluir(f):
            pares.append((v, u, 1))
    return claves, D.opciones(pares)
