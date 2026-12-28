from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.db.dependencies import get_db
from app.modules.auth.dependencies import get_current_student, require_admin_api_key
from app.modules.sessions.exceptions import CapacityBelowEnrolledError, InvalidSessionDatesError
from app.modules.sessions.schema import SessionCreate, SessionResponse, SessionUpdate
from app.modules.sessions.service import SessionService

router = APIRouter(prefix="/sessions", tags=["Sessions"])


@router.post(
    "/",
    dependencies=[Depends(require_admin_api_key)],
    response_model=SessionResponse,
    responses={
        401: {"description": "Missing or invalid API key"},
    },
    status_code=status.HTTP_201_CREATED,
)
def create_session(
    session: SessionCreate, db: Annotated[Session, Depends(get_db)]
) -> SessionResponse:
    service = SessionService()
    return service.create_session(session, db)


@router.get(
    "/",
    dependencies=[Depends(get_current_student)],
    response_model=list[SessionResponse],
    responses={
        401: {"description": "Not authenticated or invalid credentials"},
    },
    status_code=status.HTTP_200_OK,
)
def get_sessions(db: Annotated[Session, Depends(get_db)]) -> list[SessionResponse]:
    service = SessionService()
    return service.get_sessions(db)


@router.get(
    "/{session_id}",
    dependencies=[Depends(get_current_student)],
    response_model=SessionResponse,
    responses={
        401: {"description": "Not authenticated or invalid credentials"},
        404: {"description": "Session not found"},
    },
    status_code=status.HTTP_200_OK,
)
def get_session_by_id(session_id: UUID, db: Annotated[Session, Depends(get_db)]) -> SessionResponse:
    service = SessionService()
    session = service.get_session_by_id(session_id, db)
    if session is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Session not found")
    return session


@router.patch(
    "/{session_id}",
    dependencies=[Depends(require_admin_api_key)],
    response_model=SessionResponse,
    responses={
        401: {"description": "Missing or invalid API key"},
        404: {"description": "Session not found"},
        409: {"description": "Capacity is lower than the number of enrolled students"},
    },
    status_code=status.HTTP_200_OK,
)
def update_session(
    session_id: UUID,
    update: SessionUpdate,
    db: Annotated[Session, Depends(get_db)],
) -> SessionResponse:
    service = SessionService()
    try:
        session = service.update_session(session_id, update, db)
    except InvalidSessionDatesError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="End date must be after start date",
        ) from exc
    except CapacityBelowEnrolledError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Capacity cannot be lower than the number of enrolled students",
        ) from exc
    if session is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Session not found")
    return session


@router.delete(
    "/{session_id}",
    dependencies=[Depends(require_admin_api_key)],
    response_model=SessionResponse,
    responses={
        401: {"description": "Missing or invalid API key"},
        404: {"description": "Session not found"},
    },
    status_code=status.HTTP_200_OK,
)
def delete_session(session_id: UUID, db: Annotated[Session, Depends(get_db)]) -> SessionResponse:
    service = SessionService()
    session = service.delete_session(session_id, db)
    if session is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Session not found")
    return session
