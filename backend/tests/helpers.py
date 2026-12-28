"""Helpers shared by the test modules (no fixtures or state)."""

from collections.abc import Generator
from contextlib import contextmanager
from uuid import UUID, uuid4

import pytest
from pydantic import BaseModel, ValidationError
from sqlalchemy.orm import Session

from app.core.security import create_access_token

# Exactly the 8-character minimum: registration also proves that the limit is accepted.
VALID_PASSWORD = "clave123"


def unique_email(prefix: str = "test") -> str:
    return f"{prefix}-{uuid4().hex}@example.com"


def bearer_headers(student_id: UUID) -> dict[str, str]:
    return {"Authorization": f"Bearer {create_access_token(student_id)}"}


def student_payload(**overrides: object) -> dict[str, object]:
    """Valid body to register a student; ``overrides`` replaces or adds fields."""
    return {
        "first_name": "Ana",
        "last_name": "Pérez",
        "email": unique_email("student"),
        "password": VALID_PASSWORD,
        **overrides,
    }


def session_payload(**overrides: object) -> dict[str, object]:
    """Valid body to create a far-future session; ``overrides`` replaces or adds fields."""
    return {
        "name": "Fisica I",
        "start_datetime": "2099-04-16T08:00:00Z",
        "end_datetime": "2099-04-16T10:00:00Z",
        "capacity": 10,
        **overrides,
    }


def invalid_fields(schema: type[BaseModel], payload: dict[str, object]) -> set[str]:
    """Fields for which ``schema`` rejects the payload; fails if it is accepted."""
    with pytest.raises(ValidationError) as error:
        schema.model_validate(payload)
    return {str(detail["loc"][0]) for detail in error.value.errors()}


@contextmanager
def borrowed_session(session: Session) -> Generator[Session]:
    """Lend the test's session to the app in place of ``SessionLocal()``.

    In production the session is closed at the end and uncommitted work is lost. Since the test
    shares the session, without this ``rollback`` a missing ``commit`` in a service would go
    unnoticed. For the same reason, any setup done before a call must be committed.
    """
    try:
        yield session
    finally:
        session.rollback()
