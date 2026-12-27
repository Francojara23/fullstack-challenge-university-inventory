from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.db.dependencies import get_db
from app.modules.auth.dependencies import get_current_student
from app.modules.students.exceptions import EmailAlreadyExistsError
from app.modules.students.schema import StudentCreate, StudentUpdate
from app.modules.students.service import StudentResponse, StudentService

router = APIRouter(
    prefix="/students", tags=["Students"], dependencies=[Depends(get_current_student)]
)


@router.post(
    "/",
    response_model=StudentResponse,
    responses={
        401: {"description": "No autenticado o credenciales inválidas"},
        409: {"description": "El email ya está registrado"},
    },
    status_code=status.HTTP_201_CREATED,
)
def create_student(
    student: StudentCreate, db: Annotated[Session, Depends(get_db)]
) -> StudentResponse:
    service = StudentService()
    try:
        return service.create_student(student, db)
    except EmailAlreadyExistsError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT, detail="El email ya está registrado"
        ) from exc


@router.get(
    "/{student_id}",
    response_model=StudentResponse,
    responses={
        401: {"description": "No autenticado o credenciales inválidas"},
        404: {"description": "Student no encontrado"},
    },
    status_code=status.HTTP_200_OK,
)
def get_student_by_id(student_id: UUID, db: Annotated[Session, Depends(get_db)]) -> StudentResponse:
    service = StudentService()
    student = service.get_student_by_id(student_id, db)
    if student is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Student no existente")
    return student


@router.patch(
    "/{student_id}",
    response_model=StudentResponse,
    responses={
        401: {"description": "No autenticado o credenciales inválidas"},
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
    response_model=StudentResponse,
    responses={
        401: {"description": "No autenticado o credenciales inválidas"},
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
