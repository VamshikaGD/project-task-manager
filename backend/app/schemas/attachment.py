from datetime import datetime, timezone

from pydantic import BaseModel, ConfigDict, field_validator


class AttachmentRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    task_id: int | None
    task_title: str | None
    name: str
    content_type: str
    size: int
    uploader_id: int
    uploader_name: str
    created_at: datetime

    @field_validator("created_at")
    @classmethod
    def make_timestamp_utc(cls, value: datetime) -> datetime:
        return value.replace(tzinfo=timezone.utc)
