import secrets

from pydantic import BaseModel, Field
from sqlalchemy import text

from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    Query,
    status
)

from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError

from app.database import get_db
from app.models.lab import Lab
from app.models.user import User

from app.core.security import hash_password
from app.core.dependencies import get_current_super_admin

from app.schemas.lab import (
    LabCreate,
    LabUpdate,
    LabResponse,
    LabAdminSummary,
    LabRegistrationResponse,
    LabDashboardStats
)


router = APIRouter(
    prefix="/api/super-admin",
    tags=["Super Admin Management"]
)


# Dashboard statistics
@router.get(
    "/dashboard",
    response_model=LabDashboardStats
)
def dashboard_stats(
    db: Session = Depends(get_db),
    current_admin: User = Depends(get_current_super_admin)
):

    total = db.query(Lab).count()

    active = db.query(Lab).filter(
        Lab.is_active.is_(True)
    ).count()

    pending = db.query(Lab).filter(
        Lab.is_active.is_(False)
    ).count()

    return {
        "total_labs": total,
        "active_labs": active,
        "pending_activation": pending
    }


# Register a new laboratory
@router.post(
    "/labs",
    response_model=LabRegistrationResponse,
    status_code=status.HTTP_201_CREATED
)
def register_lab(
    data: LabCreate,
    db: Session = Depends(get_db),
    current_admin: User = Depends(get_current_super_admin)
):

    existing_user = db.query(User).filter(
        User.username == data.admin_username
    ).first()

    if existing_user:
        raise HTTPException(
            status_code=409,
            detail="This username is already registered"
        )

    lab = Lab(
        lab_code=f"LAB-{secrets.token_hex(5).upper()}",
        name=data.lab_name,
        owner_name=data.owner_name,
        phone=data.phone,
        email=data.email,
        address=data.address,

        # Keep new Labs inactive until tenant isolation is verified.
        is_active=False
    )

    try:
        db.add(lab)
        db.flush()

        lab_admin = User(
            full_name=data.admin_full_name,
            username=data.admin_username,
            password_hash=hash_password(data.admin_password),
            role="lab_admin",
            lab_id=lab.id,
            is_active=False
        )

        db.add(lab_admin)
        db.commit()

        db.refresh(lab)
        db.refresh(lab_admin)

        return {
            "lab": lab,
            "admin": lab_admin
        }

    except IntegrityError:
        db.rollback()

        raise HTTPException(
            status_code=409,
            detail="Could not register lab. Check the username and try again."
        )

    except Exception:
        db.rollback()

        raise HTTPException(
            status_code=500,
            detail="Lab registration failed"
        )


# Approve a pending laboratory
@router.post(
    "/labs/{lab_id}/approve",
    response_model=LabResponse
)
def approve_lab(
    lab_id: int,
    db: Session = Depends(get_db),
    current_admin: User = Depends(get_current_super_admin)
):
    lab = db.query(Lab).filter(Lab.id == lab_id).first()

    if not lab:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Laboratory not found."
        )

    if lab.is_active:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Laboratory is already active."
        )

    lab_admins = db.query(User).filter(
        User.lab_id == lab_id,
        User.role == "lab_admin"
    ).all()

    if not lab_admins:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="No Lab Admin account found for this laboratory."
        )

    try:
        lab.is_active = True

        for admin in lab_admins:
            admin.is_active = True

        db.commit()
        db.refresh(lab)
        return lab

    except Exception:
        db.rollback()
        raise


# List all laboratories
@router.get(
    "/labs",
    response_model=list[LabResponse]
)
def list_labs(
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=50, ge=1, le=100),
    db: Session = Depends(get_db),
    current_admin: User = Depends(get_current_super_admin)
):

    return (
        db.query(Lab)
        .order_by(Lab.id.desc())
        .offset(skip)
        .limit(limit)
        .all()
    )


# View one laboratory
@router.get(
    "/labs/{lab_id}",
    response_model=LabResponse
)
def get_lab(
    lab_id: int,
    db: Session = Depends(get_db),
    current_admin: User = Depends(get_current_super_admin)
):

    lab = db.get(Lab, lab_id)

    if not lab:
        raise HTTPException(
            status_code=404,
            detail="Lab not found"
        )

    return lab


# Update laboratory profile
@router.put(
    "/labs/{lab_id}",
    response_model=LabResponse
)
def update_lab(
    lab_id: int,
    data: LabUpdate,
    db: Session = Depends(get_db),
    current_admin: User = Depends(get_current_super_admin)
):

    lab = db.get(Lab, lab_id)

    if not lab:
        raise HTTPException(
            status_code=404,
            detail="Lab not found"
        )

    updates = data.model_dump(exclude_unset=True)

    field_mapping = {
        "lab_name": "name",
        "owner_name": "owner_name",
        "phone": "phone",
        "email": "email",
        "address": "address"
    }

    for input_field, value in updates.items():
        setattr(lab, field_mapping[input_field], value)

    db.commit()
    db.refresh(lab)

    return lab


