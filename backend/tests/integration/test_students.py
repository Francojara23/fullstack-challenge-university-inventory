from collections.abc import Callable
from uuid import UUID

import pytest
from fastapi.testclient import TestClient
from pydantic import SecretStr
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.security import verify_password
from app.modules.students.model import Student
from tests.helpers import VALID_PASSWORD, student_payload, unique_email

INVALID_API_KEY = {"detail": "Missing or invalid API key"}
NOT_AUTHENTICATED = {"detail": "Could not validate authentication"}
NOT_OWN_STUDENT = {"detail": "You can only operate on your own user"}
DUPLICATED_EMAIL = {"detail": "Email is already registered"}

own_student_endpoints = pytest.mark.parametrize(
    ("method", "path", "body"),
    [
        pytest.param("GET", "/students/{id}", None, id="get"),
        pytest.param("PATCH", "/students/{id}", {"first_name": "Intruso"}, id="patch"),
        pytest.param("DELETE", "/students/{id}", None, id="delete"),
    ],
)


def stored_student(db_session: Session, student_id: UUID) -> dict[str, object]:
    """Full row read from the database, bypassing in-memory ORM objects."""
    table = Student.__table__
    row = db_session.execute(select(table).where(table.c.id == student_id)).one()
    return dict(row._mapping)


def count_by_email(db_session: Session, email: object) -> int | None:
    return db_session.scalar(select(func.count()).where(Student.email == email))


# --- POST /students/ ---


def test_create_with_api_key_stores_student(
    client: TestClient, db_session: Session, api_key_headers: dict[str, str]
) -> None:
    payload = student_payload()

    response = client.post("/students/", json=payload, headers=api_key_headers)

    assert response.status_code == 201
    body = response.json()
    stored = stored_student(db_session, UUID(body["id"]))
    password_hash = str(stored.pop("password_hash"))
    assert stored == {
        "id": UUID(body["id"]),
        "first_name": "Ana",
        "last_name": "Pérez",
        "email": payload["email"],
        "is_active": True,
        "role": "STUDENT",
    }
    assert verify_password(VALID_PASSWORD, password_hash)
    assert body == {**stored, "id": body["id"]}


@pytest.mark.parametrize(
    ("configured_key", "sent_key"),
    [
        pytest.param("key-configurada", "key-incorrecta", id="wrong_key"),
        pytest.param("", "", id="unset_key"),
    ],
)
def test_create_with_invalid_api_key_returns_401(
    client: TestClient,
    db_session: Session,
    monkeypatch: pytest.MonkeyPatch,
    configured_key: str,
    sent_key: str,
) -> None:
    monkeypatch.setattr(settings, "ADMIN_API_KEY", SecretStr(configured_key))
    payload = student_payload()

    response = client.post("/students/", json=payload, headers={"X-API-Key": sent_key})

    assert response.status_code == 401
    assert response.json() == INVALID_API_KEY
    assert count_by_email(db_session, payload["email"]) == 0


def test_create_with_duplicate_email_returns_409(
    client: TestClient, db_session: Session, student: Student, api_key_headers: dict[str, str]
) -> None:
    email = student.email

    response = client.post("/students/", json=student_payload(email=email), headers=api_key_headers)

    assert response.status_code == 409
    assert response.json() == DUPLICATED_EMAIL
    assert count_by_email(db_session, email) == 1


# --- Access to GET, PATCH and DELETE ---


@own_student_endpoints
def test_access_without_token_returns_401_and_changes_nothing(
    client: TestClient,
    db_session: Session,
    student: Student,
    method: str,
    path: str,
    body: dict[str, str] | None,
) -> None:
    student_id = student.id
    before = stored_student(db_session, student_id)

    response = client.request(method, path.format(id=student_id), json=body)

    assert response.status_code == 401
    assert response.json() == NOT_AUTHENTICATED
    assert stored_student(db_session, student_id) == before


@own_student_endpoints
def test_accessing_another_student_returns_403_and_changes_nothing(
    client: TestClient,
    db_session: Session,
    create_student: Callable[..., Student],
    auth_headers: dict[str, str],
    method: str,
    path: str,
    body: dict[str, str] | None,
) -> None:
    other_id = create_student().id
    before = stored_student(db_session, other_id)

    response = client.request(method, path.format(id=other_id), json=body, headers=auth_headers)

    assert response.status_code == 403
    assert response.json() == NOT_OWN_STUDENT
    assert stored_student(db_session, other_id) == before


# --- GET /students/{id} ---


def test_get_returns_own_student(
    client: TestClient, student: Student, auth_headers: dict[str, str]
) -> None:
    expected = {
        "id": str(student.id),
        "first_name": student.first_name,
        "last_name": student.last_name,
        "email": student.email,
        "is_active": True,
        "role": "STUDENT",
    }

    response = client.get(f"/students/{student.id}", headers=auth_headers)

    assert response.status_code == 200
    assert response.json() == expected


# --- PATCH /students/{id} ---


def test_patch_updates_only_sent_fields(
    client: TestClient,
    db_session: Session,
    student: Student,
    auth_headers: dict[str, str],
) -> None:
    student_id = student.id
    changes = {"last_name": "Gómez", "email": unique_email("nuevo")}
    before = stored_student(db_session, student_id)

    response = client.patch(f"/students/{student_id}", json=changes, headers=auth_headers)

    assert response.status_code == 200
    stored = stored_student(db_session, student_id)
    assert stored == {**before, **changes}
    del stored["password_hash"]
    assert response.json() == {**stored, "id": str(student_id)}


def test_patch_with_another_students_email_returns_409_and_changes_nothing(
    client: TestClient,
    db_session: Session,
    student: Student,
    create_student: Callable[..., Student],
    auth_headers: dict[str, str],
) -> None:
    student_id = student.id
    changes = {"first_name": "Eva", "email": create_student().email.upper()}
    before = stored_student(db_session, student_id)

    response = client.patch(f"/students/{student_id}", json=changes, headers=auth_headers)

    assert response.status_code == 409
    assert response.json() == DUPLICATED_EMAIL
    assert stored_student(db_session, student_id) == before


# --- DELETE /students/{id} ---


def test_delete_keeps_the_row_and_invalidates_token_and_login(
    client: TestClient, db_session: Session, student: Student, auth_headers: dict[str, str]
) -> None:
    student_id = student.id
    credentials = {"email": student.email, "password": VALID_PASSWORD}
    before = stored_student(db_session, student_id)

    response = client.delete(f"/students/{student_id}", headers=auth_headers)

    assert response.status_code == 200
    assert response.json()["is_active"] is False
    assert stored_student(db_session, student_id) == {**before, "is_active": False}
    assert client.get("/auth/me", headers=auth_headers).status_code == 401
    assert client.post("/auth/login", json=credentials).status_code == 401
