import pytest
from pydantic import ValidationError

from app.modules.sessions.schema import SessionCreate
from tests.helpers import invalid_fields, session_payload


@pytest.mark.parametrize("capacity", [0, 1001, "10", 10.0])
def test_capacidad_fuera_de_rango_o_no_entera_se_rechaza(capacity: object) -> None:
    assert invalid_fields(SessionCreate, session_payload(capacity=capacity)) == {"capacity"}


@pytest.mark.parametrize("capacity", [1, 1000])
def test_capacidad_en_los_limites_se_acepta(capacity: int) -> None:
    session = SessionCreate.model_validate(session_payload(capacity=capacity))

    assert session.capacity == capacity


@pytest.mark.parametrize(
    "end_datetime",
    [
        pytest.param("2024-04-16T08:00:00Z", id="igual_al_inicio"),
        pytest.param("2024-04-16T07:59:00Z", id="anterior_al_inicio"),
    ],
)
def test_fin_que_no_es_posterior_al_inicio_se_rechaza(end_datetime: str) -> None:
    payload = session_payload(start_datetime="2024-04-16T08:00:00Z", end_datetime=end_datetime)

    with pytest.raises(ValidationError, match="posterior a la fecha de inicio"):
        SessionCreate.model_validate(payload)
