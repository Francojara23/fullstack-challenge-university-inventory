import pytest
from pydantic import ValidationError

from app.modules.sessions.schema import SessionCreate
from tests.helpers import invalid_fields, session_payload


@pytest.mark.parametrize("capacity", [0, 1001, "10", 10.0])
def test_out_of_range_or_non_integer_capacity_is_rejected(capacity: object) -> None:
    assert invalid_fields(SessionCreate, session_payload(capacity=capacity)) == {"capacity"}


@pytest.mark.parametrize("capacity", [1, 1000])
def test_capacity_at_the_limits_is_accepted(capacity: int) -> None:
    session = SessionCreate.model_validate(session_payload(capacity=capacity))

    assert session.capacity == capacity


@pytest.mark.parametrize(
    "end_datetime",
    [
        pytest.param("2024-04-16T08:00:00Z", id="equal_to_start"),
        pytest.param("2024-04-16T07:59:00Z", id="before_start"),
    ],
)
def test_end_not_after_start_is_rejected(end_datetime: str) -> None:
    payload = session_payload(start_datetime="2024-04-16T08:00:00Z", end_datetime=end_datetime)

    with pytest.raises(ValidationError, match="must be after start date"):
        SessionCreate.model_validate(payload)
