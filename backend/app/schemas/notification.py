from datetime import datetime, timezone

from pydantic import BaseModel, ConfigDict, field_validator


class NotificationRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    message: str
    link: str
    read_at: datetime | None
    created_at: datetime

    @field_validator("read_at", "created_at")
    @classmethod
    def make_timestamps_utc(cls, value: datetime | None) -> datetime | None:
        return value.replace(tzinfo=timezone.utc) if value else None


class UnreadCount(BaseModel):
    unread: int
