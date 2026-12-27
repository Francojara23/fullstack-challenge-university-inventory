from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.modules.students.enums import UniversityRole
from app.modules.students.model import Student


class StudentRepository:
    def create(self, student: Student, db: Session) -> Student:
        db.add(student)
        db.flush()
        return student

    def get_by_id(self, student_id: UUID, db: Session) -> Student | None:
        statement = select(Student).where(Student.id == student_id)
        return db.scalar(statement)

    def update(self, student: Student, db: Session) -> Student:
        db.flush()
        return student

    def delete(self, student: Student, db: Session) -> Student:
        student.is_active = False
        db.flush()
        return student

    def restore(self, student: Student, db: Session) -> Student:
        student.is_active = True
        db.flush()
        return student

    def search(
        self,
        first_name: str | None,
        last_name: str | None,
        email: str | None,
        is_active: bool | None,
        role: UniversityRole | None,
        db: Session,
    ) -> list[Student]:
        statement = select(Student)

        if first_name is not None:
            statement = statement.where(Student.first_name.ilike(f"%{first_name}%"))
        if last_name is not None:
            statement = statement.where(Student.last_name.ilike(f"%{last_name}%"))
        if email is not None:
            statement = statement.where(Student.email.ilike(f"%{email}%"))
        if is_active is not None:
            statement = statement.where(Student.is_active == is_active)
        if role is not None:
            statement = statement.where(Student.role == role)
        return list(db.scalars(statement).all())
