import pytest
from pydantic import BaseModel

from app.modules.students.schema import StudentCreate, StudentUpdate
from tests.helpers import invalid_fields, student_payload

# El alta y la actualización definen sus validaciones por separado.
both_schemas = pytest.mark.parametrize("schema", [StudentCreate, StudentUpdate])


@pytest.mark.parametrize(
    "password",
    [
        pytest.param("clave12", id="menos_de_8_caracteres"),
        pytest.param("solamenteletras", id="sin_numeros"),
        pytest.param("1234567890", id="sin_letras"),
    ],
)
def test_password_que_no_cumple_las_reglas_se_rechaza(password: str) -> None:
    assert invalid_fields(StudentCreate, student_payload(password=password)) == {"password"}


@both_schemas
def test_nombres_y_email_se_normalizan(schema: type[BaseModel]) -> None:
    payload = student_payload(
        first_name="  Ana ", last_name=" Pérez  ", email="Ana.Perez@Example.COM"
    )

    student = schema.model_validate(payload)

    assert student.model_dump(include={"first_name", "last_name", "email"}) == {
        "first_name": "Ana",
        "last_name": "Pérez",
        "email": "ana.perez@example.com",
    }
