import json
import unicodedata

from sqlalchemy import event
from sqlmodel import Session, SQLModel, create_engine

from .config import settings
from .models import AuditLog

es_sqlite = settings.database_url.startswith("sqlite")
engine = create_engine(settings.database_url, connect_args={"check_same_thread": False} if es_sqlite else {},
                       json_serializer=lambda obj: json.dumps(obj, ensure_ascii=False))


def sin_tildes(texto: str | None) -> str | None:
    """«García» → «garcia», para buscar sin importar tildes ni mayúsculas."""
    if texto is None:
        return None
    return "".join(c for c in unicodedata.normalize("NFD", texto) if not unicodedata.combining(c)).casefold()


if es_sqlite:
    @event.listens_for(engine, "connect")
    def preparar_conexion(conexion, _):
        conexion.execute("PRAGMA foreign_keys=ON")  # SQLite no valida las relaciones si no se le pide
        # El LIKE de SQLite solo ignora mayúsculas en letras sin tilde.
        # shortcut: función propia de SQLite; con PostgreSQL usar la extensión unaccent
        conexion.create_function("sin_tildes", 1, sin_tildes, deterministic=True)


def init_db() -> None:
    SQLModel.metadata.create_all(engine)


def get_session():
    with Session(engine) as session:
        yield session


def audit(session: Session, user_id: int | None, action: str, entity: str,
          entity_id: int | None = None, detail: str | None = None) -> None:
    session.add(AuditLog(user_id=user_id, action=action, entity=entity, entity_id=entity_id, detail=detail))
