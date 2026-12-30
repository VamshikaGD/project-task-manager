from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, ValidationInfo, field_validator


class LoginRequest(BaseModel):
    email: str
    password: str = Field(min_length=1, max_length=200)
    remember_me: bool = False

    @field_validator("email", mode="before")
    @classmethod
    def normalize_email(cls, value: str) -> str:
        value = str(value).strip().lower()
        if not value:
            raise ValueError("Email cannot be blank")
        return value


class SwitchUserRequest(LoginRequest):
    pass


class UserRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    email: str
    role: str
    is_active: bool
    department: str | None = None
    designation: str | None = None
    profile_picture: str | None = None
    created_at: datetime


class ProfileUpdate(BaseModel):
    name: str = Field(max_length=100)
    department: str | None = Field(default=None, max_length=100)
    designation: str = Field(max_length=100)

    @field_validator("name", "designation")
    @classmethod
    def trim_required_text(cls, value: str, info: ValidationInfo) -> str:
        value = value.strip()
        if not value:
            raise ValueError(f"{info.field_name.capitalize()} cannot be blank")
        return value


class PasswordChange(BaseModel):
    current_password: str = Field(min_length=1, max_length=200)
    new_password: str = Field(min_length=8, max_length=200)


class LoginResponse(BaseModel):
    user: UserRead
