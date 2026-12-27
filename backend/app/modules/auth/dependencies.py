from typing import Annotated

from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.core.security import decode_access_token
from app.db.dependencies import get_db
from app.modules.auth.exceptions import authentication_not_validated
from app.modules.students.model import Student
from app.modules.students.repository import StudentRepository

bearer_scheme = HTTPBearer(auto_error=False)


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
