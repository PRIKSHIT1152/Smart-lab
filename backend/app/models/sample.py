from datetime import datetime, timezone

from sqlalchemy import (
    String, Integer, DateTime, ForeignKey,
    Text, UniqueConstraint, Index
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class Sample(Base):
    __tablename__ = "samples"

    __table_args__ = (
        UniqueConstraint("lab_id", "sample_code", name="uq_samples_lab_sample_code"),
        UniqueConstraint("lab_id", "barcode", name="uq_samples_lab_barcode"),
        Index("ix_samples_status", "status"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    lab_id: Mapped[int] = mapped_column(ForeignKey("labs.id"), nullable=False, index=True)
    booking_id: Mapped[int] = mapped_column(ForeignKey("bookings.id"), nullable=False, index=True)

    sample_code: Mapped[str] = mapped_column(String(40), nullable=False)
    barcode: Mapped[str | None] = mapped_column(String(100), nullable=True)
    sample_type: Mapped[str] = mapped_column(String(80), nullable=False)
    container_type: Mapped[str | None] = mapped_column(String(80), nullable=True)

    collected_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    collected_by: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True)

    received_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    received_by: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True)

    status: Mapped[str] = mapped_column(String(30), default="pending_collection", nullable=False)
    rejection_reason: Mapped[str | None] = mapped_column(Text, nullable=True)

    recollected_from_sample_id: Mapped[int | None] = mapped_column(
        ForeignKey("samples.id"), nullable=True
    )

    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_by: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False
    )

    booking: Mapped["Booking"] = relationship()

    created_by_user: Mapped["User"] = relationship(foreign_keys=[created_by])
    collected_by_user: Mapped["User | None"] = relationship(foreign_keys=[collected_by])
    received_by_user: Mapped["User | None"] = relationship(foreign_keys=[received_by])

    items: Mapped[list["SampleItem"]] = relationship(
        back_populates="sample",
        order_by="SampleItem.id"
    )

    status_history: Mapped[list["SampleStatusHistory"]] = relationship(
        back_populates="sample",
        order_by="SampleStatusHistory.id"
    )


class SampleItem(Base):
    __tablename__ = "sample_items"

    __table_args__ = (
        UniqueConstraint(
            "sample_id", "booking_item_id",
            name="uq_sample_items_sample_booking_item"
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    lab_id: Mapped[int] = mapped_column(ForeignKey("labs.id"), nullable=False, index=True)
    sample_id: Mapped[int] = mapped_column(ForeignKey("samples.id"), nullable=False, index=True)
    booking_item_id: Mapped[int] = mapped_column(
        ForeignKey("booking_items.id"), nullable=False, index=True
    )

    status: Mapped[str] = mapped_column(String(30), default="pending_collection", nullable=False)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False
    )

    sample: Mapped["Sample"] = relationship(back_populates="items")
    booking_item: Mapped["BookingItem"] = relationship()


class SampleStatusHistory(Base):
    __tablename__ = "sample_status_history"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    lab_id: Mapped[int] = mapped_column(ForeignKey("labs.id"), nullable=False, index=True)
    sample_id: Mapped[int] = mapped_column(ForeignKey("samples.id"), nullable=False, index=True)

    previous_status: Mapped[str | None] = mapped_column(String(30), nullable=True)
    new_status: Mapped[str] = mapped_column(String(30), nullable=False)

    changed_by: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False)

    changed_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False
    )

    reason: Mapped[str | None] = mapped_column(Text, nullable=True)

    sample: Mapped["Sample"] = relationship(back_populates="status_history")
    changed_by_user: Mapped["User"] = relationship()
