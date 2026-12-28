from collections.abc import Generator

from sqlalchemy.orm import Session

from app.db.database import SessionLocal


def get_db() -> Generator[Session]:
    """FastAPI dependency: one session per request, closed when it finishes.

    It does not commit or roll back: services are responsible for that.
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
