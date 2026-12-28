
import re
import secrets

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from sqlalchemy import or_

from app.database import get_db
from app.models.patient import Patient
from app.schemas.patient import PatientCreate, PatientUpdate, PatientResponse
from app.core.dependencies import get_current_lab_user


router = APIRouter(
    prefix="/api/patients",
    tags=["Patient Management"]
)


def generate_patient_code():
    return f"SL-{secrets.token_hex(4).upper()}"


def validate_mobile(mobile: str):
    if not re.fullmatch(r"\d{10,15}", mobile):
        raise HTTPException(
            status_code=400,
            detail="Mobile number must contain 10 to 15 digits"
        )


@router.post("/", response_model=PatientResponse, status_code=201)
def create_patient(
    data: PatientCreate,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_lab_user)
):
    validate_mobile(data.mobile)

    if data.gender and data.gender not in ["Male", "Female", "Other"]:
        raise HTTPException(status_code=400, detail="Invalid gender")

    patient = Patient(
        lab_id=current_user.lab_id,
        patient_code=generate_patient_code(),
        full_name=data.full_name.strip(),
        mobile=data.mobile,
        age=data.age,
        gender=data.gender,
        address=data.address
    )

    db.add(patient)
    db.commit()
    db.refresh(patient)

    return patient


@router.get("/", response_model=list[PatientResponse])
def list_patients(
    q: str | None = Query(default=None, max_length=150),
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=50, ge=1, le=100),
    db: Session = Depends(get_db),
    current_user=Depends(get_current_lab_user)
):
    query = db.query(Patient).filter(
        Patient.lab_id == current_user.lab_id,
        Patient.is_active.is_(True)
    )

    if q:
        search = f"%{q.strip()}%"
        query = query.filter(
            or_(
                Patient.patient_code.ilike(search),
                Patient.full_name.ilike(search),
                Patient.mobile.ilike(search)
            )
        )

    return (
        query.order_by(Patient.id.desc())
        .offset(skip)
        .limit(limit)
        .all()
    )


@router.get("/{patient_id}", response_model=PatientResponse)
def get_patient(
    patient_id: int,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_lab_user)
):
    patient = db.query(Patient).filter(
        Patient.id == patient_id,
        Patient.lab_id == current_user.lab_id,
        Patient.is_active.is_(True)
    ).first()

    if not patient:
        raise HTTPException(status_code=404, detail="Patient not found")

    return patient


@router.put("/{patient_id}", response_model=PatientResponse)
def update_patient(
    patient_id: int,
    data: PatientUpdate,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_lab_user)
):
    patient = db.query(Patient).filter(
        Patient.id == patient_id,
        Patient.lab_id == current_user.lab_id,
        Patient.is_active.is_(True)
    ).first()

    if not patient:
        raise HTTPException(status_code=404, detail="Patient not found")

    updates = data.model_dump(exclude_unset=True)

    if "mobile" in updates and updates["mobile"] is not None:
        validate_mobile(updates["mobile"])

    if "gender" in updates and updates["gender"] not in [None, "Male", "Female", "Other"]:
        raise HTTPException(status_code=400, detail="Invalid gender")

    if "full_name" in updates and updates["full_name"] is not None:
        updates["full_name"] = updates["full_name"].strip()

    for key, value in updates.items():
        setattr(patient, key, value)

    db.commit()
    db.refresh(patient)

    return patient


@router.delete("/{patient_id}")
def deactivate_patient(
    patient_id: int,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_lab_user)
):
    patient = db.query(Patient).filter(
        Patient.id == patient_id,
        Patient.lab_id == current_user.lab_id,
        Patient.is_active.is_(True)
    ).first()

    if not patient:
        raise HTTPException(status_code=404, detail="Patient not found")

    patient.is_active = False
    db.commit()

    return {"message": "Patient deactivated successfully"}
