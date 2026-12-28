from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime
from uuid import UUID

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from app.db.database import SessionLocal
from app.modules.assignments.exceptions import SessionFullError
from app.modules.assignments.model import Assignment
from app.modules.assignments.schema import AssignmentCreate
from app.modules.assignments.service import AssignmentService
from app.modules.sessions.model import ClassSession
from app.modules.students.model import Student
from tests.helpers import bearer_headers, unique_email

NOT_AUTHENTICATED = {"detail": "Could not validate authentication"}
NOT_FOUND = {"detail": "Enrollment not found"}
SESSION_NOT_FOUND = {"detail": "Session not found"}
ALREADY_ENROLLED = {"detail": "You are already enrolled in this session"}
SCHEDULE_CONFLICT = {"detail": "The schedule overlaps with another session you are enrolled in"}
SESSION_FULL = {"detail": "The session has no available capacity"}

CreateSession = Callable[..., UUID]
Enroll = Callable[[UUID], UUID]


@pytest.fixture
def enroll(client: TestClient, auth_headers: dict[str, str]) -> Enroll:
    """Enroll the authenticated student and return the enrollment id."""

    def factory(session_id: UUID) -> UUID:
        response = client.post(
            "/assignments/", json={"session_id": str(session_id)}, headers=auth_headers
        )
        assert response.status_code == 201
        return UUID(response.json()["id"])

    return factory


def available_capacity(db_session: Session, session_id: UUID) -> int | None:
    return db_session.scalar(
        select(ClassSession.available_capacity).where(ClassSession.id == session_id)
    )


def stored_assignments(db_session: Session) -> list[tuple[UUID, UUID]]:
    """Stored (student, session) pairs."""
    rows = db_session.execute(select(Assignment.student_id, Assignment.session_id)).all()
    return [(student_id, session_id) for student_id, session_id in rows]


# --- POST /assignments/ ---


def test_enrollment_uses_token_student_and_takes_one_place(
    client: TestClient,
    db_session: Session,
    student: Student,
    auth_headers: dict[str, str],
    create_session: CreateSession,
) -> None:
    student_id = student.id
    session_id = create_session(capacity=10)

    response = client.post(
        "/assignments/", json={"session_id": str(session_id)}, headers=auth_headers
    )

    assert response.status_code == 201
    body = response.json()
    assert (body["student_id"], body["session_id"]) == (str(student_id), str(session_id))
    assert stored_assignments(db_session) == [(student_id, session_id)]
    assert available_capacity(db_session, session_id) == 9
    assert client.get("/assignments/", headers=auth_headers).json() == [body]
    assert client.get(f"/assignments/{body['id']}", headers=auth_headers).json() == body


def test_admin_cannot_enroll_students(
    client: TestClient,
    db_session: Session,
    api_key_headers: dict[str, str],
    create_session: CreateSession,
) -> None:
    body = {"session_id": str(create_session())}

    response = client.post("/assignments/", json=body, headers=api_key_headers)

    assert response.status_code == 401
    assert response.json() == NOT_AUTHENTICATED
    assert stored_assignments(db_session) == []


def test_cannot_enroll_another_student(
    client: TestClient,
    db_session: Session,
    create_student: Callable[..., Student],
    auth_headers: dict[str, str],
    create_session: CreateSession,
) -> None:
    body = {"session_id": str(create_session()), "student_id": str(create_student().id)}

    response = client.post("/assignments/", json=body, headers=auth_headers)

    assert response.status_code == 422
    assert stored_assignments(db_session) == []


@pytest.mark.parametrize(
    "unavailable",
    [
        pytest.param({"is_active": False}, id="deactivated"),
        pytest.param({"year": 2020}, id="expired"),
    ],
)
def test_unavailable_session_returns_404(
    client: TestClient,
    db_session: Session,
    auth_headers: dict[str, str],
    create_session: CreateSession,
    unavailable: dict[str, object],
) -> None:
    body = {"session_id": str(create_session(**unavailable))}

    response = client.post("/assignments/", json=body, headers=auth_headers)

    assert response.status_code == 404
    assert response.json() == SESSION_NOT_FOUND
    assert stored_assignments(db_session) == []


