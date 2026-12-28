import pytest
from pydantic import BaseModel

from app.modules.students.schema import StudentCreate, StudentUpdate
from tests.helpers import invalid_fields, student_payload

# Create and update define their validations separately.
both_schemas = pytest.mark.parametrize("schema", [StudentCreate, StudentUpdate])


@pytest.mark.parametrize(
    "password",
    [
        pytest.param("clave12", id="under_8_characters"),
        pytest.param("solamenteletras", id="without_numbers"),
        pytest.param("1234567890", id="without_letters"),
    ],
)
def test_password_that_breaks_the_rules_is_rejected(password: str) -> None:
    assert invalid_fields(StudentCreate, student_payload(password=password)) == {"password"}


@both_schemas
def test_names_and_email_are_normalized(schema: type[BaseModel]) -> None:
    payload = student_payload(
        first_name="  Ana ", last_name=" Pérez  ", email="Ana.Perez@Example.COM"
    )

    student = schema.model_validate(payload)

    assert student.model_dump(include={"first_name", "last_name", "email"}) == {
        "first_name": "Ana",
        "last_name": "Pérez",
        "email": "ana.perez@example.com",
    }
