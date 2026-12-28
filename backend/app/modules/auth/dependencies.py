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
    """Dependency that resolves the authenticated student from the Bearer token.

    On every request it checks against the database (it does not trust the token
    alone) that the student exists and is active.

    Raises:
        HTTPException: 401 "Could not validate authentication" if the header is missing,
            the token is invalid/expired, or the student does not exist or is
            inactive. It never responds 403.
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
    """Require the administrative API key in the ``X-API-Key`` header.

    Raises:
        HTTPException: 401 if it is missing, does not match or ``ADMIN_API_KEY`` is not set.
    """
    expected = settings.ADMIN_API_KEY.get_secret_value()
    # Without this check, an unset key ("") would accept an empty header.
    if not expected or api_key is None:
        raise invalid_api_key_exception()
    # Constant-time comparison: it does not reveal how many characters match.
    if not secrets.compare_digest(api_key.encode(), expected.encode()):
        raise invalid_api_key_exception()


def require_own_student(
    student_id: UUID,
    current_student: Annotated[Student, Depends(get_current_student)],
) -> None:
    """Require the ``student_id`` in the path to be the authenticated student's.

    Raises:
        HTTPException: 403 for any other id, existing or not, to avoid revealing accounts.
    """
    if student_id != current_student.id:
        raise not_own_student_exception()
