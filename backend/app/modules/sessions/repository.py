from collections.abc import Collection, Sequence
from datetime import datetime
from uuid import UUID

from sqlalchemy import ColumnElement, and_, exists, func, or_, select, update
from sqlalchemy.orm import Session

from app.modules.sessions.model import ClassSession


def is_open() -> ColumnElement[bool]:
    """Active session that has not ended, even if expiration has not deactivated it yet."""
    return and_(ClassSession.is_active.is_(True), ClassSession.end_datetime > func.now())


class SessionRepository:
    def create(self, class_session: ClassSession, db: Session) -> ClassSession:
        db.add(class_session)
        db.flush()
        return class_session

    def get_all(self, db: Session) -> Sequence[ClassSession]:
        statement = (
            select(ClassSession)
            .where(is_open())
            .order_by(ClassSession.start_datetime, ClassSession.id)
        )
        return db.scalars(statement).all()

    def get_by_id(self, session_id: UUID, db: Session) -> ClassSession | None:
        statement = select(ClassSession).where(ClassSession.id == session_id, is_open())
        return db.scalar(statement)

    def lock_by_ids(self, session_ids: Collection[UUID], db: Session) -> Sequence[ClassSession]:
        """Lock the rows, active or not, until the end of the transaction.

        The fixed order by id prevents deadlocks between operations that lock several rows.
        """
        statement = (
            select(ClassSession)
            .where(ClassSession.id.in_(session_ids))
            .order_by(ClassSession.id)
            .with_for_update()
            .execution_options(populate_existing=True)
        )
        return db.scalars(statement).all()

    def is_loaded(self, session_id: UUID, name: str, start_datetime: datetime, db: Session) -> bool:
        condition = or_(
            ClassSession.id == session_id,
            and_(ClassSession.name == name, ClassSession.start_datetime == start_datetime),
        )
        return bool(db.scalar(select(exists().where(condition))))

    def update(self, class_session: ClassSession, db: Session) -> ClassSession:
        db.flush()
        return class_session

    def deactivate_expired(self, db: Session) -> int:
        # Rows locked by another operation are left for the next run.
        expired_ids = (
            select(ClassSession.id)
            .where(ClassSession.is_active.is_(True), ClassSession.end_datetime <= func.now())
            .with_for_update(skip_locked=True)
        )
        statement = (
            update(ClassSession)
            .where(ClassSession.id.in_(expired_ids))
            .values(is_active=False)
            .returning(ClassSession.id)
            .execution_options(synchronize_session=False)
        )
        return len(db.scalars(statement).all())

    def delete(self, class_session: ClassSession, db: Session) -> ClassSession:
        class_session.is_active = False
        db.flush()
        return class_session
