from datetime import datetime, timezone

from sqlalchemy import (
    String, Integer, DateTime, ForeignKey,
    Text, Boolean, UniqueConstraint, Index
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


def utc_now():
    return datetime.now(timezone.utc)


class ReportApprover(Base):
    __tablename__ = "report_approvers"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    lab_id: Mapped[int] = mapped_column(
        ForeignKey("labs.id"), nullable=False, index=True
    )

    full_name: Mapped[str] = mapped_column(String(120), nullable=False)
    qualification: Mapped[str] = mapped_column(String(150), nullable=False)
    registration_number: Mapped[str] = mapped_column(String(100), nullable=False)

    pin_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    created_by: Mapped[int] = mapped_column(
        ForeignKey("users.id"), nullable=False
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, nullable=False
    )


class Report(Base):
    __tablename__ = "reports"

    __table_args__ = (
        UniqueConstraint(
            "lab_id", "booking_item_id",
            name="uq_reports_lab_booking_item"
        ),
        Index("ix_reports_lab_status", "lab_id", "status"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    lab_id: Mapped[int] = mapped_column(
        ForeignKey("labs.id"), nullable=False, index=True
    )
    booking_id: Mapped[int] = mapped_column(
        ForeignKey("bookings.id"), nullable=False, index=True
    )
    booking_item_id: Mapped[int] = mapped_column(
        ForeignKey("booking_items.id"), nullable=False, index=True
    )
    sample_id: Mapped[int] = mapped_column(
        ForeignKey("samples.id"), nullable=False, index=True
    )

    report_code: Mapped[str] = mapped_column(String(40), nullable=False, index=True)
    test_name: Mapped[str] = mapped_column(String(150), nullable=False)

    status: Mapped[str] = mapped_column(
        String(30), default="draft", nullable=False
    )

    result_text: Mapped[str | None] = mapped_column(Text, nullable=True)
    interpretation: Mapped[str | None] = mapped_column(Text, nullable=True)

    revision: Mapped[int] = mapped_column(Integer, default=1, nullable=False)

    created_by: Mapped[int] = mapped_column(
        ForeignKey("users.id"), nullable=False
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now,
        onupdate=utc_now, nullable=False
    )

    approved_by_approver_id: Mapped[int | None] = mapped_column(
        ForeignKey("report_approvers.id"), nullable=True
    )
    approved_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    approval_note: Mapped[str | None] = mapped_column(Text, nullable=True)

    results: Mapped[list["ReportResult"]] = relationship(
        back_populates="report",
        cascade="all, delete-orphan",
        order_by="ReportResult.sort_order"
    )

    history: Mapped[list["ReportHistory"]] = relationship(
        back_populates="report",
        cascade="all, delete-orphan",
        order_by="ReportHistory.id"
    )


class ReportResult(Base):
    __tablename__ = "report_results"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    lab_id: Mapped[int] = mapped_column(
        ForeignKey("labs.id"), nullable=False, index=True
    )
    report_id: Mapped[int] = mapped_column(
        ForeignKey("reports.id", ondelete="CASCADE"), nullable=False, index=True
    )

    test_parameter_id: Mapped[int | None] = mapped_column(
        ForeignKey("test_parameters.id"), nullable=True
    )

    parameter_code: Mapped[str | None] = mapped_column(String(30), nullable=True)
    parameter_name: Mapped[str] = mapped_column(String(120), nullable=False)
    result_value: Mapped[str] = mapped_column(Text, nullable=False)

    unit: Mapped[str | None] = mapped_column(String(40), nullable=True)
    reference_range: Mapped[str | None] = mapped_column(String(150), nullable=True)
    flag: Mapped[str | None] = mapped_column(String(30), nullable=True)
    remarks: Mapped[str | None] = mapped_column(Text, nullable=True)

    sort_order: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

    report: Mapped["Report"] = relationship(back_populates="results")


class ReportHistory(Base):
    __tablename__ = "report_history"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    lab_id: Mapped[int] = mapped_column(
        ForeignKey("labs.id"), nullable=False, index=True
    )
    report_id: Mapped[int] = mapped_column(
        ForeignKey("reports.id", ondelete="CASCADE"), nullable=False, index=True
    )

    action: Mapped[str] = mapped_column(String(50), nullable=False)
    old_status: Mapped[str | None] = mapped_column(String(30), nullable=True)
    new_status: Mapped[str | None] = mapped_column(String(30), nullable=True)

    changed_by: Mapped[int] = mapped_column(
        ForeignKey("users.id"), nullable=False
    )
    actor_name: Mapped[str] = mapped_column(String(120), nullable=False)
    details: Mapped[str | None] = mapped_column(Text, nullable=True)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, nullable=False
    )

    report: Mapped["Report"] = relationship(back_populates="history")
