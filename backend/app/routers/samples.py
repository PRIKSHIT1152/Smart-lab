from datetime import datetime, timezone
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.database import get_db
from app.core.dependencies import get_current_lab_user
from app.models.user import User
from app.models.booking import Booking
from app.models.sample import Sample, SampleItem, SampleStatusHistory
from app.schemas.sample import (
    SampleResponse,
    SampleReject,
    SampleStatusUpdate,
    SampleRecollect,
)

router = APIRouter(
    prefix="/api/samples",
    tags=["Sample Collection"],
)


def _sample_code():
    return f"SMP-{uuid4().hex[:10].upper()}"


def _get_sample(db: Session, sample_id: int, lab_id: int):
    statement = (
        select(Sample)
        .where(
            Sample.id == sample_id,
            Sample.lab_id == lab_id,
        )
        .options(
            selectinload(Sample.items),
            selectinload(Sample.status_history),
        )
    )

    sample = db.execute(statement).scalar_one_or_none()

    if sample is None:
        raise HTTPException(status_code=404, detail="Sample not found.")

    return sample


def _change_status(
    db: Session,
    sample: Sample,
    user: User,
    new_status: str,
    reason: str | None = None,
):
    previous_status = sample.status
    sample.status = new_status

    if new_status == "rejected":
        sample.rejection_reason = reason

    for item in sample.items:
        item.status = new_status

    db.add(
        SampleStatusHistory(
            lab_id=user.lab_id,
            sample_id=sample.id,
            previous_status=previous_status,
            new_status=new_status,
            changed_by=user.id,
            reason=reason,
        )
    )

    db.commit()

    return _get_sample(db, sample.id, user.lab_id)


@router.post(
    "/from-booking/{booking_id}",
    response_model=list[SampleResponse],
)
def create_samples_from_booking(
    booking_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_lab_user),
):
    booking_statement = (
        select(Booking)
        .where(
            Booking.id == booking_id,
            Booking.lab_id == current_user.lab_id,
            Booking.is_active == True,
        )
        .options(selectinload(Booking.items))
    )

    booking = db.execute(
        booking_statement
    ).scalar_one_or_none()

    if booking is None:
        raise HTTPException(status_code=404, detail="Booking not found.")

    if not booking.items:
        raise HTTPException(
            status_code=400,
            detail="This booking has no test items.",
        )

    assigned_statement = (
        select(SampleItem.booking_item_id)
        .join(Sample, Sample.id == SampleItem.sample_id)
        .where(
            Sample.lab_id == current_user.lab_id,
            Sample.booking_id == booking.id,
            Sample.status.notin_(["rejected", "cancelled"]),
        )
    )

    assigned_ids = set(
        db.execute(assigned_statement).scalars().all()
    )

    remaining_items = [
        item for item in booking.items
        if item.id not in assigned_ids
    ]

    if not remaining_items:
        raise HTTPException(
            status_code=409,
            detail="All booking items already have active samples.",
        )

    grouped_items = {}

    for item in remaining_items:
        sample_type = (item.sample_type or "").strip()

        if not sample_type:
            raise HTTPException(
                status_code=400,
                detail=f"Sample type missing for booking item {item.id}.",
            )

        key = sample_type.casefold()

        if key not in grouped_items:
            grouped_items[key] = {
                "sample_type": sample_type,
                "items": [],
            }

        grouped_items[key]["items"].append(item)

    created_samples = []

    for group in grouped_items.values():
        code = _sample_code()

        sample = Sample(
            lab_id=current_user.lab_id,
            booking_id=booking.id,
            sample_code=code,
            barcode=code,
            sample_type=group["sample_type"],
            status="pending_collection",
            created_by=current_user.id,
        )

        db.add(sample)
        db.flush()

        for booking_item in group["items"]:
            db.add(
                SampleItem(
                    lab_id=current_user.lab_id,
                    sample_id=sample.id,
                    booking_item_id=booking_item.id,
                    status="pending_collection",
                )
            )

        db.add(
            SampleStatusHistory(
                lab_id=current_user.lab_id,
                sample_id=sample.id,
                previous_status=None,
                new_status="pending_collection",
                changed_by=current_user.id,
                reason="Sample created from booking",
            )
        )

        created_samples.append(sample.id)

    db.commit()

    return [
        _get_sample(db, sample_id, current_user.lab_id)
        for sample_id in created_samples
    ]


