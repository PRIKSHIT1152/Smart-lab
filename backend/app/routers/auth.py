from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    status
)

from fastapi.security import OAuth2PasswordRequestForm

from sqlalchemy.orm import Session

from app.database import get_db
from app.models.user import User
from app.models.lab import Lab

from app.core.security import (
    verify_password,
    create_access_token
)

from app.core.dependencies import get_current_user

from app.schemas.auth import (
    TokenResponse,
    UserResponse
)


router = APIRouter(
    prefix="/api/auth",
    tags=["Authentication"]
)


def authenticate_user(
    form_data: OAuth2PasswordRequestForm,
    db: Session,
    account_type: str
):

    user = db.query(User).filter(
        User.username == form_data.username
    ).first()

    if not user or not verify_password(
        form_data.password,
        user.password_hash
    ):
        raise HTTPException(
            status_code=401,
            detail="Incorrect username or password"
        )

    if not user.is_active:
        raise HTTPException(
            status_code=403,
            detail="This account is inactive"
        )

    if account_type == "super_admin":

        if user.role != "super_admin" or user.lab_id is not None:
            raise HTTPException(
                status_code=401,
                detail="Incorrect username or password"
            )

    elif account_type == "lab":

        if user.role == "super_admin" or user.lab_id is None:
            raise HTTPException(
                status_code=401,
                detail="Incorrect username or password"
            )

        lab = db.get(Lab, user.lab_id)

        if not lab or not lab.is_active:
            raise HTTPException(
                status_code=403,
                detail="Lab account is inactive"
            )

    else:
        raise HTTPException(
            status_code=400,
            detail="Invalid account type"
        )

    return {
        "access_token": create_access_token(user.id),
        "token_type": "bearer"
    }


# Existing Lab Login
@router.post(
    "/login",
    response_model=TokenResponse
)
def lab_login(
    form_data: OAuth2PasswordRequestForm = Depends(),
    db: Session = Depends(get_db)
):
    return authenticate_user(
        form_data,
        db,
        "lab"
    )


# Dedicated Super Admin Login
@router.post(
    "/super-admin/login",
    response_model=TokenResponse
)
def super_admin_login(
    form_data: OAuth2PasswordRequestForm = Depends(),
    db: Session = Depends(get_db)
):
    return authenticate_user(
        form_data,
        db,
        "super_admin"
    )


# Current logged-in user's profile
@router.get(
    "/me",
    response_model=UserResponse
)
def get_my_profile(
    current_user: User = Depends(get_current_user)
):
    return current_user