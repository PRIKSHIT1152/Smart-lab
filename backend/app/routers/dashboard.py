from datetime import datetime, time, timedelta, timezone


from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.core.dependencies import get_current_lab_user
from app.models.patient import Patient
from app.models.booking import Booking
from app.models.sample import Sample

router = APIRouter(
    prefix="/api/dashboard",
    tags=["Dashboard"]
)


@router.get("/summary")
def dashboard_summary(
    db: Session = Depends(get_db),
    current_user=Depends(get_current_lab_user)
):
    lab_id = current_user.lab_id

    ist = timezone(timedelta(hours=5, minutes=30))
    now = datetime.now(ist)
    start_ist = datetime.combine(now.date(), time.min, tzinfo=ist)
    end_ist = start_ist + timedelta(days=1)

    start_utc = start_ist.astimezone(timezone.utc)
    end_utc = end_ist.astimezone(timezone.utc)

    total_patients = db.query(Patient).filter(
        Patient.lab_id == lab_id,
        Patient.is_active.is_(True)
    ).count()

    today_bookings = db.query(Booking).filter(
        Booking.lab_id == lab_id,
        Booking.is_active.is_(True),
        Booking.booking_date >= start_utc,
        Booking.booking_date < end_utc
    ).count()

    pending_samples = db.query(Sample).filter(
        Sample.lab_id == lab_id,
        Sample.status.in_(["pending_collection", "collected"])
    ).count()

    return {
        "total_patients": total_patients,
        "today_bookings": today_bookings,
        "pending_samples": pending_samples,
        "pending_reports": None,
        "completed_reports": None,
        "today_collection": None
    }


