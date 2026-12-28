"""Load ``sesiones.json`` into the ``sessions`` table. Safe to run repeatedly without duplicates.

Usage: ``python -m scripts.seed``
"""

import json
from datetime import datetime
from pathlib import Path
from uuid import NAMESPACE_URL, UUID, uuid5
from zoneinfo import ZoneInfo

from sqlalchemy.orm import Session

from app.db.database import SessionLocal
from app.modules.sessions.model import ClassSession
from app.modules.sessions.repository import SessionRepository
from app.modules.sessions.schema import SessionCreate

SESSIONS_FILE = Path(__file__).resolve().parent / "sesiones.json"
DATE_FORMAT = "%d/%m/%Y %H:%M"
# Dates in the file have no time zone: they are interpreted in this one.
FILE_TIMEZONE = ZoneInfo("America/Argentina/Buenos_Aires")


def parse_datetime(value: str) -> datetime:
    return datetime.strptime(value, DATE_FORMAT).replace(tzinfo=FILE_TIMEZONE)


def read_sessions(path: Path) -> list[SessionCreate]:
    content = json.loads(path.read_text(encoding="utf-8"))
    return [
        SessionCreate(
            name=name,
            start_datetime=parse_datetime(item["fecha_inicio"]),
            end_datetime=parse_datetime(item["fecha_fin"]),
            capacity=item["cupo"],
        )
        for name, items in content["sesiones"].items()
        for item in items
    ]


def seed_id(session: SessionCreate) -> UUID:
    return uuid5(
        NAMESPACE_URL, f"sesiones.json/{session.name}/{session.start_datetime.isoformat()}"
    )


def seed_sessions(sessions: list[SessionCreate], db: Session) -> int:
    repository = SessionRepository()
    created = 0
    try:
        for session in sessions:
            session_id = seed_id(session)
            if repository.is_loaded(session_id, session.name, session.start_datetime, db):
                continue
            new_session = ClassSession(
                id=session_id,
                name=session.name,
                start_datetime=session.start_datetime,
                end_datetime=session.end_datetime,
                capacity=session.capacity,
                available_capacity=session.capacity,
            )
            repository.create(new_session, db)
            created += 1
        db.commit()
    except Exception:
        db.rollback()
        raise
    return created


def main() -> None:
    sessions = read_sessions(SESSIONS_FILE)
    with SessionLocal() as db:
        created = seed_sessions(sessions, db)
    print(f"Sessions seed: {created} created, {len(sessions) - created} already existing")


if __name__ == "__main__":
    main()
