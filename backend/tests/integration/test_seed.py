from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.modules.sessions.model import ClassSession
from scripts.seed import SESSIONS_FILE, read_sessions, seed_sessions


def stored_names(db_session: Session) -> dict[str, bool]:
    rows = db_session.execute(select(ClassSession.name, ClassSession.is_active)).all()
    assert len({name for name, _ in rows}) == len(rows), "hay sesiones duplicadas"
    return {name: is_active for name, is_active in rows}


def test_seed_repetido_no_duplica_ni_recrea_sesiones_editadas_o_dadas_de_baja(
    client: TestClient, db_session: Session, api_key_headers: dict[str, str]
) -> None:
    sessions = read_sessions(SESSIONS_FILE)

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
