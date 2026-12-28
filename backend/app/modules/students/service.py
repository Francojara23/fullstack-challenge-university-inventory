from uuid import UUID

from psycopg.errors import UniqueViolation
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.security import hash_password
from app.modules.assignments.repository import AssignmentRepository
from app.modules.sessions.repository import SessionRepository
from app.modules.students.exceptions import EmailAlreadyExistsError
from app.modules.students.model import Student
from app.modules.students.repository import StudentRepository
from app.modules.students.schema import StudentCreate, StudentResponse, StudentUpdate


class StudentService:
    def create_student(self, student: StudentCreate, db: Session) -> StudentResponse:
        new_student = Student(
            first_name=student.first_name,
            last_name=student.last_name,
            email=student.email,
            password_hash=hash_password(student.password),
        )

        repository = StudentRepository()
        try:
            saved_student = repository.create(new_student, db)
            db.commit()
        except IntegrityError as exc:
            db.rollback()
            if isinstance(exc.orig, UniqueViolation):
                raise EmailAlreadyExistsError from exc
            raise
        except Exception:
            db.rollback()
            raise

        return StudentResponse.model_validate(saved_student)

    def get_student_by_id(self, student_id: UUID, db: Session) -> StudentResponse | None:
        repository = StudentRepository()
        student = repository.get_by_id(student_id, db)
        if student is None:
            return None
        return StudentResponse.model_validate(student)

    def update_student(
        self, student_id: UUID, update: StudentUpdate, db: Session
    ) -> StudentResponse | None:

        repository = StudentRepository()
        student = repository.get_by_id(student_id, db)

        if student is None:
            return None

        changes = update.model_dump(exclude_unset=True)

        for field, value in changes.items():
            setattr(student, field, value)

        try:
            updated_student = repository.update(student, db)
            db.commit()
        except IntegrityError as exc:
            db.rollback()
            if isinstance(exc.orig, UniqueViolation):
                raise EmailAlreadyExistsError from exc
            raise
        except Exception:
            db.rollback()
            raise

        return StudentResponse.model_validate(updated_student)

    def delete(self, student_id: UUID, db: Session) -> StudentResponse | None:
        """Soft delete. Removes the student's enrollments and frees their place in each session."""
        repository = StudentRepository()
        assignment_repository = AssignmentRepository()
        student = repository.lock_by_id(student_id, db)

        if student is None:
            return None

        try:
            session_ids = assignment_repository.get_session_ids(student_id, db)
            for class_session in SessionRepository().lock_by_ids(session_ids, db):
                class_session.available_capacity += 1
            assignment_repository.delete_by_student(student_id, db)
            deleted_student = repository.delete(student, db)
            db.commit()
        except Exception:
            db.rollback()
            raise

        return StudentResponse.model_validate(deleted_student)
