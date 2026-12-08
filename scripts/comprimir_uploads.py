"""Convierte a WebP las imágenes subidas que todavía son JPG/PNG y actualiza
todas las referencias en la base de datos. Hacer un respaldo antes.

    python -m scripts.comprimir_uploads            # simula, no cambia nada
    python -m scripts.comprimir_uploads --aplicar  # convierte, actualiza la BD y borra los originales
"""
import os
import sys

from sqlalchemy import text

from app.database import engine
from app.imagenes import UPLOAD_DIR, comprimir

PREFIJO = "/static/img/uploads/"


def columnas_con_uploads(conn):
    cols = conn.execute(text("""
        SELECT table_name, column_name FROM information_schema.columns
        WHERE table_schema = 'public' AND data_type IN ('text', 'character varying')
    """)).all()
    out = []
    for t, c in cols:
        n = conn.execute(text(f'SELECT count(*) FROM "{t}" WHERE "{c}" LIKE :p'),
                         {"p": f"%{PREFIJO}%"}).scalar()
        if n:
            out.append((t, c))
    return out


def main(aplicar: bool):
    archivos = sorted(f for f in os.listdir(UPLOAD_DIR)
                      if os.path.splitext(f)[1].lower() in (".jpg", ".jpeg", ".png"))
    antes = despues = 0
    convertidos = []   # (viejo, nuevo)
    for f in archivos:
        ruta = os.path.join(UPLOAD_DIR, f)
        nuevo = os.path.splitext(f)[0] + ".webp"
        if os.path.exists(os.path.join(UPLOAD_DIR, nuevo)):
            print("ya existe, salto:", nuevo)
            continue
        try:
            with open(ruta, "rb") as fh:
                webp = comprimir(fh.read(), max_side=1600)
        except Exception as e:  # imagen dañada: se deja como está
            print("no se pudo convertir:", f, e)
            continue
        antes += os.path.getsize(ruta)
        despues += len(webp)
        if aplicar:
            with open(os.path.join(UPLOAD_DIR, nuevo), "wb") as fh:
                fh.write(webp)
        convertidos.append((f, nuevo))

    print(f"{len(convertidos)} de {len(archivos)} imágenes: "
          f"{antes / 1e6:.1f} MB -> {despues / 1e6:.1f} MB")

    with engine.connect() as conn:
        cols = columnas_con_uploads(conn)
        print("columnas con imágenes:", ", ".join(f"{t}.{c}" for t, c in cols))
        filas = 0
        for viejo, nuevo in convertidos:
            for t, c in cols:
                r = conn.execute(
                    text(f'UPDATE "{t}" SET "{c}" = replace("{c}", :v, :n) WHERE "{c}" LIKE :p'),
                    {"v": PREFIJO + viejo, "n": PREFIJO + nuevo, "p": f"%{PREFIJO}{viejo}%"})
                filas += r.rowcount
        print("referencias actualizadas:", filas)
        if not aplicar:
            conn.rollback()
            print("simulación: no se cambió nada (usar --aplicar)")
            return
        conn.commit()

    for viejo, _ in convertidos:
        os.remove(os.path.join(UPLOAD_DIR, viejo))
    print("originales borrados")


if __name__ == "__main__":
    main("--aplicar" in sys.argv)
