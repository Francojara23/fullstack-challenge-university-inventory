from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.db.dependencies import get_db
from app.modules.auth.dependencies import get_current_student
from app.modules.auth.schema import LoginRequest, TokenResponse
from app.modules.auth.service import AuthService
from app.modules.students.exceptions import EmailAlreadyExistsError
from app.modules.students.model import Student
from app.modules.students.schema import StudentCreate, StudentResponse
from app.modules.students.service import StudentService

router = APIRouter(prefix="/auth", tags=["Auth"])
service = AuthService()
student_service = StudentService()


@router.post(
    "/register",
    response_model=StudentResponse,
    responses={
        409: {"description": "El email ya está registrado"},
    },
    status_code=status.HTTP_201_CREATED,
)
def register(student: StudentCreate, db: Annotated[Session, Depends(get_db)]) -> StudentResponse:
    """Registro público de estudiantes. No inicia sesión: el token se obtiene en ``/login``."""
    try:
        return student_service.create_student(student, db)
    except EmailAlreadyExistsError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT, detail="El email ya está registrado"
        ) from exc


@router.post(
    "/login",
    response_model=TokenResponse,
    responses={
        200: {"description": "Autenticación exitosa"},
        401: {"description": "Credenciales incorrectas o cuenta inactiva"},
        422: {"description": "Datos de entrada inválidos"},
    },
    status_code=status.HTTP_200_OK,
)
def login(credentials: LoginRequest, db: Annotated[Session, Depends(get_db)]) -> TokenResponse:
    """Login público: devuelve un JWT Bearer. 401 genérico ante cualquier fallo."""
    return service.login(credentials, db)


@router.get(
    "/me",
    response_model=StudentResponse,
    responses={
        200: {"description": "Autenticación exitosa"},
        401: {"description": "Token ausente, inválido, expirado o cuenta inactiva"},
    },
    status_code=status.HTTP_200_OK,
)
def get_me(current_student: Annotated[Student, Depends(get_current_student)]) -> StudentResponse:
    """Devuelve los datos del estudiante autenticado."""
    return StudentResponse.model_validate(current_student)
