import jwt

from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.user import User
from app.models.lab import Lab
from app.core.security import decode_access_token


# Separate login schemes for Swagger and API authorization
lab_oauth2_scheme = OAuth2PasswordBearer(
    tokenUrl="/api/auth/login",
    scheme_name="LabLogin"
)

super_admin_oauth2_scheme = OAuth2PasswordBearer(
    tokenUrl="/api/auth/super-admin/login",
    scheme_name="SuperAdminLogin"
)


def unauthorized_error():
    return HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Invalid or expired login token",
        headers={"WWW-Authenticate": "Bearer"}
    )


def authenticate_token(token: str, db: Session) -> User:
    try:
        payload = decode_access_token(token)
        user_id = int(payload.get("sub"))

        if user_id <= 0:
            raise unauthorized_error()

    except (jwt.InvalidTokenError, TypeError, ValueError):
        raise unauthorized_error()

    user = db.get(User, user_id)

    if not user or not user.is_active:
        raise unauthorized_error()

    return user


def get_current_user(
    token: str = Depends(lab_oauth2_scheme),
    db: Session = Depends(get_db)
) -> User:

    return authenticate_token(token, db)


def get_current_super_admin(
    token: str = Depends(super_admin_oauth2_scheme),
    db: Session = Depends(get_db)
) -> User:

    user = authenticate_token(token, db)

    if user.role != "super_admin" or user.lab_id is not None:
        raise HTTPException(
            status_code=403,
            detail="Super Admin access required"
        )

    return user


def get_current_lab_user(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
) -> User:

    if current_user.role == "super_admin" or current_user.lab_id is None:
        raise HTTPException(
            status_code=403,
            detail="Lab account access required"
        )

    lab = db.get(Lab, current_user.lab_id)

    if not lab or not lab.is_active:
        raise HTTPException(
            status_code=403,
            detail="Lab account is inactive"
        )

    return current_user


def require_roles(*allowed_roles):

    def role_checker(
        current_user: User = Depends(get_current_user)
    ):

        if current_user.role not in allowed_roles:
            raise HTTPException(
                status_code=403,
                detail="You do not have permission"
            )

        return current_user

    return role_checker