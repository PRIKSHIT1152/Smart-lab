from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class ReportListResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    report_code: str
    booking_id: int
    booking_code: str
    patient_name: str
    test_name: str
    sample_id: int
    sample_code: str
    status: str
    revision: int
    payment_status: str
    created_at: datetime
    updated_at: datetime


class ReportResultUpdate(BaseModel):
    result_id: int = Field(gt=0)
    result_value: str
    flag: str | None = None
    remarks: str | None = None


class ReportResultsSaveRequest(BaseModel):
    results: list[ReportResultUpdate] = Field(default_factory=list)
    result_text: str | None = None
    interpretation: str | None = None


class ReportResultResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    parameter_code: str
    parameter_name: str
    result_value: str
    unit: str | None
    reference_range: str | None
    flag: str | None
    remarks: str | None
    sort_order: int


class ReportResultsSaveResponse(BaseModel):
    report_id: int
    report_code: str
    status: str
    result_text: str | None
    interpretation: str | None
    results: list[ReportResultResponse]

class ReportSubmitReviewResponse(BaseModel):
    report_id: int
    report_code: str
    status: str
    message: str


class ReportApproverCreateRequest(BaseModel):
    full_name: str = Field(min_length=2, max_length=120)
    qualification: str = Field(min_length=2, max_length=150)
    registration_number: str = Field(min_length=2, max_length=100)
    pin: str = Field(pattern=r"^\d{6}$")


class ReportApproverResponse(BaseModel):
    id: int
    full_name: str
    qualification: str
    registration_number: str
    is_active: bool


class ReportApprovalRequest(BaseModel):
    approver_id: int = Field(gt=0)
    pin: str = Field(pattern=r"^\d{6}$")
    approval_note: str | None = Field(default=None, max_length=1000)
