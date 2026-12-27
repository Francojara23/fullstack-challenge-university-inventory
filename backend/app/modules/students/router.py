from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.db.dependencies import get_db
from app.modules.auth.dependencies import require_admin_api_key, require_own_student
from app.modules.students.exceptions import EmailAlreadyExistsError
from app.modules.students.schema import StudentCreate, StudentUpdate
from app.modules.students.service import StudentResponse, StudentService

router = APIRouter(prefix="/students", tags=["Students"])


@router.post(
    "/",
    dependencies=[Depends(require_admin_api_key)],
    response_model=StudentResponse,
    responses={
        401: {"description": "API key ausente o inválida"},
        409: {"description": "El email ya está registrado"},
    },
    status_code=status.HTTP_201_CREATED,
)
def create_student(
    student: StudentCreate, db: Annotated[Session, Depends(get_db)]
) -> StudentResponse:
    """Alta administrativa con ``X-API-Key``. Los estudiantes se registran en ``/auth/register``."""
    service = StudentService()
    try:
        return service.create_student(student, db)
    except EmailAlreadyExistsError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT, detail="El email ya está registrado"
        ) from exc


@router.get(
    "/{student_id}",
    dependencies=[Depends(require_own_student)],
    response_model=StudentResponse,
    responses={
        401: {"description": "No autenticado o credenciales inválidas"},
        403: {"description": "El usuario no es el propio"},
        404: {"description": "Student no encontrado"},
    },
    status_code=status.HTTP_200_OK,
)
def get_student_by_id(student_id: UUID, db: Annotated[Session, Depends(get_db)]) -> StudentResponse:
    service = StudentService()
    student = service.get_student_by_id(student_id, db)
    if student is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Student no encontrado")
    return student


@router.patch(
    "/{student_id}",
    dependencies=[Depends(require_own_student)],
    response_model=StudentResponse,
    responses={
        401: {"description": "No autenticado o credenciales inválidas"},
        403: {"description": "El usuario no es el propio"},
        404: {"description": "Student no encontrado"},
        409: {"description": "El email ya está registrado"},
    },
    status_code=status.HTTP_200_OK,
)
def update_student(
    student_id: UUID,
    update: StudentUpdate,
    db: Annotated[Session, Depends(get_db)],
) -> StudentResponse:
    service = StudentService()
    try:
        student = service.update_student(student_id, update, db)
    except EmailAlreadyExistsError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT, detail="El email ya está registrado"
        ) from exc
    if student is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Student no encontrado")
    return student


@router.patch(
    "/{student_id}/delete",
    dependencies=[Depends(require_own_student)],
    response_model=StudentResponse,
    responses={
        401: {"description": "No autenticado o credenciales inválidas"},
        403: {"description": "El usuario no es el propio"},
        404: {"description": "Student no encontrado"},
    },
    status_code=status.HTTP_200_OK,
)
def deleted_student(
    student_id: UUID,
    db: Annotated[Session, Depends(get_db)],
) -> StudentResponse:
    service = StudentService()
    student = service.delete(student_id, db)
    if student is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Student no encontrado")
    return student
