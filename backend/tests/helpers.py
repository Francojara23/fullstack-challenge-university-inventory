"""Helpers compartidos por los módulos de test (sin fixtures ni estado)."""

from collections.abc import Generator
from contextlib import contextmanager
from uuid import UUID, uuid4

import pytest
from pydantic import BaseModel, ValidationError
from sqlalchemy.orm import Session

from app.core.security import create_access_token

# Justo el mínimo de 8 caracteres: el registro prueba también que el límite se acepta.
VALID_PASSWORD = "clave123"


def unique_email(prefix: str = "test") -> str:
    return f"{prefix}-{uuid4().hex}@example.com"


def bearer_headers(student_id: UUID) -> dict[str, str]:
    return {"Authorization": f"Bearer {create_access_token(student_id)}"}


def student_payload(**overrides: object) -> dict[str, object]:
    """Body válido para registrar un estudiante; ``overrides`` pisa o agrega campos."""
    return {
        "first_name": "Ana",
        "last_name": "Pérez",
        "email": unique_email("student"),
        "password": VALID_PASSWORD,
        **overrides,
    }


def session_payload(**overrides: object) -> dict[str, object]:
    """Body válido para crear una sesión de clase; ``overrides`` pisa o agrega campos."""
    return {
        "name": "Fisica I",
        "start_datetime": "2024-04-16T08:00:00Z",
        "end_datetime": "2024-04-16T10:00:00Z",
        "capacity": 10,
        **overrides,
    }


def invalid_fields(schema: type[BaseModel], payload: dict[str, object]) -> set[str]:
    """Campos por los que ``schema`` rechaza el payload; falla si lo acepta."""
    with pytest.raises(ValidationError) as error:
        schema.model_validate(payload)
    return {str(detail["loc"][0]) for detail in error.value.errors()}


@contextmanager
def borrowed_session(session: Session) -> Generator[Session]:
    """Presta la sesión del test a la app en lugar de ``SessionLocal()``.

    En producción la sesión se cierra al terminar y lo no confirmado se pierde. Como el test
    comparte la sesión, sin este ``rollback`` un ``commit`` faltante en un service pasaría
    inadvertido. Por lo mismo, el setup previo a una llamada debe confirmarse.
    """
    try:
        yield session
    finally:
        session.rollback()
