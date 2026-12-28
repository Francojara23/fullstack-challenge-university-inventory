"""Integration: test PostgreSQL (``university_inscription_test``), API and factories."""

import os
from collections.abc import Callable, Generator
from datetime import UTC, datetime
from pathlib import Path
from uuid import UUID

import pytest
from alembic.config import Config
from dotenv import dotenv_values
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from alembic import command
from tests.helpers import VALID_PASSWORD, bearer_headers, borrowed_session, unique_email

PROJECT_ROOT = Path(__file__).resolve().parents[2]
TEST_DATABASE = "university_inscription_test"

# Without .env.test (e.g. in CI), the POSTGRES_* variables already set in the environment are used.
os.environ.update(
    {
        name: value
        for name, value in dotenv_values(PROJECT_ROOT / ".env.test").items()
        if name.startswith("POSTGRES_") and value is not None
    }
)

if os.getenv("POSTGRES_DB") != TEST_DATABASE:
    raise ValueError(
        f"POSTGRES_DB must be {TEST_DATABASE}: copy .env.test.example to .env.test "
        "or set the POSTGRES_* variables"
    )

# The app creates its engine on import, so it is imported only here, once the environment is set.
from app.core.security import hash_password  # noqa: E402
from app.db.database import engine  # noqa: E402
from app.db.dependencies import get_db  # noqa: E402
from app.main import app  # noqa: E402
from app.modules.sessions.model import ClassSession  # noqa: E402
from app.modules.students.model import Student  # noqa: E402

if engine.url.database != TEST_DATABASE:
    raise ValueError(f"The app engine must point to {TEST_DATABASE}")


@pytest.fixture(scope="session")
def migrated_database() -> None:
    """Create or update the tables with the real migrations, once per run."""
    command.upgrade(Config(PROJECT_ROOT / "alembic.ini"), "head")


@pytest.fixture
def db_session(migrated_database: None) -> Generator[Session]:
    """Session inside an outer transaction that is rolled back at the end of the test."""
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
    """Create students directly in the database, with a real hash that works for login."""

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
        # Only releases the savepoint (create_savepoint): a later rollback in a service
        # does not undo this setup, and everything is rolled back at the end of the test.
        db_session.commit()
        return student

    return factory


@pytest.fixture
def student(create_student: Callable[..., Student]) -> Student:
    return create_student()


@pytest.fixture
def create_session(db_session: Session) -> Callable[..., UUID]:
    """Create class sessions on April 16 directly in the database and return their id."""

    def factory(
        start_hour: int = 8,
        end_hour: int = 10,
        capacity: int = 10,
        available_capacity: int | None = None,
        is_active: bool = True,
        year: int = 2099,
    ) -> UUID:
        class_session = ClassSession(
            name="Fisica I",
            start_datetime=datetime(year, 4, 16, start_hour, tzinfo=UTC),
            end_datetime=datetime(year, 4, 16, end_hour, tzinfo=UTC),
            capacity=capacity,
            available_capacity=capacity if available_capacity is None else available_capacity,
            is_active=is_active,
        )
        db_session.add(class_session)
        db_session.commit()
        return class_session.id

    return factory


@pytest.fixture
def auth_headers(student: Student) -> dict[str, str]:
    return bearer_headers(student.id)


@pytest.fixture
def api_key_headers() -> dict[str, str]:
    return {"X-API-Key": os.environ["ADMIN_API_KEY"]}
