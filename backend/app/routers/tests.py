
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from sqlalchemy import or_

from app.database import get_db
from app.models.test import LabTest, TestParameter
from app.schemas.test import TestCreate, TestUpdate, TestResponse
from app.core.dependencies import get_current_lab_user


router = APIRouter(
    prefix="/api/tests",
    tags=["Test Master"]
)


@router.post("/", response_model=TestResponse, status_code=201)
def create_test(
    data: TestCreate,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_lab_user)
):
    existing = db.query(LabTest).filter(
        LabTest.lab_id == current_user.lab_id,
        LabTest.test_code == data.test_code
    ).first()

    if existing:
        raise HTTPException(
            status_code=409,
            detail="Test code already exists in this lab"
        )

    if data.test_type == "individual" and len(data.parameters) > 1:
        raise HTTPException(
            status_code=400,
            detail="Individual test can have at most one parameter"
        )

    test = LabTest(
        lab_id=current_user.lab_id,
        test_code=data.test_code,
        test_name=data.test_name,
        test_type=data.test_type,
        category=data.category,
        sample_type=data.sample_type,
        price=data.price,
        description=data.description,
        parameters=[
            TestParameter(**parameter.model_dump())
            for parameter in data.parameters
        ]
    )

    try:
        db.add(test)
        db.commit()
        db.refresh(test)
        return test

    except Exception:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail="Unable to save test"
        )


@router.get("/", response_model=list[TestResponse])
def list_tests(
    q: str | None = Query(default=None, max_length=150),
    test_type: str | None = Query(default=None),
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=100, ge=1, le=200),
    db: Session = Depends(get_db),
    current_user=Depends(get_current_lab_user)
):
    query = db.query(LabTest).filter(
        LabTest.lab_id == current_user.lab_id,
        LabTest.is_active.is_(True)
    )

    if q:
        search = f"%{q.strip()}%"
        query = query.filter(
            or_(
                LabTest.test_code.ilike(search),
                LabTest.test_name.ilike(search),
                LabTest.category.ilike(search)
            )
        )

    if test_type:
        if test_type not in ["individual", "profile"]:
            raise HTTPException(status_code=400, detail="Invalid test type")

        query = query.filter(LabTest.test_type == test_type)

    return (
        query.order_by(LabTest.test_name.asc())
        .offset(skip)
        .limit(limit)
        .all()
    )


@router.get("/{test_id}", response_model=TestResponse)
def get_test(
    test_id: int,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_lab_user)
):
    test = db.query(LabTest).filter(
        LabTest.id == test_id,
        LabTest.lab_id == current_user.lab_id,
        LabTest.is_active.is_(True)
    ).first()

    if not test:
        raise HTTPException(status_code=404, detail="Test not found")

    return test


@router.put("/{test_id}", response_model=TestResponse)
def update_test(
    test_id: int,
    data: TestUpdate,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_lab_user)
):
    test = db.query(LabTest).filter(
        LabTest.id == test_id,
        LabTest.lab_id == current_user.lab_id,
        LabTest.is_active.is_(True)
    ).first()

    if not test:
        raise HTTPException(status_code=404, detail="Test not found")

    updates = data.model_dump(exclude_unset=True)
    new_parameters = updates.pop("parameters", None)

    new_type = updates.get("test_type", test.test_type)

    if new_type == "individual" and new_parameters is not None and len(new_parameters) > 1:
        raise HTTPException(
            status_code=400,
            detail="Individual test can have at most one parameter"
        )

    for key, value in updates.items():
        setattr(test, key, value)

    if new_parameters is not None:
        test.parameters.clear()

        for parameter in new_parameters:
            test.parameters.append(TestParameter(**parameter))

    try:
        db.commit()
        db.refresh(test)
        return test

    except Exception:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail="Unable to update test"
        )


@router.delete("/{test_id}")
def deactivate_test(
    test_id: int,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_lab_user)
):
    test = db.query(LabTest).filter(
        LabTest.id == test_id,
        LabTest.lab_id == current_user.lab_id,
        LabTest.is_active.is_(True)
    ).first()

    if not test:
        raise HTTPException(status_code=404, detail="Test not found")

    test.is_active = False
    db.commit()

    return {"message": "Test deactivated successfully"}