# Password reset request schema
class AdminPasswordReset(BaseModel):
    new_password: str = Field(min_length=12, max_length=128)


# Reset a Lab Admin password
@router.post("/labs/{lab_id}/admins/{admin_id}/reset-password")
def reset_lab_admin_password(
    lab_id: int,
    admin_id: int,
    data: AdminPasswordReset,
    db: Session = Depends(get_db),
    current_admin: User = Depends(get_current_super_admin)
):
    lab = db.get(Lab, lab_id)
    if not lab:
        raise HTTPException(status_code=404, detail="Laboratory not found.")

    admin = db.query(User).filter(
        User.id == admin_id,
        User.lab_id == lab_id,
        User.role == "lab_admin"
    ).first()

    if not admin:
        raise HTTPException(
            status_code=404,
            detail="Lab Admin account not found for this laboratory."
        )

    try:
        admin.password_hash = hash_password(data.new_password)
        db.commit()
        return {
            "message": "Lab Admin password reset successfully.",
            "username": admin.username
        }
    except Exception:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail="Password reset failed."
        )


# Deactivate a laboratory without deleting its data
@router.post("/labs/{lab_id}/deactivate", response_model=LabResponse)
def deactivate_lab(
    lab_id: int,
    db: Session = Depends(get_db),
    current_admin: User = Depends(get_current_super_admin)
):
    if lab_id == 1:
        raise HTTPException(
            status_code=403,
            detail="The primary Smart Lab cannot be deactivated."
        )

    lab = db.get(Lab, lab_id)
    if not lab:
        raise HTTPException(status_code=404, detail="Laboratory not found.")

    if not lab.is_active:
        raise HTTPException(
            status_code=409,
            detail="Laboratory is already inactive."
        )

    try:
        lab.is_active = False
        db.commit()
        db.refresh(lab)
        return lab
    except Exception:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail="Could not deactivate laboratory."
        )


# Permanently delete a laboratory only when it has no operational records
@router.delete("/labs/{lab_id}")
def delete_empty_lab(
    lab_id: int,
    db: Session = Depends(get_db),
    current_admin: User = Depends(get_current_super_admin)
):
    if lab_id in (1, 3):
        raise HTTPException(
            status_code=403,
            detail="This protected laboratory cannot be deleted."
        )

    lab = db.get(Lab, lab_id)
    if not lab:
        raise HTTPException(status_code=404, detail="Laboratory not found.")

    checks = {
        "patients": "SELECT COUNT(*) FROM patients WHERE lab_id = :lab_id",
        "lab tests": "SELECT COUNT(*) FROM lab_tests WHERE lab_id = :lab_id",
        "bookings": "SELECT COUNT(*) FROM bookings WHERE lab_id = :lab_id",
        "booking items": "SELECT COUNT(*) FROM booking_items WHERE lab_id = :lab_id",
        "samples": "SELECT COUNT(*) FROM samples WHERE lab_id = :lab_id",
        "sample items": "SELECT COUNT(*) FROM sample_items WHERE lab_id = :lab_id",
        "sample history": "SELECT COUNT(*) FROM sample_status_history WHERE lab_id = :lab_id"
    }

    record_counts = {}
    for label, query in checks.items():
        record_counts[label] = db.execute(
            text(query), {"lab_id": lab_id}
        ).scalar_one()

    blocked_records = {
        label: count
        for label, count in record_counts.items()
        if count > 0
    }

    if blocked_records:
        raise HTTPException(
            status_code=409,
            detail={
                "message": "This laboratory has operational records and cannot be permanently deleted. Deactivate it instead.",
                "records": blocked_records
            }
        )

    try:
        # Remove only this laboratory's admin accounts.
        db.query(User).filter(User.lab_id == lab_id).delete(
            synchronize_session=False
        )
        db.delete(lab)
        db.commit()

        return {
            "message": "Empty laboratory deleted successfully.",
            "lab_id": lab_id
        }

    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="Deletion blocked by related database records."
        )
    except Exception:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail="Laboratory deletion failed."
        )


# List Lab Admin accounts for a laboratory
@router.get("/labs/{lab_id}/admins")
def list_lab_admins(
    lab_id: int,
    db: Session = Depends(get_db),
    current_admin: User = Depends(get_current_super_admin)
):
    lab = db.get(Lab, lab_id)

    if not lab:
        raise HTTPException(
            status_code=404,
            detail="Laboratory not found."
        )

    admins = db.query(User).filter(
        User.lab_id == lab_id,
        User.role == "lab_admin"
    ).order_by(User.id.asc()).all()

    return [
        {
            "id": admin.id,
            "full_name": admin.full_name,
            "username": admin.username,
            "is_active": admin.is_active
        }
        for admin in admins
    ]
