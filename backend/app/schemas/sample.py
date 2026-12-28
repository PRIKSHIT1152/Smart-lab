from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field


class SampleItemResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    booking_item_id: int
    status: str
    notes: str | None = None


class SampleHistoryResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    previous_status: str | None = None
    new_status: str
    changed_by: int
    changed_at: datetime
    reason: str | None = None


class SampleResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    booking_id: int
    sample_code: str
    barcode: str | None = None
    sample_type: str
    container_type: str | None = None
    collected_at: datetime | None = None
    collected_by: int | None = None
    received_at: datetime | None = None
    received_by: int | None = None
    status: str
    rejection_reason: str | None = None
    recollected_from_sample_id: int | None = None
    notes: str | None = None
    created_by: int
    created_at: datetime
    items: list[SampleItemResponse] = Field(default_factory=list)
    status_history: list[SampleHistoryResponse] = Field(default_factory=list)


class SampleStatusUpdate(BaseModel):
    reason: str | None = Field(default=None, max_length=500)


class SampleReject(BaseModel):
    reason: str = Field(min_length=3, max_length=500)


class SampleRecollect(BaseModel):
    container_type: str | None = Field(default=None, max_length=80)
    notes: str | None = Field(default=None, max_length=1000)
