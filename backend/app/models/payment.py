from datetime import datetime, timezone
from decimal import Decimal

from sqlalchemy import (
    String, Integer, DateTime, ForeignKey,
    Numeric, Text, Index
)
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


def utc_now():
    return datetime.now(timezone.utc)


class Payment(Base):
    __tablename__ = "payments"

    __table_args__ = (
        Index("ix_payments_lab_booking", "lab_id", "booking_id"),
        Index("ix_payments_lab_status", "lab_id", "status"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)

    lab_id: Mapped[int] = mapped_column(
        ForeignKey("labs.id"), nullable=False, index=True
    )

    booking_id: Mapped[int] = mapped_column(
        ForeignKey("bookings.id"), nullable=False, index=True
    )

    amount: Mapped[Decimal] = mapped_column(
        Numeric(10, 2), nullable=False
    )

    payment_method: Mapped[str] = mapped_column(
        String(30), nullable=False
    )

    reference_number: Mapped[str | None] = mapped_column(
        String(150), nullable=True
    )

    received_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, nullable=False
    )

    status: Mapped[str] = mapped_column(
        String(20), default="pending", nullable=False
    )

    recorded_by: Mapped[int] = mapped_column(
        ForeignKey("users.id"), nullable=False
    )

    reviewed_by: Mapped[int | None] = mapped_column(
        ForeignKey("users.id"), nullable=True
    )

    reviewed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    rejection_reason: Mapped[str | None] = mapped_column(
        Text, nullable=True
    )

    notes: Mapped[str | None] = mapped_column(Text, nullable=True)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, nullable=False
    )


class PaymentHistory(Base):
    __tablename__ = "payment_history"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)

    lab_id: Mapped[int] = mapped_column(
        ForeignKey("labs.id"), nullable=False, index=True
    )

    payment_id: Mapped[int] = mapped_column(
        ForeignKey("payments.id"), nullable=False, index=True
    )

    action: Mapped[str] = mapped_column(
        String(50), nullable=False
    )

    old_status: Mapped[str | None] = mapped_column(
        String(20), nullable=True
    )

    new_status: Mapped[str | None] = mapped_column(
        String(20), nullable=True
    )

    changed_by: Mapped[int] = mapped_column(
        ForeignKey("users.id"), nullable=False
    )

    actor_name: Mapped[str] = mapped_column(
        String(120), nullable=False
    )

    details: Mapped[str | None] = mapped_column(Text, nullable=True)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, nullable=False
    )
