
from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field, field_validator


class TestParameterCreate(BaseModel):
    parameter_code: str = Field(min_length=1, max_length=30)
    parameter_name: str = Field(min_length=1, max_length=120)
    unit: str | None = Field(default=None, max_length=40)
    reference_range: str | None = Field(default=None, max_length=150)
    sort_order: int = Field(default=0, ge=0)


class TestParameterResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    parameter_code: str
    parameter_name: str
    unit: str | None
    reference_range: str | None
    sort_order: int


class TestCreate(BaseModel):
    test_code: str = Field(min_length=2, max_length=30)
    test_name: str = Field(min_length=2, max_length=150)
    test_type: str
    category: str = Field(min_length=2, max_length=80)
    sample_type: str = Field(min_length=2, max_length=80)
    price: Decimal = Field(ge=0, max_digits=10, decimal_places=2)
    description: str | None = Field(default=None, max_length=2000)
    parameters: list[TestParameterCreate] = Field(default_factory=list)

    @field_validator("test_type")
    @classmethod
    def validate_test_type(cls, value):
        value = value.strip().lower()
        if value not in ["individual", "profile"]:
            raise ValueError("Test type must be individual or profile")
        return value

    @field_validator("test_code")
    @classmethod
    def normalize_code(cls, value):
        return value.strip().upper()

    @field_validator("test_name", "category", "sample_type")
    @classmethod
    def normalize_text(cls, value):
        return value.strip()


class TestUpdate(BaseModel):
    test_name: str | None = Field(default=None, min_length=2, max_length=150)
    test_type: str | None = None
    category: str | None = Field(default=None, min_length=2, max_length=80)
    sample_type: str | None = Field(default=None, min_length=2, max_length=80)
    price: Decimal | None = Field(default=None, ge=0, max_digits=10, decimal_places=2)
    description: str | None = Field(default=None, max_length=2000)
    parameters: list[TestParameterCreate] | None = None

    @field_validator("test_type")
    @classmethod
    def validate_test_type(cls, value):
        if value is None:
            return value
        value = value.strip().lower()
        if value not in ["individual", "profile"]:
            raise ValueError("Test type must be individual or profile")
        return value


class TestResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    test_code: str
    test_name: str
    test_type: str
    category: str
    sample_type: str
    price: Decimal
    description: str | None
    is_active: bool
    created_at: datetime
    parameters: list[TestParameterResponse]
