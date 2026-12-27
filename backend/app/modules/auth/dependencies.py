import secrets
from typing import Annotated
from uuid import UUID

from fastapi import Depends
from fastapi.security import APIKeyHeader, HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.security import decode_access_token
from app.db.dependencies import get_db
from app.modules.auth.exceptions import (
    authentication_not_validated,
    invalid_api_key_exception,
    not_own_student_exception,
)
from app.modules.students.model import Student
from app.modules.students.repository import StudentRepository

bearer_scheme = HTTPBearer(auto_error=False)
api_key_scheme = APIKeyHeader(name="X-API-Key", auto_error=False)


def get_current_student(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer_scheme)],
    db: Annotated[Session, Depends(get_db)],
) -> Student:
    """Dependencia que resuelve el estudiante autenticado a partir del Bearer token.

    En cada request revalida contra la BD (no confía solo en el token) que el
    estudiante exista y esté activo.

    Raises:
        HTTPException: 401 "No se pudo validar la autenticación" si falta el header,
            el token es inválido/expirado, o el estudiante no existe o está
            inactivo. Nunca responde 403.
    """
    if credentials is None:
        raise authentication_not_validated()
    token = credentials.credentials
    try:
        student_id = decode_access_token(token)
    except ValueError:
        raise authentication_not_validated() from None

    student_repository = StudentRepository()
    student = student_repository.get_by_id(student_id, db)

    if student is None:
        raise authentication_not_validated()

    if student.is_active is False:
        raise authentication_not_validated()

    return student


def require_admin_api_key(
    api_key: Annotated[str | None, Depends(api_key_scheme)],
) -> None:
    """Exige la API key administrativa en el header ``X-API-Key``.

    Raises:
        HTTPException: 401 si falta, no coincide o ``ADMIN_API_KEY`` no está configurada.
    """
    expected = settings.ADMIN_API_KEY.get_secret_value()
    # Sin este control, una key sin configurar ("") aceptaría un header vacío.
    if not expected or api_key is None:
        raise invalid_api_key_exception()
    # Comparación en tiempo constante: no revela cuántos caracteres coinciden.
    if not secrets.compare_digest(api_key.encode(), expected.encode()):
        raise invalid_api_key_exception()


def require_own_student(
    student_id: UUID,
    current_student: Annotated[Student, Depends(get_current_student)],
) -> None:
    """Exige que el ``student_id`` de la ruta sea el del estudiante autenticado.

    Raises:
        HTTPException: 403 si es otro id, exista o no, para no revelar qué cuentas hay.
    """
    if student_id != current_student.id:
        raise not_own_student_exception()
