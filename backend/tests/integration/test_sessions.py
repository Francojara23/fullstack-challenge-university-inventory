from datetime import UTC, datetime
from uuid import UUID

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.modules.sessions.model import ClassSession
from tests.helpers import session_payload

INVALID_API_KEY = {"detail": "API key ausente o inválida"}
NOT_AUTHENTICATED = {"detail": "No se pudo validar la autenticación"}
INVALID_DATES = {"detail": "La fecha de fin debe ser posterior a la fecha de inicio"}


@pytest.fixture
def session_id(db_session: Session) -> UUID:
    class_session = ClassSession(
        name="Fisica I",
        start_datetime=datetime(2024, 4, 16, 8, tzinfo=UTC),
        end_datetime=datetime(2024, 4, 16, 10, tzinfo=UTC),
        capacity=10,
    )
    db_session.add(class_session)
    db_session.commit()
    return class_session.id


def stored_session(db_session: Session, session_id: UUID) -> dict[str, object]:
    table = ClassSession.__table__
    row = db_session.execute(select(table).where(table.c.id == session_id)).one()
    return dict(row._mapping)


def count_sessions(db_session: Session) -> int | None:
    return db_session.scalar(select(func.count()).select_from(ClassSession))


# --- Acceso ---


@pytest.mark.parametrize(
    ("method", "path", "body"),
    [
        pytest.param("POST", "/sessions/", session_payload(name="Intrusa"), id="post"),
        pytest.param("PATCH", "/sessions/{id}", {"name": "Intrusa"}, id="patch"),
        pytest.param("DELETE", "/sessions/{id}", None, id="delete"),
    ],
)
def test_escribir_sin_api_key_responde_401_y_no_modifica(
    client: TestClient,
    db_session: Session,
    session_id: UUID,
    auth_headers: dict[str, str],
    method: str,
    path: str,
    body: dict[str, object] | None,
) -> None:
    before = stored_session(db_session, session_id)

    # Un estudiante autenticado tampoco puede: la escritura es administrativa.
    response = client.request(method, path.format(id=session_id), json=body, headers=auth_headers)

    assert response.status_code == 401
    assert response.json() == INVALID_API_KEY
    assert stored_session(db_session, session_id) == before
    assert count_sessions(db_session) == 1


@pytest.mark.parametrize("path", ["/sessions/", "/sessions/{id}"])
def test_leer_sin_token_responde_401(client: TestClient, session_id: UUID, path: str) -> None:
    response = client.get(path.format(id=session_id))

    assert response.status_code == 401
    assert response.json() == NOT_AUTHENTICATED


# --- POST /sessions/ ---


def test_alta_con_api_key_crea_sesion_y_queda_disponible(
    client: TestClient,
    db_session: Session,
    api_key_headers: dict[str, str],
    auth_headers: dict[str, str],
) -> None:
    response = client.post("/sessions/", json=session_payload(), headers=api_key_headers)

    assert response.status_code == 201
    body = response.json()
    stored = stored_session(db_session, UUID(body["id"]))
    assert isinstance(stored.pop("created_at"), datetime)
    assert isinstance(stored.pop("updated_at"), datetime)
    assert stored == {
        "id": UUID(body["id"]),
        "name": "Fisica I",
        "start_datetime": datetime(2024, 4, 16, 8, tzinfo=UTC),
        "end_datetime": datetime(2024, 4, 16, 10, tzinfo=UTC),
        "capacity": 10,
        "is_active": True,
    }
    assert client.get(f"/sessions/{body['id']}", headers=auth_headers).json() == body
    assert client.get("/sessions/", headers=auth_headers).json() == [body]


def test_alta_con_datos_invalidos_responde_422_y_no_guarda(
    client: TestClient, db_session: Session, api_key_headers: dict[str, str]
) -> None:
    payload = session_payload(end_datetime="2024-04-16T07:00:00Z")

    response = client.post("/sessions/", json=payload, headers=api_key_headers)

    assert response.status_code == 422
    assert count_sessions(db_session) == 0


# --- PATCH /sessions/{id} ---


def test_patch_modifica_solo_los_campos_enviados(
    client: TestClient, db_session: Session, session_id: UUID, api_key_headers: dict[str, str]
) -> None:
    before = stored_session(db_session, session_id)
    changes = {"capacity": 20, "end_datetime": "2024-04-16T11:00:00Z"}

    response = client.patch(f"/sessions/{session_id}", json=changes, headers=api_key_headers)

    assert response.status_code == 200
    stored = stored_session(db_session, session_id)
    assert {**stored, "updated_at": None} == {
        **before,
        "capacity": 20,
        "end_datetime": datetime(2024, 4, 16, 11, tzinfo=UTC),
        "updated_at": None,
    }


@pytest.mark.parametrize(
    "changes",
    [
        pytest.param({"end_datetime": "2024-04-16T08:00:00Z"}, id="solo_fin"),
        pytest.param({"start_datetime": "2024-04-16T10:00:00Z"}, id="solo_inicio"),
    ],
)
def test_patch_con_fecha_incompatible_con_la_guardada_responde_422_y_no_modifica(
    client: TestClient,
    db_session: Session,
    session_id: UUID,
    api_key_headers: dict[str, str],
    changes: dict[str, str],
) -> None:
    before = stored_session(db_session, session_id)

    response = client.patch(f"/sessions/{session_id}", json=changes, headers=api_key_headers)

    assert response.status_code == 422
    assert response.json() == INVALID_DATES
    assert stored_session(db_session, session_id) == before


# --- DELETE /sessions/{id} ---


def test_baja_conserva_la_fila_y_la_oculta(
    client: TestClient,
    db_session: Session,
    session_id: UUID,
    api_key_headers: dict[str, str],
    auth_headers: dict[str, str],
) -> None:
    before = stored_session(db_session, session_id)

    response = client.delete(f"/sessions/{session_id}", headers=api_key_headers)

    assert response.status_code == 200
    assert response.json()["is_active"] is False
    stored = stored_session(db_session, session_id)
    assert {**stored, "updated_at": None} == {**before, "is_active": False, "updated_at": None}
    assert client.get("/sessions/", headers=auth_headers).json() == []
    assert client.get(f"/sessions/{session_id}", headers=auth_headers).status_code == 404
