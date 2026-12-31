from datetime import datetime, timezone
from typing import Literal

from pydantic import BaseModel, ConfigDict, field_validator


IssueSeverity = Literal["Critical", "High", "Medium", "Low"]
IssueStatus = Literal["Open", "In Progress", "Resolved", "Closed"]


class IssueCreate(BaseModel):
    title: str
    description: str | None = None
    severity: IssueSeverity = "Medium"
    task_id: int | None = None
    # Only admins can set this.
    assignee_id: int | None = None

    @field_validator("title")
    @classmethod
    def validate_title(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("title cannot be blank")
        if len(value) > 150:
            raise ValueError("title cannot exceed 150 characters")
        return value


class IssueUpdate(BaseModel):
    status: IssueStatus | None = None
    assignee_id: int | None = None

    @field_validator("status", mode="before")
    @classmethod
    def reject_null_status(cls, value: str | None) -> str:
        if value is None:
            raise ValueError("status cannot be null")
        return value


class CommentCreate(BaseModel):
    body: str

    @field_validator("body")
    @classmethod
    def validate_body(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("comment cannot be blank")
        if len(value) > 2000:
            raise ValueError("comment cannot exceed 2000 characters")
        return value


class CommentRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    author_name: str
    body: str
    created_at: datetime

    @field_validator("created_at")
    @classmethod
    def make_timestamp_utc(cls, value: datetime) -> datetime:
        return value.replace(tzinfo=timezone.utc)


class IssueActivityRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    actor_name: str
    details: str
    created_at: datetime

    @field_validator("created_at")
    @classmethod
    def make_timestamp_utc(cls, value: datetime) -> datetime:
        return value.replace(tzinfo=timezone.utc)


class IssueRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    project_id: int
    title: str
    severity: IssueSeverity
    status: IssueStatus
    reporter_id: int
    reporter_name: str
    assignee_id: int | None
    assignee_name: str | None
    created_at: datetime
    updated_at: datetime

    @field_validator("created_at", "updated_at")
    @classmethod
    def make_timestamps_utc(cls, value: datetime) -> datetime:
        return value.replace(tzinfo=timezone.utc)


class IssueDetail(IssueRead):
    description: str | None
    project_name: str
    is_archived: bool
    # False for an assignee from outside the project. The route sets it.
    is_project_member: bool = False
    task_id: int | None
    # Empty when the task belongs to someone else and the user is not an admin.
    task_title: str | None
    comments: list[CommentRead]
    activities: list[IssueActivityRead]


class MemberRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
