from typing import Annotated

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.db.dependencies import get_db
from app.modules.auth.dependencies import get_current_student
from app.modules.auth.schema import LoginRequest, TokenResponse
from app.modules.auth.service import AuthService
from app.modules.students.model import Student
from app.modules.students.schema import StudentResponse

router = APIRouter(prefix="/auth", tags=["Auth"])
service = AuthService()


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
