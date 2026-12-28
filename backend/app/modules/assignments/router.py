from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.db.dependencies import get_db
from app.modules.assignments.exceptions import (
    AlreadyEnrolledError,
    AssignmentError,
    ScheduleConflictError,
    SessionFullError,
    SessionNotAvailableError,
)
from app.modules.assignments.schema import AssignmentCreate, AssignmentResponse, AssignmentUpdate
from app.modules.assignments.service import AssignmentService
from app.modules.auth.dependencies import get_current_student
from app.modules.auth.exceptions import authentication_not_validated
from app.modules.students.model import Student

router = APIRouter(prefix="/assignments", tags=["Assignments"])

CurrentStudent = Annotated[Student, Depends(get_current_student)]


def assignment_not_found() -> HTTPException:
    return HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Enrollment not found")


def to_http_exception(error: AssignmentError) -> HTTPException:
    match error:
        case SessionNotAvailableError():
            return HTTPException(status.HTTP_404_NOT_FOUND, "Session not found")
        case AlreadyEnrolledError():
            return HTTPException(
                status.HTTP_409_CONFLICT, "You are already enrolled in this session"
            )
        case ScheduleConflictError():
            return HTTPException(
                status.HTTP_409_CONFLICT,
                "The schedule overlaps with another session you are enrolled in",
            )
        case SessionFullError():
            return HTTPException(status.HTTP_409_CONFLICT, "The session has no available capacity")
        case _:
            # The student was deactivated while the request was being processed.
            return authentication_not_validated()


@router.post(
    "/",
    response_model=AssignmentResponse,
    responses={
        401: {"description": "Not authenticated or invalid credentials"},
        404: {"description": "Session not found"},
        409: {"description": "Already enrolled, overlapping schedule or no available capacity"},
    },
    status_code=status.HTTP_201_CREATED,
)
def create_assignment(
    assignment: AssignmentCreate,
    current_student: CurrentStudent,
    db: Annotated[Session, Depends(get_db)],
) -> AssignmentResponse:
    service = AssignmentService()
    try:
        return service.create_assignment(current_student.id, assignment, db)
    except AssignmentError as exc:
        raise to_http_exception(exc) from exc


@router.get(
    "/",
    response_model=list[AssignmentResponse],
    responses={
        401: {"description": "Not authenticated or invalid credentials"},
    },
    status_code=status.HTTP_200_OK,
)
def get_assignments(
    current_student: CurrentStudent, db: Annotated[Session, Depends(get_db)]
) -> list[AssignmentResponse]:
    service = AssignmentService()
    return service.get_assignments(current_student.id, db)


@router.get(
    "/{assignment_id}",
    response_model=AssignmentResponse,
    responses={
        401: {"description": "Not authenticated or invalid credentials"},
        404: {"description": "Enrollment not found"},
    },
    status_code=status.HTTP_200_OK,
)
def get_assignment_by_id(
    assignment_id: UUID,
    current_student: CurrentStudent,
    db: Annotated[Session, Depends(get_db)],
) -> AssignmentResponse:
    service = AssignmentService()
    assignment = service.get_assignment_by_id(assignment_id, current_student.id, db)
    if assignment is None:
        raise assignment_not_found()
    return assignment


@router.patch(
    "/{assignment_id}",
    response_model=AssignmentResponse,
    responses={
        401: {"description": "Not authenticated or invalid credentials"},
        404: {"description": "Enrollment or session not found"},
        409: {"description": "Already enrolled, overlapping schedule or no available capacity"},
    },
    status_code=status.HTTP_200_OK,
)
def update_assignment(
    assignment_id: UUID,
    update: AssignmentUpdate,
    current_student: CurrentStudent,
    db: Annotated[Session, Depends(get_db)],
) -> AssignmentResponse:
    service = AssignmentService()
    try:
        assignment = service.update_assignment(assignment_id, current_student.id, update, db)
    except AssignmentError as exc:
        raise to_http_exception(exc) from exc
    if assignment is None:
        raise assignment_not_found()
    return assignment


@router.delete(
    "/{assignment_id}",
    responses={
        401: {"description": "Not authenticated or invalid credentials"},
        404: {"description": "Enrollment not found"},
    },
    status_code=status.HTTP_204_NO_CONTENT,
)
def delete_assignment(
    assignment_id: UUID,
    current_student: CurrentStudent,
    db: Annotated[Session, Depends(get_db)],
) -> None:
    service = AssignmentService()
    try:
        deleted = service.delete_assignment(assignment_id, current_student.id, db)
    except AssignmentError as exc:
        raise to_http_exception(exc) from exc
    if not deleted:
        raise assignment_not_found()
