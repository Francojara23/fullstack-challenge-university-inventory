from contextlib import contextmanager

import pytest
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.database import SessionLocal
from app.db.dependencies import get_db
from app.modules.students.model import Student
from tests.helpers import VALID_PASSWORD, unique_email

# FastAPI also wraps generator dependencies this way: errors are raised inside the generator.
request_session = contextmanager(get_db)


def insert_without_commit(db: Session, email: str) -> None:
    db.add(
        Student(
            first_name="Estudiante", last_name="Test", email=email, password_hash=VALID_PASSWORD
        )
    )
    db.flush()


def is_stored(email: str) -> bool:
    with SessionLocal() as session:
        return session.scalar(select(Student.id).where(Student.email == email)) is not None


def test_get_db_closes_session_without_committing(migrated_database: None) -> None:
    email = unique_email("get-db")

    with request_session() as db:
        insert_without_commit(db, email)
        assert db.in_transaction()

    assert not db.in_transaction()
    assert not is_stored(email)


def test_get_db_closes_session_and_propagates_error(migrated_database: None) -> None:
    email = unique_email("get-db")

    with pytest.raises(RuntimeError, match="request failed"), request_session() as db:
        insert_without_commit(db, email)
        raise RuntimeError("request failed")

    assert not db.in_transaction()
    assert not is_stored(email)
