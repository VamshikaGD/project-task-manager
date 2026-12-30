from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, ValidationInfo, field_validator


class EmployeeCreate(BaseModel):
    name: str
    email: str
    password: str = Field(min_length=1, max_length=200)
    department: str | None = Field(default=None, max_length=100)
    designation: str = Field(max_length=100)
    role: Literal["admin", "employee"] = "employee"

    @field_validator("name")
    @classmethod
    def validate_name(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("name cannot be blank")
        if len(value) > 100:
            raise ValueError("name cannot exceed 100 characters")
        return value

    @field_validator("designation")
    @classmethod
    def validate_designation(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Designation cannot be blank")
        return value

    @field_validator("email", mode="before")
    @classmethod
    def normalize_email(cls, value: str) -> str:
        value = str(value).strip().lower()
        if not value:
            raise ValueError("Email cannot be blank")
        return value


class EmployeeRead(BaseModel):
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


class EmployeeUpdate(BaseModel):
    name: str | None = Field(default=None, max_length=100)
    email: str | None = None
    role: str | None = None
    is_active: bool | None = None
    department: str | None = Field(default=None, max_length=100)
    designation: str | None = Field(default=None, max_length=100)
    password: str | None = Field(default=None, min_length=1, max_length=200)

    # Both can be left out of an update, but not emptied.
    @field_validator("name", "designation")
    @classmethod
    def reject_empty_text(cls, value: str | None, info: ValidationInfo) -> str:
        value = (value or "").strip()
        if not value:
            raise ValueError(f"{info.field_name.capitalize()} cannot be blank")
        return value

    @field_validator("role")
    @classmethod
    def validate_role(cls, value: str | None) -> str | None:
        if value is not None and value not in {"admin", "employee"}:
            raise ValueError("Role must be admin or employee")
        return value

    @field_validator("email", mode="before")
    @classmethod
    def normalize_email(cls, value: str | None) -> str | None:
        if value is None:
            return None
        value = str(value).strip().lower()
        if not value:
            raise ValueError("Email cannot be blank")
        return value
