from datetime import datetime
from pydantic import BaseModel, ConfigDict, Field


class PatientCreate(BaseModel):
    full_name: str = Field(min_length=2, max_length=150)
    mobile: str = Field(min_length=10, max_length=15)
    age: int | None = Field(default=None, ge=0, le=120)
    gender: str | None = None
    address: str | None = Field(default=None, max_length=500)


class PatientUpdate(BaseModel):
    full_name: str | None = Field(default=None, min_length=2, max_length=150)
    mobile: str | None = Field(default=None, min_length=10, max_length=15)
    age: int | None = Field(default=None, ge=0, le=120)
    gender: str | None = None
    address: str | None = Field(default=None, max_length=500)


class PatientResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    patient_code: str
    full_name: str
    mobile: str
    age: int | None
    gender: str | None
    address: str | None
    is_active: bool
    created_at: datetime