from uuid import UUID

from sqlalchemy.orm import Session

from app.modules.sessions.exceptions import CapacityBelowEnrolledError, InvalidSessionDatesError
from app.modules.sessions.model import ClassSession
from app.modules.sessions.repository import SessionRepository
from app.modules.sessions.schema import SessionCreate, SessionResponse, SessionUpdate


class SessionService:
    def create_session(self, session: SessionCreate, db: Session) -> SessionResponse:
        new_session = ClassSession(
            name=session.name,
            start_datetime=session.start_datetime,
            end_datetime=session.end_datetime,
            capacity=session.capacity,
            available_capacity=session.capacity,
        )

        repository = SessionRepository()
        try:
            saved_session = repository.create(new_session, db)
            db.commit()
        except Exception:
            db.rollback()
            raise

        return SessionResponse.model_validate(saved_session)

    def get_sessions(self, db: Session) -> list[SessionResponse]:
        repository = SessionRepository()
        return [SessionResponse.model_validate(session) for session in repository.get_all(db)]

    def get_session_by_id(self, session_id: UUID, db: Session) -> SessionResponse | None:
        repository = SessionRepository()
        class_session = repository.get_by_id(session_id, db)
        if class_session is None:
            return None
        return SessionResponse.model_validate(class_session)

    def update_session(
        self, session_id: UUID, update: SessionUpdate, db: Session
    ) -> SessionResponse | None:

        repository = SessionRepository()
        # The lock prevents a concurrent enrollment from changing the available capacity.
        repository.lock_by_ids([session_id], db)
        class_session = repository.get_by_id(session_id, db)

        if class_session is None:
            return None

        changes = update.model_dump(exclude_unset=True)

        start_datetime = changes.get("start_datetime", class_session.start_datetime)
        end_datetime = changes.get("end_datetime", class_session.end_datetime)
        if end_datetime <= start_datetime:
            raise InvalidSessionDatesError

        enrolled = class_session.capacity - class_session.available_capacity
        available_capacity = changes.get("capacity", class_session.capacity) - enrolled
        if available_capacity < 0:
            raise CapacityBelowEnrolledError
        class_session.available_capacity = available_capacity

        for field, value in changes.items():
            setattr(class_session, field, value)

        try:
            updated_session = repository.update(class_session, db)
            db.commit()
        except Exception:
            db.rollback()
            raise

        return SessionResponse.model_validate(updated_session)

    def deactivate_expired_sessions(self, db: Session) -> int:
        repository = SessionRepository()
        try:
            deactivated = repository.deactivate_expired(db)
            db.commit()
        except Exception:
            db.rollback()
            raise

        return deactivated

    def delete_session(self, session_id: UUID, db: Session) -> SessionResponse | None:
        repository = SessionRepository()
        class_session = repository.get_by_id(session_id, db)

        if class_session is None:
            return None

        try:
            deleted_session = repository.delete(class_session, db)
            db.commit()
        except Exception:
            db.rollback()
            raise

        return SessionResponse.model_validate(deleted_session)
