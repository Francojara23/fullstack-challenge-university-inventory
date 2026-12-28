from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict


class AssignmentCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    session_id: UUID


class AssignmentUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    session_id: UUID


class AssignmentResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    student_id: UUID
    session_id: UUID
    created_at: datetime
    updated_at: datetime
