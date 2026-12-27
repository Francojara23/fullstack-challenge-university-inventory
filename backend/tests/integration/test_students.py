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

INVALID_API_KEY = {"detail": "API key ausente o inválida"}
NOT_AUTHENTICATED = {"detail": "No se pudo validar la autenticación"}
NOT_OWN_STUDENT = {"detail": "Solo podés operar sobre tu propio usuario"}
DUPLICATED_EMAIL = {"detail": "El email ya está registrado"}

own_student_endpoints = pytest.mark.parametrize(
    ("method", "path", "body"),
    [
        pytest.param("GET", "/students/{id}", None, id="get"),
        pytest.param("PATCH", "/students/{id}", {"first_name": "Intruso"}, id="patch"),
        pytest.param("PATCH", "/students/{id}/delete", None, id="delete"),
    ],
)


def stored_student(db_session: Session, student_id: UUID) -> dict[str, object]:
    """Fila completa leída de la BD, sin pasar por los objetos ORM en memoria."""
    table = Student.__table__
    row = db_session.execute(select(table).where(table.c.id == student_id)).one()
    return dict(row._mapping)


def count_by_email(db_session: Session, email: object) -> int | None:
    return db_session.scalar(select(func.count()).where(Student.email == email))


# --- POST /students/ ---


def test_alta_con_api_key_crea_estudiante(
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
        pytest.param("key-configurada", "key-incorrecta", id="key_incorrecta"),
        pytest.param("", "", id="key_sin_configurar"),
    ],
)
def test_alta_con_api_key_invalida_responde_401(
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


def test_alta_con_email_duplicado_responde_409(
    client: TestClient, db_session: Session, student: Student, api_key_headers: dict[str, str]
) -> None:
    email = student.email

    response = client.post("/students/", json=student_payload(email=email), headers=api_key_headers)

    assert response.status_code == 409
    assert response.json() == DUPLICATED_EMAIL
    assert count_by_email(db_session, email) == 1


# --- Acceso a GET, PATCH y PATCH /delete ---


@own_student_endpoints
def test_operar_sin_token_responde_401_y_no_modifica(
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
def test_operar_sobre_otro_estudiante_responde_403_y_no_modifica(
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


def test_get_devuelve_el_propio_estudiante(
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


def test_patch_modifica_solo_los_campos_enviados(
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


def test_patch_con_email_de_otro_estudiante_responde_409_y_no_modifica(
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


# --- PATCH /students/{id}/delete ---


def test_baja_conserva_la_fila_e_invalida_el_token_y_el_login(
    client: TestClient, db_session: Session, student: Student, auth_headers: dict[str, str]
) -> None:
    student_id = student.id
    credentials = {"email": student.email, "password": VALID_PASSWORD}
    before = stored_student(db_session, student_id)

    response = client.patch(f"/students/{student_id}/delete", headers=auth_headers)

    assert response.status_code == 200
    assert response.json()["is_active"] is False
    assert stored_student(db_session, student_id) == {**before, "is_active": False}
    assert client.get("/auth/me", headers=auth_headers).status_code == 401
    assert client.post("/auth/login", json=credentials).status_code == 401
