from datetime import date, datetime, timezone
from typing import Literal

from pydantic import BaseModel, ConfigDict, field_validator


TaskStatus = Literal["Todo", "In Progress", "Review", "Completed"]
TaskPriority = Literal["Low", "Medium", "High"]


class TaskCreate(BaseModel):
    title: str
    description: str | None = None
    assignee_id: int | None = None
    status: TaskStatus = "Todo"
    priority: TaskPriority = "Medium"
    due_date: date | None = None

    @field_validator("title")
    @classmethod
    def validate_title(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("title cannot be blank")
        if len(value) > 150:
            raise ValueError("title cannot exceed 150 characters")
        return value


class TaskUpdate(BaseModel):
    title: str | None = None
    description: str | None = None
    assignee_id: int | None = None
    status: TaskStatus | None = None
    priority: TaskPriority | None = None
    due_date: date | None = None

    @field_validator("title")
    @classmethod
    def validate_title(cls, value: str | None) -> str | None:
        if value is None:
            raise ValueError("title cannot be null")
        value = value.strip()
        if not value:
            raise ValueError("title cannot be blank")
        if len(value) > 150:
            raise ValueError("title cannot exceed 150 characters")
        return value

    @field_validator("status", "priority", mode="before")
    @classmethod
    def reject_null_enum(cls, value: str | None) -> str:
        if value is None:
            raise ValueError("status and priority cannot be null")
        return value


class TaskMove(BaseModel):
    status: TaskStatus
    # The card to place this one in front of. Empty means the end of the column.
    before_id: int | None = None


class TaskRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    project_id: int
    assignee_id: int | None
    assignee_name: str | None
    title: str
    description: str | None
    status: TaskStatus
    priority: TaskPriority
    position: int
    due_date: date | None
    created_at: datetime
    updated_at: datetime

    @field_validator("created_at", "updated_at")
    @classmethod
    def make_timestamps_utc(cls, value: datetime) -> datetime:
        return value.replace(tzinfo=timezone.utc)


class TaskActivityRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    task_id: int
    action: str
    details: str
    created_at: datetime

    @field_validator("created_at")
    @classmethod
    def make_activity_timestamp_utc(cls, value: datetime) -> datetime:
        return value.replace(tzinfo=timezone.utc)
