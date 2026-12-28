from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.modules.students.model import Student


class StudentRepository:
    def create(self, student: Student, db: Session) -> Student:
        db.add(student)
        db.flush()
        return student

    def get_by_id(self, student_id: UUID, db: Session) -> Student | None:
        statement = select(Student).where(Student.id == student_id, Student.is_active.is_(True))
        return db.scalar(statement)

    def lock_by_id(self, student_id: UUID, db: Session) -> Student | None:
        statement = (
            select(Student)
            .where(Student.id == student_id, Student.is_active.is_(True))
            .with_for_update()
            .execution_options(populate_existing=True)
        )
        return db.scalar(statement)

    def get_by_email(self, email: str, db: Session) -> Student | None:
        statement = select(Student).where(Student.email == email, Student.is_active.is_(True))
        return db.scalar(statement)

    def update(self, student: Student, db: Session) -> Student:
        db.flush()
        return student

    def delete(self, student: Student, db: Session) -> Student:
        student.is_active = False
        db.flush()
        return student
