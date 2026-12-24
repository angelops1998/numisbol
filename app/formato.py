"""Fechas, teléfonos y montos tal como los escribe y los lee la gente en Bolivia."""
import re
from datetime import datetime, timedelta, timezone
from decimal import Decimal, InvalidOperation

# Bolivia no cambia la hora en el año: siempre UTC−4.
ZONA = "America/La_Paz"
_BOLIVIA = timezone(timedelta(hours=-4), ZONA)

MESES = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio",
         "agosto", "septiembre", "octubre", "noviembre", "diciembre"]


def ahora() -> datetime:
    return datetime.now(_BOLIVIA)


def hoy():
    return ahora().date()


def _local(f: datetime) -> datetime:
    return f.astimezone(_BOLIVIA) if getattr(f, "tzinfo", None) else f


def mes_anio(f) -> str:
    """marzo de 2026"""
    f = _local(f)
    return f"{MESES[f.month - 1]} de {f.year}"


def fecha_larga(f) -> str:
    """9 de julio de 2026"""
    f = _local(f)
    return f"{f.day} de {MESES[f.month - 1]} de {f.year}"


def telefono(numero: str | None) -> str | None:
    """Solo dígitos y con código de país, como lo pide wa.me. Ocho dígitos es un
    número boliviano escrito sin el 591."""
    n = re.sub(r"[^0-9]", "", numero or "")
    if n.startswith("00"):
        n = n[2:]
    if len(n) == 8:
        n = "591" + n
    return n[:15] or None


def monto(texto: str | None) -> Decimal | None:
    """Acepta "1.250,50", "1250.50" y "1,250.50"."""
    m = str(texto or "").strip().replace(" ", "")
    if "," in m and "." in m:
        m = m.replace(".", "").replace(",", ".") if m.rfind(",") > m.rfind(".") else m.replace(",", "")
    else:
        m = m.replace(",", ".")
    try:
        d = Decimal(m)
    except (InvalidOperation, ValueError):
        return None
    return d if d.is_finite() else None


def importe(texto: str | None) -> float | None:
    """monto() para las columnas que se cargan como float; un precio nunca es negativo."""
    d = monto(texto)
    return float(d) if d is not None and d >= 0 else None
