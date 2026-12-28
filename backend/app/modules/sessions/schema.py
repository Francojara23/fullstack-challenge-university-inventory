from datetime import datetime
from typing import Annotated, Self
from uuid import UUID

from pydantic import (
    AfterValidator,
    AwareDatetime,
    BaseModel,
    ConfigDict,
    Field,
    StringConstraints,
    field_validator,
    model_validator,
)


def reject_null_character(value: str) -> str:
    if "\x00" in value:
        raise ValueError("Name cannot contain null characters")
    return value


SessionName = Annotated[
    str,
    StringConstraints(strip_whitespace=True, min_length=2, max_length=100),
    AfterValidator(reject_null_character),
]

Capacity = Annotated[int, Field(strict=True, gt=0, le=1000)]


class SessionCreate(BaseModel):
    name: SessionName
    start_datetime: AwareDatetime
    end_datetime: AwareDatetime
    capacity: Capacity

    @model_validator(mode="after")
    def validate_dates(self) -> Self:
        if self.end_datetime <= self.start_datetime:
            raise ValueError("End date must be after start date")
        return self


class SessionUpdate(BaseModel):
    name: SessionName | None = None
    start_datetime: AwareDatetime | None = None
    end_datetime: AwareDatetime | None = None
    capacity: Capacity | None = None

    @field_validator("name", "start_datetime", "end_datetime", "capacity", mode="before")
    @classmethod
    def reject_null(cls, value: object) -> object:
        if value is None:
            raise ValueError("Field cannot be null")
        return value


class SessionResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    name: str
    start_datetime: datetime
    end_datetime: datetime
    capacity: int = Field(strict=True, gt=0)
    available_capacity: int
    is_active: bool
    created_at: datetime
    updated_at: datetime
