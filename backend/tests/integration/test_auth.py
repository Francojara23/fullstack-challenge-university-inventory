from collections.abc import Callable

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.security import create_access_token, verify_password
from app.modules.students.model import Student
from tests.helpers import VALID_PASSWORD, student_payload, unique_email

INVALID_CREDENTIALS = {"detail": "Incorrect credentials"}
NOT_AUTHENTICATED = {"detail": "Could not validate authentication"}


def count_by_email(db_session: Session, email: object) -> int | None:
    """Case-insensitive count, to also detect emails that were not normalized."""
    statement = select(func.count()).where(func.lower(Student.email) == str(email).lower())
    return db_session.scalar(statement)


# --- POST /auth/register ---


def test_register_creates_active_student_with_hashed_password(
    client: TestClient, db_session: Session
) -> None:
    payload = student_payload()

    response = client.post("/auth/register", json=payload)

    assert response.status_code == 201
    body = response.json()
    saved = db_session.scalars(select(Student).where(Student.email == payload["email"])).one()
    # Exact equality guarantees that neither the password nor its hash is exposed.
    assert body == {
        "id": str(saved.id),
        "first_name": "Ana",
        "last_name": "Pérez",
        "email": payload["email"],
        "is_active": True,
        "role": "STUDENT",
    }
    assert (saved.first_name, saved.last_name) == ("Ana", "Pérez")
    assert (saved.is_active, saved.role) == (True, "STUDENT")
    assert saved.password_hash != VALID_PASSWORD
    assert verify_password(VALID_PASSWORD, saved.password_hash)


@pytest.mark.parametrize(
    "is_active",
    [pytest.param(True, id="active_student"), pytest.param(False, id="inactive_student")],
)
def test_register_with_duplicate_email_returns_409(
    client: TestClient,
    db_session: Session,
    create_student: Callable[..., Student],
    is_active: bool,
) -> None:
    email = create_student(is_active=is_active).email

    response = client.post("/auth/register", json=student_payload(email=email.upper()))

    assert response.status_code == 409
    assert response.json() == {"detail": "Email is already registered"}
    assert count_by_email(db_session, email) == 1


@pytest.mark.parametrize(
    ("field", "value"),
    [
        pytest.param("password", "sinnumeros", id="password_without_numbers"),
        pytest.param("first_name", "An\x00a", id="name_with_null_character"),
        pytest.param("role", "OTHER", id="role_other_than_student"),
    ],
)
def test_register_with_invalid_data_returns_422_and_stores_nothing(
    client: TestClient, db_session: Session, field: str, value: str
) -> None:
    payload = student_payload(**{field: value})

    response = client.post("/auth/register", json=payload)

    assert response.status_code == 422
    assert [error["loc"] for error in response.json()["detail"]] == [["body", field]]
    assert count_by_email(db_session, payload["email"]) == 0


def test_rejected_register_does_not_expose_password(client: TestClient) -> None:
    payload = student_payload()
    del payload["email"]

    response = client.post("/auth/register", json=payload)

    assert response.status_code == 422
    assert VALID_PASSWORD not in response.text


# --- POST /auth/login ---


def test_login_returns_token_that_identifies_student(client: TestClient, student: Student) -> None:
    expected = {
        "id": str(student.id),
        "first_name": student.first_name,
        "last_name": student.last_name,
        "email": student.email,
        "is_active": True,
        "role": "STUDENT",
    }
    credentials = {"email": student.email.upper(), "password": VALID_PASSWORD}

    response = client.post("/auth/login", json=credentials)

    assert response.status_code == 200
    body = response.json()
    assert body["token_type"] == "bearer"
    me = client.get("/auth/me", headers={"Authorization": f"Bearer {body['access_token']}"})
    assert me.status_code == 200
    assert me.json() == expected


@pytest.mark.parametrize(
    ("is_active", "wrong_credentials"),
    [
        pytest.param(True, {"email": unique_email("inexistente")}, id="unknown_email"),
        pytest.param(True, {"password": "otraclave1234"}, id="wrong_password"),
        pytest.param(False, {}, id="inactive_account"),
    ],
)
def test_failed_login_always_returns_the_same_401(
    client: TestClient,
    create_student: Callable[..., Student],
    is_active: bool,
    wrong_credentials: dict[str, str],
) -> None:
    email = create_student(is_active=is_active).email
    credentials = {"email": email, "password": VALID_PASSWORD, **wrong_credentials}

    response = client.post("/auth/login", json=credentials)

    assert response.status_code == 401
    assert response.json() == INVALID_CREDENTIALS


def test_login_with_invalid_data_returns_422(client: TestClient) -> None:
    response = client.post("/auth/login", json={"email": "sin-arroba", "password": VALID_PASSWORD})

    assert response.status_code == 422
    assert [error["loc"] for error in response.json()["detail"]] == [["body", "email"]]


# --- GET /auth/me ---


def test_me_without_token_returns_401(client: TestClient) -> None:
    response = client.get("/auth/me")

    assert response.status_code == 401
    assert response.json() == NOT_AUTHENTICATED


@pytest.mark.parametrize(
    ("variable", "value"),
    [
        pytest.param("JWT_ACCESS_TOKEN_EXPIRE_MINUTES", "-1", id="expired"),
        pytest.param("JWT_SECRET_KEY", "otra-clave-ficticia-" * 4, id="foreign_signature"),
    ],
)
def test_me_with_expired_or_foreign_token_returns_401(
    client: TestClient,
    student: Student,
    monkeypatch: pytest.MonkeyPatch,
    variable: str,
    value: str,
) -> None:
    # Only the token is issued with other settings; the app validates it with the usual ones.
    with monkeypatch.context() as other_config:
        other_config.setenv(variable, value)
        token = create_access_token(student.id)

    response = client.get("/auth/me", headers={"Authorization": f"Bearer {token}"})

    assert response.status_code == 401
    assert response.json() == NOT_AUTHENTICATED
