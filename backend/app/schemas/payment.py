from datetime import datetime
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class PaymentCreateRequest(BaseModel):
    amount: Decimal = Field(gt=0, max_digits=10, decimal_places=2)
    payment_method: Literal[
        "cash", "upi", "card", "bank_transfer", "cheque", "other"
    ]
    reference_number: str | None = Field(default=None, max_length=150)
    received_at: datetime | None = None
    notes: str | None = Field(default=None, max_length=1000)


class PaymentDecisionRequest(BaseModel):
    reason: str | None = Field(default=None, max_length=1000)


class PaymentResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    booking_id: int
    amount: Decimal
    payment_method: str
    reference_number: str | None
    received_at: datetime
    status: str
    recorded_by: int
    reviewed_by: int | None
    reviewed_at: datetime | None
    rejection_reason: str | None
    notes: str | None
    created_at: datetime


class PaymentSummaryResponse(BaseModel):
    booking_id: int
    booking_code: str
    booking_total: Decimal
    accepted_amount: Decimal
    pending_amount: Decimal
    balance_due: Decimal
    payment_status: str
    payments: list[PaymentResponse]
