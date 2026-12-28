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
        409: {"description": "Email is already registered"},
    },
    status_code=status.HTTP_201_CREATED,
)
def register(student: StudentCreate, db: Annotated[Session, Depends(get_db)]) -> StudentResponse:
    """Public student registration. It does not log in: the token is obtained at ``/login``."""
    try:
        return student_service.create_student(student, db)
    except EmailAlreadyExistsError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT, detail="Email is already registered"
        ) from exc


@router.post(
    "/login",
    response_model=TokenResponse,
    responses={
        200: {"description": "Successful authentication"},
        401: {"description": "Incorrect credentials or inactive account"},
        422: {"description": "Invalid input data"},
    },
    status_code=status.HTTP_200_OK,
)
def login(credentials: LoginRequest, db: Annotated[Session, Depends(get_db)]) -> TokenResponse:
    """Public login: returns a Bearer JWT. Generic 401 on any failure."""
    return service.login(credentials, db)


@router.get(
    "/me",
    response_model=StudentResponse,
    responses={
        200: {"description": "Successful authentication"},
        401: {"description": "Missing, invalid or expired token, or inactive account"},
    },
    status_code=status.HTTP_200_OK,
)
def get_me(current_student: Annotated[Student, Depends(get_current_student)]) -> StudentResponse:
    """Return the authenticated student's data."""
    return StudentResponse.model_validate(current_student)
