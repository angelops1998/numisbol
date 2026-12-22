from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, DeclarativeBase
from .config import get_settings

settings = get_settings()

# Ninguna consulta de la web tarda segundos: la que se pasa se corta sola, así
# una búsqueda armada a propósito no deja la base ocupada.
engine = create_engine(
    settings.database_url,
    pool_pre_ping=True, pool_size=5, max_overflow=15, pool_timeout=10,
    connect_args={"options": "-c statement_timeout=8000 -c idle_in_transaction_session_timeout=60000"},
)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


class Base(DeclarativeBase):
    pass


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
