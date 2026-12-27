from collections.abc import Callable

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.security import create_access_token, verify_password
from app.modules.students.model import Student
from tests.helpers import VALID_PASSWORD, student_payload, unique_email

INVALID_CREDENTIALS = {"detail": "Credenciales incorrectas"}
NOT_AUTHENTICATED = {"detail": "No se pudo validar la autenticación"}


def count_by_email(db_session: Session, email: object) -> int | None:
    """Cuenta sin distinguir mayúsculas, para detectar también emails sin normalizar."""
    statement = select(func.count()).where(func.lower(Student.email) == str(email).lower())
    return db_session.scalar(statement)


# --- POST /auth/register ---


def test_registro_crea_estudiante_activo_con_password_hasheada(
    client: TestClient, db_session: Session
) -> None:
    payload = student_payload()

    response = client.post("/auth/register", json=payload)

    assert response.status_code == 201
    body = response.json()
    saved = db_session.scalars(select(Student).where(Student.email == payload["email"])).one()
    # La igualdad exacta garantiza que no se exponga ni la password ni su hash.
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
    [pytest.param(True, id="estudiante_activo"), pytest.param(False, id="estudiante_inactivo")],
)
def test_registro_con_email_duplicado_responde_409(
    client: TestClient,
    db_session: Session,
    create_student: Callable[..., Student],
    is_active: bool,
) -> None:
    email = create_student(is_active=is_active).email

    response = client.post("/auth/register", json=student_payload(email=email.upper()))

    assert response.status_code == 409
    assert response.json() == {"detail": "El email ya está registrado"}
    assert count_by_email(db_session, email) == 1


@pytest.mark.parametrize(
    ("field", "value"),
    [
        pytest.param("password", "sinnumeros", id="password_sin_numeros"),
        pytest.param("first_name", "An\x00a", id="nombre_con_caracter_nulo"),
        pytest.param("role", "OTHER", id="rol_distinto_de_student"),
    ],
)
def test_registro_con_datos_invalidos_responde_422_y_no_guarda(
    client: TestClient, db_session: Session, field: str, value: str
) -> None:
    payload = student_payload(**{field: value})

    response = client.post("/auth/register", json=payload)

    assert response.status_code == 422
    assert [error["loc"] for error in response.json()["detail"]] == [["body", field]]
    assert count_by_email(db_session, payload["email"]) == 0


def test_registro_rechazado_no_expone_la_password(client: TestClient) -> None:
    payload = student_payload()
    del payload["email"]

    response = client.post("/auth/register", json=payload)

    assert response.status_code == 422
    assert VALID_PASSWORD not in response.text


# --- POST /auth/login ---


def test_login_devuelve_un_token_que_identifica_al_estudiante(
    client: TestClient, student: Student
) -> None:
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
        pytest.param(True, {"email": unique_email("inexistente")}, id="email_inexistente"),
        pytest.param(True, {"password": "otraclave1234"}, id="password_incorrecta"),
        pytest.param(False, {}, id="cuenta_inactiva"),
    ],
)
def test_login_fallido_responde_el_mismo_401(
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


def test_login_con_datos_invalidos_responde_422(client: TestClient) -> None:
    response = client.post("/auth/login", json={"email": "sin-arroba", "password": VALID_PASSWORD})

    assert response.status_code == 422
    assert [error["loc"] for error in response.json()["detail"]] == [["body", "email"]]


# --- GET /auth/me ---


def test_me_sin_token_responde_401(client: TestClient) -> None:
    response = client.get("/auth/me")

    assert response.status_code == 401
    assert response.json() == NOT_AUTHENTICATED


@pytest.mark.parametrize(
    ("variable", "value"),
    [
        pytest.param("JWT_ACCESS_TOKEN_EXPIRE_MINUTES", "-1", id="expirado"),
        pytest.param("JWT_SECRET_KEY", "otra-clave-ficticia-" * 4, id="firma_ajena"),
    ],
)
def test_me_con_token_expirado_o_ajeno_responde_401(
    client: TestClient,
    student: Student,
    monkeypatch: pytest.MonkeyPatch,
    variable: str,
    value: str,
) -> None:
    # Solo se emite el token con otra configuración; la app lo valida con la normal.
    with monkeypatch.context() as other_config:
        other_config.setenv(variable, value)
        token = create_access_token(student.id)

    response = client.get("/auth/me", headers={"Authorization": f"Bearer {token}"})

    assert response.status_code == 401
    assert response.json() == NOT_AUTHENTICATED
