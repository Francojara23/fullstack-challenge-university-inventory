from collections.abc import Generator

from sqlalchemy.orm import Session

from app.db.database import SessionLocal


def get_db() -> Generator[Session]:
    """Dependencia FastAPI: una sesión por request, cerrada al terminar.

    No hace commit ni rollback: eso lo hacen los services.
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
