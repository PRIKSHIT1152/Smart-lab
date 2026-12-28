
from decimal import Decimal
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session, selectinload

from app.database import get_db
from app.models.patient import Patient
from app.models.test import LabTest
from app.models.booking import Booking, BookingItem
from app.models.user import User
from app.core.dependencies import get_current_lab_user
from app.schemas.booking import BookingCreate, BookingResponse


router = APIRouter(
    prefix="/api/bookings",
    tags=["Booking & Registration"]
)


@router.post("/", response_model=BookingResponse, status_code=status.HTTP_201_CREATED)
def create_booking(
    data: BookingCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_lab_user)
):
    # Patient must belong to the logged-in lab
    patient = db.query(Patient).filter(
        Patient.id == data.patient_id,
        Patient.lab_id == current_user.lab_id,
        Patient.is_active.is_(True)
    ).first()

    if not patient:
        raise HTTPException(
            status_code=404,
            detail="Active patient not found."
        )

    # Reject duplicate test IDs
    if len(data.test_ids) != len(set(data.test_ids)):
        raise HTTPException(
            status_code=400,
            detail="Duplicate test IDs are not allowed."
        )

    # Fetch only tests belonging to this lab
    tests = db.query(LabTest).filter(
        LabTest.id.in_(data.test_ids),
        LabTest.lab_id == current_user.lab_id,
        LabTest.is_active.is_(True)
    ).all()

    if len(tests) != len(data.test_ids):
        raise HTTPException(
            status_code=400,
            detail="One or more tests are invalid or inactive."
        )

    # Preserve the order selected by the user
    tests_by_id = {test.id: test for test in tests}
    selected_tests = [tests_by_id[test_id] for test_id in data.test_ids]

    subtotal = sum(
        (Decimal(str(test.price)) for test in selected_tests),
        Decimal("0.00")
    )

    discount = data.discount.quantize(Decimal("0.01"))

    if discount > subtotal:
        raise HTTPException(
            status_code=400,
            detail="Discount cannot exceed subtotal."
        )

    total = subtotal - discount

    booking = Booking(
        lab_id=current_user.lab_id,
        booking_code=f"SLB-{uuid4().hex[:10].upper()}",
        patient_id=patient.id,
        status="booked",
        payment_status="pending",
        subtotal=subtotal,
        discount=discount,
        total_amount=total,
        notes=data.notes,
        created_by=current_user.id
    )

    try:
        db.add(booking)
        db.flush()

        for test in selected_tests:
            item = BookingItem(
                lab_id=current_user.lab_id,
                booking_id=booking.id,
                test_id=test.id,
                test_code=test.test_code,
                test_name=test.test_name,
                sample_type=test.sample_type,
                unit_price=Decimal(str(test.price)),
                quantity=1,
                line_total=Decimal(str(test.price))
            )
            db.add(item)

        db.commit()

        saved_booking = (
            db.query(Booking)
            .options(selectinload(Booking.items))
            .filter(
                Booking.id == booking.id,
                Booking.lab_id == current_user.lab_id
            )
            .first()
        )

        return saved_booking

    except Exception:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail="Booking could not be saved. Please try again."
        )


@router.get("/", response_model=list[BookingResponse])
def list_bookings(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_lab_user),
    skip: int = 0,
    limit: int = 100
):
    limit = min(max(limit, 1), 100)
    skip = max(skip, 0)

    bookings = (
        db.query(Booking)
        .options(selectinload(Booking.items))
        .filter(
            Booking.lab_id == current_user.lab_id,
            Booking.is_active.is_(True)
        )
        .order_by(Booking.id.desc())
        .offset(skip)
        .limit(limit)
        .all()
    )

    return bookings


@router.get("/{booking_id}", response_model=BookingResponse)
def get_booking(
    booking_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_lab_user)
):
    booking = (
        db.query(Booking)
        .options(selectinload(Booking.items))
        .filter(
            Booking.id == booking_id,
            Booking.lab_id == current_user.lab_id,
            Booking.is_active.is_(True)
        )
        .first()
    )

    if not booking:
        raise HTTPException(
            status_code=404,
            detail="Booking not found."
        )

    return booking
