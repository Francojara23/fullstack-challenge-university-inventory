from uuid import UUID

from sqlalchemy.orm import Session

from app.modules.assignments.exceptions import (
    AlreadyEnrolledError,
    ScheduleConflictError,
    SessionFullError,
    SessionNotAvailableError,
    StudentNotActiveError,
)
from app.modules.assignments.model import Assignment
from app.modules.assignments.repository import AssignmentRepository
from app.modules.assignments.schema import AssignmentCreate, AssignmentResponse, AssignmentUpdate
from app.modules.sessions.model import ClassSession
from app.modules.sessions.repository import SessionRepository
from app.modules.students.repository import StudentRepository


class AssignmentService:
    def create_assignment(
        self, student_id: UUID, assignment: AssignmentCreate, db: Session
    ) -> AssignmentResponse:
        repository = AssignmentRepository()
        try:
            self._lock_student(student_id, db)
            SessionRepository().lock_by_ids([assignment.session_id], db)
            class_session = self._get_enrollable_session(student_id, assignment.session_id, db)

            class_session.available_capacity -= 1
            new_assignment = Assignment(student_id=student_id, session_id=class_session.id)
            saved_assignment = repository.create(new_assignment, db)
            db.commit()
        except Exception:
            db.rollback()
            raise

        return AssignmentResponse.model_validate(saved_assignment)

    def get_assignments(self, student_id: UUID, db: Session) -> list[AssignmentResponse]:
        repository = AssignmentRepository()
        return [
            AssignmentResponse.model_validate(assignment)
            for assignment in repository.get_all_by_student(student_id, db)
        ]

    def get_assignment_by_id(
        self, assignment_id: UUID, student_id: UUID, db: Session
    ) -> AssignmentResponse | None:
        repository = AssignmentRepository()
        assignment = repository.get_by_id(assignment_id, student_id, db)
        if assignment is None:
            return None
        return AssignmentResponse.model_validate(assignment)

    def update_assignment(
        self, assignment_id: UUID, student_id: UUID, update: AssignmentUpdate, db: Session
    ) -> AssignmentResponse | None:
        repository = AssignmentRepository()
        try:
            self._lock_student(student_id, db)
            assignment = repository.get_by_id(assignment_id, student_id, db)
            if assignment is None:
                db.rollback()
                return None

            locked_sessions = SessionRepository().lock_by_ids(
                [assignment.session_id, update.session_id], db
            )
            new_session = self._get_enrollable_session(
                student_id, update.session_id, db, ignored_assignment_id=assignment.id
            )

            for class_session in locked_sessions:
                if class_session.id == assignment.session_id:
                    class_session.available_capacity += 1
            new_session.available_capacity -= 1
            assignment.session_id = new_session.id
            updated_assignment = repository.update(assignment, db)
            db.commit()
        except Exception:
            db.rollback()
            raise

        return AssignmentResponse.model_validate(updated_assignment)

    def delete_assignment(self, assignment_id: UUID, student_id: UUID, db: Session) -> bool:
        repository = AssignmentRepository()
        try:
            self._lock_student(student_id, db)
            assignment = repository.get_by_id(assignment_id, student_id, db)
            if assignment is None:
                db.rollback()
                return False

            for class_session in SessionRepository().lock_by_ids([assignment.session_id], db):
                class_session.available_capacity += 1
            repository.delete(assignment, db)
            db.commit()
        except Exception:
            db.rollback()
            raise

        return True

    def _lock_student(self, student_id: UUID, db: Session) -> None:
        if StudentRepository().lock_by_id(student_id, db) is None:
            raise StudentNotActiveError

    def _get_enrollable_session(
        self,
        student_id: UUID,
        session_id: UUID,
        db: Session,
        ignored_assignment_id: UUID | None = None,
    ) -> ClassSession:
        repository = AssignmentRepository()
        class_session = SessionRepository().get_by_id(session_id, db)
        if class_session is None:
            raise SessionNotAvailableError
        if repository.is_enrolled(student_id, session_id, db):
            raise AlreadyEnrolledError
        if repository.has_schedule_conflict(student_id, class_session, db, ignored_assignment_id):
            raise ScheduleConflictError
        if class_session.available_capacity == 0:
            raise SessionFullError
        return class_session
