from collections.abc import Sequence
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.modules.sessions.model import ClassSession


class SessionRepository:
    def create(self, class_session: ClassSession, db: Session) -> ClassSession:
        db.add(class_session)
        db.flush()
        return class_session

    def get_all(self, db: Session) -> Sequence[ClassSession]:
        statement = (
            select(ClassSession)
            .where(ClassSession.is_active.is_(True))
            .order_by(ClassSession.start_datetime, ClassSession.id)
        )
        return db.scalars(statement).all()

    def get_by_id(self, session_id: UUID, db: Session) -> ClassSession | None:
        statement = select(ClassSession).where(
            ClassSession.id == session_id, ClassSession.is_active.is_(True)
        )
        return db.scalar(statement)

    def update(self, class_session: ClassSession, db: Session) -> ClassSession:
        db.flush()
        return class_session

    def delete(self, class_session: ClassSession, db: Session) -> ClassSession:
        class_session.is_active = False
        db.flush()
        return class_session
