from datetime import datetime, timezone

from pydantic import BaseModel, ConfigDict, field_validator

from app.schemas.task import TaskRead


class ProjectCreate(BaseModel):
    name: str
    description: str | None = None

    @field_validator("name")
    @classmethod
    def validate_name(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("name cannot be blank")
        if len(value) > 100:
            raise ValueError("name cannot exceed 100 characters")
        return value


class ProjectUpdate(BaseModel):
    name: str | None = None
    description: str | None = None

    @field_validator("name")
    @classmethod
    def validate_name(cls, value: str | None) -> str | None:
        if value is None:
            return None
        value = value.strip()
        if not value:
            raise ValueError("name cannot be blank")
        if len(value) > 100:
            raise ValueError("name cannot exceed 100 characters")
        return value


class ProjectRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    description: str | None
    created_at: datetime

    @field_validator("created_at")
    @classmethod
    def make_created_at_utc(cls, value: datetime) -> datetime:
        return value.replace(tzinfo=timezone.utc)


class ProjectDetail(ProjectRead):
    tasks: list[TaskRead]
