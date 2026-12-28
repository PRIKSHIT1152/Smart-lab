from datetime import datetime, timezone
from decimal import Decimal

from sqlalchemy import (
    String,
    Integer,
    Boolean,
    DateTime,
    ForeignKey,
    Numeric,
    Text,
    UniqueConstraint
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class LabTest(Base):
    __tablename__ = "lab_tests"

    __table_args__ = (
        UniqueConstraint(
            "lab_id", "test_code",
            name="uq_lab_tests_lab_test_code"
        ),
    )

    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
        index=True
    )

    lab_id: Mapped[int] = mapped_column(
        ForeignKey("labs.id"),
        nullable=False,
        index=True
    )

    test_code: Mapped[str] = mapped_column(
        String(30),
        index=True,
        nullable=False
    )

    test_name: Mapped[str] = mapped_column(
        String(150),
        nullable=False,
        index=True
    )

    test_type: Mapped[str] = mapped_column(
        String(20),
        nullable=False
    )

    category: Mapped[str] = mapped_column(
        String(80),
        nullable=False
    )

    sample_type: Mapped[str] = mapped_column(
        String(80),
        nullable=False
    )

    price: Mapped[Decimal] = mapped_column(
        Numeric(10, 2),
        nullable=False,
        default=Decimal("0.00")
    )

    description: Mapped[str | None] = mapped_column(
        Text,
        nullable=True
    )

    is_active: Mapped[bool] = mapped_column(
        Boolean,
        default=True,
        nullable=False
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False
    )

    parameters: Mapped[list["TestParameter"]] = relationship(
        back_populates="test",
        cascade="all, delete-orphan",
        order_by="TestParameter.sort_order"
    )


class TestParameter(Base):
    __tablename__ = "test_parameters"

    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
        index=True
    )

    test_id: Mapped[int] = mapped_column(
        ForeignKey("lab_tests.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )

    parameter_code: Mapped[str] = mapped_column(
        String(30),
        nullable=False
    )

    parameter_name: Mapped[str] = mapped_column(
        String(120),
        nullable=False
    )

    unit: Mapped[str | None] = mapped_column(
        String(40),
        nullable=True
    )

    reference_range: Mapped[str | None] = mapped_column(
        String(150),
        nullable=True
    )

    sort_order: Mapped[int] = mapped_column(
        Integer,
        default=0,
        nullable=False
    )

    test: Mapped["LabTest"] = relationship(
        back_populates="parameters"
    )