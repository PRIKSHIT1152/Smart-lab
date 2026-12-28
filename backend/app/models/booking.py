
from datetime import datetime, timezone
from decimal import Decimal

from sqlalchemy import (
    String, Integer, DateTime, ForeignKey,
    Numeric, Text, Boolean, UniqueConstraint
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class Booking(Base):
    __tablename__ = "bookings"

    __table_args__ = (
        UniqueConstraint(
            "lab_id", "booking_code",
            name="uq_bookings_lab_booking_code"
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    lab_id: Mapped[int] = mapped_column(
        ForeignKey("labs.id"),
        nullable=False,
        index=True
    )
    booking_code: Mapped[str] = mapped_column(
        String(30), index=True, nullable=False
    )

    patient_id: Mapped[int] = mapped_column(
        ForeignKey("patients.id"), nullable=False, index=True
    )

    booking_date: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False
    )

    status: Mapped[str] = mapped_column(
        String(30), default="booked", nullable=False
    )

    payment_status: Mapped[str] = mapped_column(
        String(30), default="pending", nullable=False
    )

    subtotal: Mapped[Decimal] = mapped_column(
        Numeric(10, 2), default=Decimal("0.00"), nullable=False
    )

    discount: Mapped[Decimal] = mapped_column(
        Numeric(10, 2), default=Decimal("0.00"), nullable=False
    )

    total_amount: Mapped[Decimal] = mapped_column(
        Numeric(10, 2), default=Decimal("0.00"), nullable=False
    )

    notes: Mapped[str | None] = mapped_column(Text, nullable=True)

    created_by: Mapped[int] = mapped_column(
        ForeignKey("users.id"), nullable=False
    )

    is_active: Mapped[bool] = mapped_column(
        Boolean, default=True, nullable=False
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False
    )

    patient: Mapped["Patient"] = relationship()
    created_by_user: Mapped["User"] = relationship()

    items: Mapped[list["BookingItem"]] = relationship(
        back_populates="booking",
        cascade="all, delete-orphan",
        order_by="BookingItem.id"
    )


class BookingItem(Base):
    __tablename__ = "booking_items"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)

    lab_id: Mapped[int] = mapped_column(
        ForeignKey("labs.id"),
        nullable=False,
        index=True
    )

    booking_id: Mapped[int] = mapped_column(
        ForeignKey("bookings.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )

    test_id: Mapped[int] = mapped_column(
        ForeignKey("lab_tests.id"), nullable=False, index=True
    )

    # Booking-time snapshots: old bills remain unchanged
    test_code: Mapped[str] = mapped_column(String(30), nullable=False)
    test_name: Mapped[str] = mapped_column(String(150), nullable=False)
    sample_type: Mapped[str] = mapped_column(String(80), nullable=False)

    unit_price: Mapped[Decimal] = mapped_column(
        Numeric(10, 2), nullable=False
    )

    quantity: Mapped[int] = mapped_column(
        Integer, default=1, nullable=False
    )

    line_total: Mapped[Decimal] = mapped_column(
        Numeric(10, 2), nullable=False
    )

    booking: Mapped["Booking"] = relationship(back_populates="items")
    test: Mapped["LabTest"] = relationship()
