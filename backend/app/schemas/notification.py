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


class AnnouncementCreate(BaseModel):
    message: str
    # True sends to all active users, and user_ids is ignored.
    everyone: bool = False
    user_ids: list[int] = []

    @field_validator("message")
    @classmethod
    def validate_message(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("message cannot be blank")
        if len(value) > 300:
            raise ValueError("message cannot exceed 300 characters")
        return value


class AnnouncementSent(BaseModel):
    sent: int
