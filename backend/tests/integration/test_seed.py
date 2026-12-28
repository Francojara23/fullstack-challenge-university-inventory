import json
from pathlib import Path

from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.modules.sessions.model import ClassSession
from scripts.seed import SESSIONS_FILE, read_sessions, seed_sessions

# Own data: the sessions in ``sesiones.json`` change and expire.
CONTENT = {
    "sesiones": {
        name: [{"fecha_inicio": "16/04/2099 8:00", "fecha_fin": "16/04/2099 10:00", "cupo": 10}]
        for name in ("Fisica I", "Electronica IV", "Matematica III")
    }
}


def stored_names(db_session: Session) -> dict[str, bool]:
    rows = db_session.execute(select(ClassSession.name, ClassSession.is_active)).all()
    assert len({name for name, _ in rows}) == len(rows), "there are duplicate sessions"
    return {name: is_active for name, is_active in rows}


def test_project_file_complies_with_session_rules() -> None:
    assert read_sessions(SESSIONS_FILE)


def test_repeated_seed_does_not_duplicate_or_recreate_edited_or_deactivated_sessions(
    client: TestClient, db_session: Session, api_key_headers: dict[str, str], tmp_path: Path
) -> None:
    file = tmp_path / "sesiones.json"
    file.write_text(json.dumps(CONTENT), encoding="utf-8")
    sessions = read_sessions(file)

    assert seed_sessions(sessions, db_session) == 3
    assert stored_names(db_session) == {
        "Fisica I": True,
        "Electronica IV": True,
        "Matematica III": True,
    }

    ids = {row.name: row.id for row in db_session.scalars(select(ClassSession))}
    renamed = client.patch(
        f"/sessions/{ids['Fisica I']}", json={"name": "Fisica 1"}, headers=api_key_headers
    )
    deleted = client.delete(f"/sessions/{ids['Matematica III']}", headers=api_key_headers)
    assert (renamed.status_code, deleted.status_code) == (200, 200)

    assert seed_sessions(sessions, db_session) == 0
    assert stored_names(db_session) == {
        "Fisica 1": True,
        "Electronica IV": True,
        "Matematica III": False,
    }