def test_repeated_enrollment_returns_409_and_takes_no_extra_place(
    client: TestClient,
    db_session: Session,
    auth_headers: dict[str, str],
    create_session: CreateSession,
    enroll: Enroll,
) -> None:
    session_id = create_session(capacity=10)
    enroll(session_id)

    response = client.post(
        "/assignments/", json={"session_id": str(session_id)}, headers=auth_headers
    )

    assert response.status_code == 409
    assert response.json() == ALREADY_ENROLLED
    assert available_capacity(db_session, session_id) == 9


@pytest.mark.parametrize(
    ("start_hour", "end_hour"),
    [
        pytest.param(8, 10, id="same_schedule"),
        pytest.param(9, 11, id="partial_overlap"),
        pytest.param(7, 12, id="contains_the_other"),
    ],
)
def test_overlapping_schedule_returns_409(
    client: TestClient,
    db_session: Session,
    auth_headers: dict[str, str],
    create_session: CreateSession,
    enroll: Enroll,
    start_hour: int,
    end_hour: int,
) -> None:
    enroll(create_session(8, 10))
    other_id = create_session(start_hour, end_hour, capacity=10)

    response = client.post(
        "/assignments/", json={"session_id": str(other_id)}, headers=auth_headers
    )

    assert response.status_code == 409
    assert response.json() == SCHEDULE_CONFLICT
    assert available_capacity(db_session, other_id) == 10


def test_consecutive_sessions_do_not_overlap(
    db_session: Session, create_session: CreateSession, enroll: Enroll
) -> None:
    for start_hour, end_hour in [(8, 10), (10, 12), (6, 8)]:
        enroll(create_session(start_hour, end_hour))

    assert len(stored_assignments(db_session)) == 3


def test_full_session_returns_409(
    client: TestClient,
    db_session: Session,
    create_student: Callable[..., Student],
    create_session: CreateSession,
    enroll: Enroll,
) -> None:
    session_id = create_session(capacity=1)
    enroll(session_id)

    response = client.post(
        "/assignments/",
        json={"session_id": str(session_id)},
        headers=bearer_headers(create_student().id),
    )

    assert response.status_code == 409
    assert response.json() == SESSION_FULL
    assert available_capacity(db_session, session_id) == 0
    assert len(stored_assignments(db_session)) == 1


def test_concurrent_enrollments_do_not_exceed_capacity(migrated_database: None) -> None:
    """Uses real, committed transactions, so it deletes its own data when done."""
    with SessionLocal() as db:
        class_session = ClassSession(
            name="Concurrente",
            start_datetime=datetime(2099, 4, 16, 8, tzinfo=UTC),
            end_datetime=datetime(2099, 4, 16, 10, tzinfo=UTC),
            capacity=2,
            available_capacity=2,
        )
        students = [
            Student(
                first_name="Ana", last_name="Test", email=unique_email(), password_hash="sin-uso"
            )
            for _ in range(8)
        ]
        db.add_all([class_session, *students])
        db.commit()
        session_id = class_session.id
        student_ids = [student.id for student in students]

    def try_enroll(student_id: UUID) -> bool:
        with SessionLocal() as db:
            try:
                AssignmentService().create_assignment(
                    student_id, AssignmentCreate(session_id=session_id), db
                )
            except SessionFullError:
                return False
            return True

    try:
        with ThreadPoolExecutor(max_workers=8) as executor:
            results = list(executor.map(try_enroll, student_ids))

        with SessionLocal() as db:
            enrolled = db.scalar(select(func.count()).where(Assignment.session_id == session_id))
            assert (results.count(True), enrolled) == (2, 2)
            assert available_capacity(db, session_id) == 0
    finally:
        with SessionLocal() as db:
            db.execute(delete(Assignment).where(Assignment.session_id == session_id))
            db.execute(delete(ClassSession).where(ClassSession.id == session_id))
            db.execute(delete(Student).where(Student.id.in_(student_ids)))
            db.commit()


# --- PATCH /assignments/{id} ---


