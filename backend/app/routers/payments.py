from datetime import datetime, timezone
from decimal import Decimal

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.database import get_db
from app.core.dependencies import get_current_lab_user
from app.models.user import User
from app.models.booking import Booking
from app.models.payment import Payment, PaymentHistory
from app.schemas.payment import (
    PaymentCreateRequest,
    PaymentDecisionRequest,
    PaymentResponse,
    PaymentSummaryResponse,
)


router = APIRouter(
    prefix="/api/payments",
    tags=["Payment Ledger"]
)


def _booking_for_lab(db: Session, booking_id: int, lab_id: int):
    booking = db.query(Booking).filter(
        Booking.id == booking_id,
        Booking.lab_id == lab_id,
        Booking.is_active.is_(True)
    ).first()

    if not booking:
        raise HTTPException(status_code=404, detail="Booking not found.")

    return booking


def _refresh_booking_payment_status(db: Session, booking: Booking):
    accepted_total = db.query(
        func.coalesce(func.sum(Payment.amount), 0)
    ).filter(
        Payment.lab_id == booking.lab_id,
        Payment.booking_id == booking.id,
        Payment.status == "accepted"
    ).scalar()

    accepted_total = Decimal(str(accepted_total or 0))
    booking_total = Decimal(str(booking.total_amount or 0))

    if accepted_total <= 0:
        booking.payment_status = "pending"
    elif accepted_total < booking_total:
        booking.payment_status = "partial"
    else:
        booking.payment_status = "paid"

    return accepted_total


def _add_payment_history(
    db: Session,
    payment: Payment,
    current_user: User,
    action: str,
    old_status: str | None,
    new_status: str | None,
    details: str | None = None,
):
    db.add(PaymentHistory(
        lab_id=current_user.lab_id,
        payment_id=payment.id,
        action=action,
        old_status=old_status,
        new_status=new_status,
        changed_by=current_user.id,
        actor_name=current_user.full_name,
        details=details,
    ))


@router.post(
    "/bookings/{booking_id}",
    response_model=PaymentResponse,
    status_code=201
)
def create_payment(
    booking_id: int,
    payload: PaymentCreateRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_lab_user),
):
    booking = _booking_for_lab(db, booking_id, current_user.lab_id)

    received_at = payload.received_at or datetime.now(timezone.utc)

    if received_at.tzinfo is None:
        received_at = received_at.replace(tzinfo=timezone.utc)

    payment = Payment(
        lab_id=current_user.lab_id,
        booking_id=booking.id,
        amount=payload.amount,
        payment_method=payload.payment_method,
        reference_number=payload.reference_number,
        received_at=received_at,
        status="pending",
        recorded_by=current_user.id,
        notes=payload.notes,
    )

    try:
        db.add(payment)
        db.flush()

        _add_payment_history(
            db=db,
            payment=payment,
            current_user=current_user,
            action="payment_recorded",
            old_status=None,
            new_status="pending",
            details=f"Payment entry recorded. Amount: {payload.amount}; Method: {payload.payment_method}.",
        )

        db.commit()
        db.refresh(payment)
        return payment

    except Exception:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail="Payment entry could not be saved."
        )


@router.get(
    "/bookings/{booking_id}",
    response_model=PaymentSummaryResponse
)
def get_booking_payments(
    booking_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_lab_user),
):
    booking = _booking_for_lab(db, booking_id, current_user.lab_id)

    payments = db.query(Payment).filter(
        Payment.lab_id == current_user.lab_id,
        Payment.booking_id == booking.id
    ).order_by(Payment.id.desc()).all()

    accepted_total = sum(
        (p.amount for p in payments if p.status == "accepted"),
        Decimal("0.00")
    )

    pending_total = sum(
        (p.amount for p in payments if p.status == "pending"),
        Decimal("0.00")
    )

    booking_total = Decimal(str(booking.total_amount or 0))
    balance_due = max(booking_total - accepted_total, Decimal("0.00"))

    return {
        "booking_id": booking.id,
        "booking_code": booking.booking_code,
        "booking_total": booking_total,
        "accepted_amount": accepted_total,
        "pending_amount": pending_total,
        "balance_due": balance_due,
        "payment_status": booking.payment_status,
        "payments": payments,
    }


@router.get("/", response_model=list[PaymentResponse])
def list_payments(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_lab_user),
    payment_status: str | None = None,
    skip: int = 0,
    limit: int = 100,
):
    query = db.query(Payment).filter(
        Payment.lab_id == current_user.lab_id
    )

    if payment_status:
        if payment_status not in {"pending", "accepted", "rejected"}:
            raise HTTPException(
                status_code=400,
                detail="Invalid payment status."
            )
        query = query.filter(Payment.status == payment_status)

    return query.order_by(Payment.id.desc()).offset(
        max(skip, 0)
    ).limit(min(max(limit, 1), 100)).all()


@router.post("/{payment_id}/accept", response_model=PaymentResponse)
def accept_payment(
    payment_id: int,
    payload: PaymentDecisionRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_lab_user),
):
    payment = db.query(Payment).filter(
        Payment.id == payment_id,
        Payment.lab_id == current_user.lab_id
    ).first()

    if not payment:
        raise HTTPException(status_code=404, detail="Payment not found.")

    if payment.status != "pending":
        raise HTTPException(
            status_code=409,
            detail="Only pending payments can be accepted."
        )

    booking = _booking_for_lab(db, payment.booking_id, current_user.lab_id)

    old_status = payment.status
    payment.status = "accepted"
    payment.reviewed_by = current_user.id
    payment.reviewed_at = datetime.now(timezone.utc)

    _add_payment_history(
        db, payment, current_user,
        "payment_accepted", old_status, "accepted",
        payload.reason or "Payment accepted."
    )

    try:
        # Session autoflush is disabled; flush before calculating accepted total.
        db.flush()
        _refresh_booking_payment_status(db, booking)
        db.commit()
        db.refresh(payment)
        return payment
    except Exception:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail="Payment acceptance could not be saved."
        )


@router.post("/{payment_id}/reject", response_model=PaymentResponse)
def reject_payment(
    payment_id: int,
    payload: PaymentDecisionRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_lab_user),
):
    if not payload.reason or not payload.reason.strip():
        raise HTTPException(
            status_code=422,
            detail="A rejection reason is required."
        )

    payment = db.query(Payment).filter(
        Payment.id == payment_id,
        Payment.lab_id == current_user.lab_id
    ).first()

    if not payment:
        raise HTTPException(status_code=404, detail="Payment not found.")

    if payment.status != "pending":
        raise HTTPException(
            status_code=409,
            detail="Only pending payments can be rejected."
        )

    booking = _booking_for_lab(db, payment.booking_id, current_user.lab_id)

    old_status = payment.status
    payment.status = "rejected"
    payment.reviewed_by = current_user.id
    payment.reviewed_at = datetime.now(timezone.utc)
    payment.rejection_reason = payload.reason.strip()

    _add_payment_history(
        db, payment, current_user,
        "payment_rejected", old_status, "rejected",
        payload.reason.strip()
    )

    try:
        _refresh_booking_payment_status(db, booking)
        db.commit()
        db.refresh(payment)
        return payment
    except Exception:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail="Payment rejection could not be saved."
        )
