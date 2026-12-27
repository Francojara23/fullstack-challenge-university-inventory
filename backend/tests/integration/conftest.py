"""Integración: PostgreSQL de test (``university_inscription_test``), API y factories."""

import os
from collections.abc import Callable, Generator
from pathlib import Path

import pytest
from alembic.config import Config
from dotenv import dotenv_values
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from alembic import command
from tests.helpers import VALID_PASSWORD, bearer_headers, borrowed_session, unique_email

PROJECT_ROOT = Path(__file__).resolve().parents[2]
TEST_DATABASE = "university_inscription_test"

# Sin .env.test (por ejemplo en CI) se usan las variables POSTGRES_* ya definidas en el entorno.
os.environ.update(
    {
        name: value
        for name, value in dotenv_values(PROJECT_ROOT / ".env.test").items()
        if name.startswith("POSTGRES_") and value is not None
    }
)

if os.getenv("POSTGRES_DB") != TEST_DATABASE:
    raise ValueError(
        f"POSTGRES_DB debe ser {TEST_DATABASE}: copiá .env.test.example a .env.test "
        "o definí las variables POSTGRES_*"
    )

# La app crea su engine al importarse: por eso se importa recién acá, con el entorno ya fijado.
from app.core.security import hash_password  # noqa: E402
from app.db.database import engine  # noqa: E402
from app.db.dependencies import get_db  # noqa: E402
from app.main import app  # noqa: E402
from app.modules.students.model import Student  # noqa: E402

if engine.url.database != TEST_DATABASE:
    raise ValueError(f"El engine de la app debe apuntar a {TEST_DATABASE}")


@pytest.fixture(scope="session")
def migrated_database() -> None:
    """Crea o actualiza las tablas con las migraciones reales, una vez por corrida."""
    command.upgrade(Config(PROJECT_ROOT / "alembic.ini"), "head")


@pytest.fixture
def db_session(migrated_database: None) -> Generator[Session]:
    """Sesión dentro de una transacción externa que se revierte al final del test."""
    with engine.connect() as connection:
        transaction = connection.begin()
        session = Session(bind=connection, join_transaction_mode="create_savepoint")

        try:
            yield session
        finally:
            session.close()
            transaction.rollback()


@pytest.fixture
def client(db_session: Session) -> Generator[TestClient]:
    def override_get_db() -> Generator[Session]:
        with borrowed_session(db_session) as session:
            yield session

    app.dependency_overrides[get_db] = override_get_db

    try:
        with TestClient(app) as test_client:
            yield test_client
    finally:
        app.dependency_overrides.clear()


@pytest.fixture
def create_student(db_session: Session) -> Callable[..., Student]:
    """Crea estudiantes directamente en BD, con un hash real que sirve para el login."""

    def factory(
        email: str | None = None,
        password: str = VALID_PASSWORD,
        is_active: bool = True,
    ) -> Student:
        student = Student(
            first_name="Estudiante",
            last_name="Test",
            email=email or unique_email("student"),
            password_hash=hash_password(password),
            is_active=is_active,
        )
        db_session.add(student)
        # Solo libera el savepoint (create_savepoint): un rollback posterior de un
        # service no borra este setup y todo se revierte al final del test.
        db_session.commit()
        return student

    return factory


@pytest.fixture
def student(create_student: Callable[..., Student]) -> Student:
    return create_student()


@pytest.fixture
def auth_headers(student: Student) -> dict[str, str]:
    return bearer_headers(student.id)


@pytest.fixture
def api_key_headers() -> dict[str, str]:
    return {"X-API-Key": os.environ["ADMIN_API_KEY"]}