def test_changing_session_moves_the_place(
    client: TestClient,
    db_session: Session,
    student: Student,
    auth_headers: dict[str, str],
    create_session: CreateSession,
    enroll: Enroll,
) -> None:
    student_id = student.id
    old_id = create_session(8, 10, capacity=10)
    # It only overlaps with the session being left, so the change is valid.
    new_id = create_session(9, 11, capacity=10)
    assignment_id = enroll(old_id)

    response = client.patch(
        f"/assignments/{assignment_id}", json={"session_id": str(new_id)}, headers=auth_headers
    )

    assert response.status_code == 200
    assert stored_assignments(db_session) == [(student_id, new_id)]
    assert available_capacity(db_session, old_id) == 10
    assert available_capacity(db_session, new_id) == 9


def test_changing_to_overlapping_session_returns_409_and_changes_nothing(
    client: TestClient,
    db_session: Session,
    student: Student,
    auth_headers: dict[str, str],
    create_session: CreateSession,
    enroll: Enroll,
) -> None:
    student_id = student.id
    morning_id, afternoon_id = create_session(8, 10), create_session(14, 16)
    conflicting_id = create_session(15, 17)
    assignment_id = enroll(morning_id)
    enroll(afternoon_id)

    response = client.patch(
        f"/assignments/{assignment_id}",
        json={"session_id": str(conflicting_id)},
        headers=auth_headers,
    )

    assert response.status_code == 409
    assert response.json() == SCHEDULE_CONFLICT
    assert set(stored_assignments(db_session)) == {
        (student_id, morning_id),
        (student_id, afternoon_id),
    }
    assert available_capacity(db_session, morning_id) == 9
    assert available_capacity(db_session, conflicting_id) == 10


# --- DELETE /assignments/{id} ---


def test_cancelling_deletes_enrollment_and_frees_the_place(
    client: TestClient,
    db_session: Session,
    auth_headers: dict[str, str],
    create_session: CreateSession,
    enroll: Enroll,
) -> None:
    session_id = create_session(capacity=10)
    assignment_id = enroll(session_id)

    response = client.delete(f"/assignments/{assignment_id}", headers=auth_headers)

    assert response.status_code == 204
    assert stored_assignments(db_session) == []
    assert available_capacity(db_session, session_id) == 10


# --- Access to another student's enrollments ---


@pytest.mark.parametrize("method", ["GET", "PATCH", "DELETE"])
def test_accessing_another_students_enrollment_returns_404_and_changes_nothing(
    client: TestClient,
    db_session: Session,
    student: Student,
    create_student: Callable[..., Student],
    create_session: CreateSession,
    enroll: Enroll,
    method: str,
) -> None:
    student_id = student.id
    session_id = create_session()
    assignment_id = enroll(session_id)
    body = {"session_id": str(create_session(14, 16))} if method == "PATCH" else None

    response = client.request(
        method,
        f"/assignments/{assignment_id}",
        json=body,
        headers=bearer_headers(create_student().id),
    )

    assert response.status_code == 404
    assert response.json() == NOT_FOUND
    assert stored_assignments(db_session) == [(student_id, session_id)]


# --- Student deactivation ---


def test_deactivating_student_deletes_enrollments_and_frees_places(
    client: TestClient,
    db_session: Session,
    student: Student,
    create_student: Callable[..., Student],
    auth_headers: dict[str, str],
    create_session: CreateSession,
    enroll: Enroll,
) -> None:
    other_student_id = create_student().id
    shared_id, own_id = create_session(8, 10, capacity=10), create_session(10, 12, capacity=10)
    enroll(shared_id)
    enroll(own_id)
    response = client.post(
        "/assignments/",
        json={"session_id": str(shared_id)},
        headers=bearer_headers(other_student_id),
    )
    assert response.status_code == 201

    response = client.delete(f"/students/{student.id}", headers=auth_headers)

    assert response.status_code == 200
    assert stored_assignments(db_session) == [(other_student_id, shared_id)]
    assert available_capacity(db_session, shared_id) == 9
    assert available_capacity(db_session, own_id) == 10
