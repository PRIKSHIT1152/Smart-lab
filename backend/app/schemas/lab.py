import re
from datetime import datetime

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    field_validator
)


class LabCreate(BaseModel):

    lab_name: str = Field(min_length=2, max_length=150)
    owner_name: str = Field(min_length=2, max_length=120)
    phone: str = Field(min_length=10, max_length=20)
    email: str | None = Field(default=None, max_length=150)
    address: str | None = Field(default=None, max_length=1000)

    admin_full_name: str = Field(min_length=2, max_length=120)
    admin_username: str = Field(min_length=4, max_length=80)
    admin_password: str = Field(min_length=12, max_length=128)

    @field_validator(
        "lab_name",
        "owner_name",
        "admin_full_name"
    )
    @classmethod
    def clean_text(cls, value):
        value = value.strip()
        if len(value) < 2:
            raise ValueError("At least 2 characters required")
        return value

    @field_validator("phone")
    @classmethod
    def validate_phone(cls, value):
        value = re.sub(r"[\s-]", "", value.strip())

        if not re.fullmatch(r"\+?\d{10,15}", value):
            raise ValueError("Enter a valid phone number")

        return value

    @field_validator("admin_username")
    @classmethod
    def validate_username(cls, value):
        value = value.strip().lower()

        if not re.fullmatch(r"[a-z0-9_.-]{4,80}", value):
            raise ValueError(
                "Username may contain letters, numbers, dot, dash and underscore"
            )

        return value

    @field_validator("admin_password")
    @classmethod
    def validate_password(cls, value):
        if value != value.strip():
            raise ValueError("Password cannot start or end with spaces")

        if not any(char.isalpha() for char in value):
            raise ValueError("Password must contain a letter")

        if not any(char.isdigit() for char in value):
            raise ValueError("Password must contain a number")

        return value


class LabUpdate(BaseModel):

    lab_name: str | None = Field(default=None, min_length=2, max_length=150)
    owner_name: str | None = Field(default=None, min_length=2, max_length=120)
    phone: str | None = Field(default=None, min_length=10, max_length=20)
    email: str | None = Field(default=None, max_length=150)
    address: str | None = Field(default=None, max_length=1000)

    @field_validator("lab_name", "owner_name")
    @classmethod
    def clean_optional_text(cls, value):
        if value is None:
            return value

        value = value.strip()

        if len(value) < 2:
            raise ValueError("At least 2 characters required")

        return value

    @field_validator("phone")
    @classmethod
    def validate_optional_phone(cls, value):
        if value is None:
            return value

        value = re.sub(r"[\s-]", "", value.strip())

        if not re.fullmatch(r"\+?\d{10,15}", value):
            raise ValueError("Enter a valid phone number")

        return value


class LabResponse(BaseModel):

    model_config = ConfigDict(from_attributes=True)

    id: int
    lab_code: str
    name: str
    owner_name: str | None
    phone: str | None
    email: str | None
    address: str | None
    logo_path: str | None
    is_active: bool
    created_at: datetime


class LabAdminSummary(BaseModel):

    model_config = ConfigDict(from_attributes=True)

    id: int
    full_name: str
    username: str
    role: str
    lab_id: int


class LabRegistrationResponse(BaseModel):
    lab: LabResponse
    admin: LabAdminSummary


class LabDashboardStats(BaseModel):
    total_labs: int
    active_labs: int
    pending_activation: int
