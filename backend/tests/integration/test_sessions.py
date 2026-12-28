from collections.abc import Callable
from datetime import UTC, datetime
from uuid import UUID

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.modules.sessions.model import ClassSession
from app.modules.sessions.service import SessionService
from tests.helpers import session_payload

INVALID_API_KEY = {"detail": "Missing or invalid API key"}
NOT_AUTHENTICATED = {"detail": "Could not validate authentication"}
INVALID_DATES = {"detail": "End date must be after start date"}


@pytest.fixture
def session_id(create_session: Callable[..., UUID]) -> UUID:
    return create_session()


def stored_session(db_session: Session, session_id: UUID) -> dict[str, object]:
    table = ClassSession.__table__
    row = db_session.execute(select(table).where(table.c.id == session_id)).one()
    return dict(row._mapping)


def count_sessions(db_session: Session) -> int | None:
    return db_session.scalar(select(func.count()).select_from(ClassSession))


# --- Access ---


@pytest.mark.parametrize(
    ("method", "path", "body"),
    [
        pytest.param("POST", "/sessions/", session_payload(name="Intrusa"), id="post"),
        pytest.param("PATCH", "/sessions/{id}", {"name": "Intrusa"}, id="patch"),
        pytest.param("DELETE", "/sessions/{id}", None, id="delete"),
    ],
)
def test_writing_without_api_key_returns_401_and_changes_nothing(
    client: TestClient,
    db_session: Session,
    session_id: UUID,
    auth_headers: dict[str, str],
    method: str,
    path: str,
    body: dict[str, object] | None,
) -> None:
    before = stored_session(db_session, session_id)

    # An authenticated student cannot do it either: writing is administrative.
    response = client.request(method, path.format(id=session_id), json=body, headers=auth_headers)

    assert response.status_code == 401
    assert response.json() == INVALID_API_KEY
    assert stored_session(db_session, session_id) == before
    assert count_sessions(db_session) == 1


@pytest.mark.parametrize("path", ["/sessions/", "/sessions/{id}"])
def test_reading_without_token_returns_401(client: TestClient, session_id: UUID, path: str) -> None:
    response = client.get(path.format(id=session_id))

    assert response.status_code == 401
    assert response.json() == NOT_AUTHENTICATED


# --- POST /sessions/ ---


def test_create_with_api_key_stores_session_and_makes_it_available(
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
        "start_datetime": datetime(2099, 4, 16, 8, tzinfo=UTC),
        "end_datetime": datetime(2099, 4, 16, 10, tzinfo=UTC),
        "capacity": 10,
        "available_capacity": 10,
        "is_active": True,
    }
    assert client.get(f"/sessions/{body['id']}", headers=auth_headers).json() == body
    assert client.get("/sessions/", headers=auth_headers).json() == [body]


def test_create_with_invalid_data_returns_422_and_stores_nothing(
    client: TestClient, db_session: Session, api_key_headers: dict[str, str]
) -> None:
    payload = session_payload(end_datetime="2099-04-16T07:00:00Z")

    response = client.post("/sessions/", json=payload, headers=api_key_headers)

    assert response.status_code == 422
    assert count_sessions(db_session) == 0


# --- PATCH /sessions/{id} ---


def test_patch_updates_only_sent_fields(
    client: TestClient, db_session: Session, session_id: UUID, api_key_headers: dict[str, str]
) -> None:
    before = stored_session(db_session, session_id)
    changes = {"capacity": 20, "end_datetime": "2099-04-16T11:00:00Z"}

    response = client.patch(f"/sessions/{session_id}", json=changes, headers=api_key_headers)

    assert response.status_code == 200
    stored = stored_session(db_session, session_id)
    assert {**stored, "updated_at": None} == {
        **before,
        "capacity": 20,
        "available_capacity": 20,
        "end_datetime": datetime(2099, 4, 16, 11, tzinfo=UTC),
        "updated_at": None,
    }


@pytest.mark.parametrize(
    "changes",
    [
        pytest.param({"end_datetime": "2099-04-16T08:00:00Z"}, id="end_only"),
        pytest.param({"start_datetime": "2099-04-16T10:00:00Z"}, id="start_only"),
    ],
)
def test_patch_with_date_inconsistent_with_stored_one_returns_422_and_changes_nothing(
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


@pytest.mark.parametrize(
    ("capacity", "expected_status", "expected_stored"),
    [
        pytest.param(6, 200, (6, 0), id="equal_to_enrolled"),
        pytest.param(5, 409, (10, 4), id="below_enrolled"),
    ],
)
def test_patch_capacity_respects_enrolled_students(
    client: TestClient,
    db_session: Session,
    create_session: Callable[..., UUID],
    api_key_headers: dict[str, str],
    capacity: int,
    expected_status: int,
    expected_stored: tuple[int, int],
) -> None:
    session_id = create_session(capacity=10, available_capacity=4)

    response = client.patch(
        f"/sessions/{session_id}", json={"capacity": capacity}, headers=api_key_headers
    )

    assert response.status_code == expected_status
    stored = stored_session(db_session, session_id)
    assert (stored["capacity"], stored["available_capacity"]) == expected_stored


# --- DELETE /sessions/{id} ---


def test_delete_keeps_the_row_and_hides_it(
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


# --- Expiration ---


def test_expired_session_is_not_listed_and_is_deactivated(
    client: TestClient,
    db_session: Session,
    create_session: Callable[..., UUID],
    auth_headers: dict[str, str],
) -> None:
    expired_id = create_session(year=2020)
    current_id = create_session()

    # Hidden as soon as it ends, even if the periodic task has not deactivated it yet.
    listed = client.get("/sessions/", headers=auth_headers).json()
    assert [session["id"] for session in listed] == [str(current_id)]

    SessionService().deactivate_expired_sessions(db_session)

    assert stored_session(db_session, expired_id)["is_active"] is False
    assert stored_session(db_session, current_id)["is_active"] is True
