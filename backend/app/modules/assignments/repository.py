from collections.abc import Sequence
from uuid import UUID

from sqlalchemy import delete, exists, select
from sqlalchemy.orm import Session

from app.modules.assignments.model import Assignment
from app.modules.sessions.model import ClassSession
from app.modules.sessions.repository import is_open


class AssignmentRepository:
    def create(self, assignment: Assignment, db: Session) -> Assignment:
        db.add(assignment)
        db.flush()
        return assignment

    def get_all_by_student(self, student_id: UUID, db: Session) -> Sequence[Assignment]:
        statement = (
            select(Assignment)
            .where(Assignment.student_id == student_id)
            .order_by(Assignment.created_at, Assignment.id)
        )
        return db.scalars(statement).all()

    def get_by_id(self, assignment_id: UUID, student_id: UUID, db: Session) -> Assignment | None:
        statement = select(Assignment).where(
            Assignment.id == assignment_id, Assignment.student_id == student_id
        )
        return db.scalar(statement)

    def get_session_ids(self, student_id: UUID, db: Session) -> Sequence[UUID]:
        statement = select(Assignment.session_id).where(Assignment.student_id == student_id)
        return db.scalars(statement).all()

    def is_enrolled(self, student_id: UUID, session_id: UUID, db: Session) -> bool:
        condition = exists().where(
            Assignment.student_id == student_id, Assignment.session_id == session_id
        )
        return bool(db.scalar(select(condition)))

    def has_schedule_conflict(
        self,
        student_id: UUID,
        class_session: ClassSession,
        db: Session,
        ignored_assignment_id: UUID | None = None,
    ) -> bool:
        statement = (
            select(Assignment.id)
            .join(ClassSession, ClassSession.id == Assignment.session_id)
            .where(
                Assignment.student_id == student_id,
                is_open(),
                ClassSession.start_datetime < class_session.end_datetime,
                ClassSession.end_datetime > class_session.start_datetime,
            )
            .limit(1)
        )
        if ignored_assignment_id is not None:
            statement = statement.where(Assignment.id != ignored_assignment_id)
        return db.scalar(statement) is not None

    def update(self, assignment: Assignment, db: Session) -> Assignment:
        db.flush()
        return assignment

    def delete(self, assignment: Assignment, db: Session) -> None:
        db.delete(assignment)
        db.flush()

    def delete_by_student(self, student_id: UUID, db: Session) -> None:
        db.execute(delete(Assignment).where(Assignment.student_id == student_id))