@router.get("/", response_model=list[SampleResponse])
def list_samples(
    sample_status: str | None = Query(default=None, max_length=30),
    booking_id: int | None = Query(default=None, ge=1),
    limit: int = Query(default=100, ge=1, le=500),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_lab_user),
):
    statement = (
        select(Sample)
        .where(Sample.lab_id == current_user.lab_id)
        .options(
            selectinload(Sample.items),
            selectinload(Sample.status_history),
        )
        .order_by(Sample.id.desc())
        .limit(limit)
    )

    if sample_status:
        statement = statement.where(Sample.status == sample_status)

    if booking_id:
        statement = statement.where(Sample.booking_id == booking_id)

    return db.execute(statement).scalars().all()


@router.get("/{sample_id}", response_model=SampleResponse)
def get_sample_details(
    sample_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_lab_user),
):
    return _get_sample(db, sample_id, current_user.lab_id)


@router.post("/{sample_id}/collect", response_model=SampleResponse)
def collect_sample(
    sample_id: int,
    payload: SampleStatusUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_lab_user),
):
    sample = _get_sample(db, sample_id, current_user.lab_id)

    if sample.status != "pending_collection":
        raise HTTPException(
            status_code=409,
            detail="Only pending samples can be collected.",
        )

    sample.collected_at = datetime.now(timezone.utc)
    sample.collected_by = current_user.id

    return _change_status(
        db,
        sample,
        current_user,
        "collected",
        payload.reason or "Sample collected",
    )


@router.post("/{sample_id}/receive", response_model=SampleResponse)
def receive_sample(
    sample_id: int,
    payload: SampleStatusUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_lab_user),
):
    sample = _get_sample(db, sample_id, current_user.lab_id)

    if sample.status != "collected":
        raise HTTPException(
            status_code=409,
            detail="Only collected samples can be received.",
        )

    sample.received_at = datetime.now(timezone.utc)
    sample.received_by = current_user.id

    return _change_status(
        db,
        sample,
        current_user,
        "received",
        payload.reason or "Sample received in laboratory",
    )


@router.post("/{sample_id}/reject", response_model=SampleResponse)
def reject_sample(
    sample_id: int,
    payload: SampleReject,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_lab_user),
):
    sample = _get_sample(db, sample_id, current_user.lab_id)

    if sample.status not in [
        "pending_collection",
        "collected",
        "received",
    ]:
        raise HTTPException(
            status_code=409,
            detail="This sample cannot be rejected in its current status.",
        )

    return _change_status(
        db,
        sample,
        current_user,
        "rejected",
        payload.reason,
    )


@router.post("/{sample_id}/recollect", response_model=SampleResponse)
def recollect_sample(
    sample_id: int,
    payload: SampleRecollect,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_lab_user),
):
    old_sample = _get_sample(
        db,
        sample_id,
        current_user.lab_id,
    )

    if old_sample.status != "rejected":
        raise HTTPException(
            status_code=409,
            detail="Only rejected samples can be recollected.",
        )

    if not old_sample.items:
        raise HTTPException(
            status_code=400,
            detail="No booking items found for this sample.",
        )

    code = _sample_code()

    new_sample = Sample(
        lab_id=current_user.lab_id,
        booking_id=old_sample.booking_id,
        sample_code=code,
        barcode=code,
        sample_type=old_sample.sample_type,
        container_type=payload.container_type or old_sample.container_type,
        status="pending_collection",
        recollected_from_sample_id=old_sample.id,
        notes=payload.notes,
        created_by=current_user.id,
    )

    db.add(new_sample)
    db.flush()

    for old_item in old_sample.items:
        db.add(
            SampleItem(
                lab_id=current_user.lab_id,
                sample_id=new_sample.id,
                booking_item_id=old_item.booking_item_id,
                status="pending_collection",
            )
        )

    db.add(
        SampleStatusHistory(
            lab_id=current_user.lab_id,
            sample_id=new_sample.id,
            previous_status=None,
            new_status="pending_collection",
            changed_by=current_user.id,
            reason=f"Recollected after rejection of sample {old_sample.sample_code}",
        )
    )

    new_sample_id = new_sample.id
    db.commit()

    return _get_sample(
        db,
        new_sample_id,
        current_user.lab_id,
    )
