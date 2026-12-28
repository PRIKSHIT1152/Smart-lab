
from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field


class BookingCreate(BaseModel):
    patient_id: int = Field(gt=0)
    test_ids: list[int] = Field(min_length=1)
    discount: Decimal = Field(default=Decimal("0.00"), ge=0)
    notes: str | None = None


class BookingItemResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    test_id: int
    test_code: str
    test_name: str
    sample_type: str
    unit_price: Decimal
    quantity: int
    line_total: Decimal


class BookingResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    booking_code: str
    patient_id: int
    booking_date: datetime
    status: str
    payment_status: str
    subtotal: Decimal
    discount: Decimal
    total_amount: Decimal
    notes: str | None
    created_by: int
    items: list[BookingItemResponse]
