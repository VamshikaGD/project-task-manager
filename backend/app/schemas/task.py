from datetime import datetime, timezone

from pydantic import BaseModel, ConfigDict, field_validator


class TaskRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    project_id: int
    assignee_id: int | None
    title: str
    description: str | None
    status: str
    priority: str
    created_at: datetime
    updated_at: datetime

    @field_validator("created_at", "updated_at")
    @classmethod
    def make_timestamps_utc(cls, value: datetime) -> datetime:
        return value.replace(tzinfo=timezone.utc)
