from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app import services
from app.auth import create_access_token, hash_password, verify_password
from app.db import get_db
from app.models import User
from app.schemas import AuthUserDetail, SigninRequest, SignupRequest, TokenResponse

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/signup", response_model=AuthUserDetail, status_code=201)
def signup(signup_data: SignupRequest, db: Session = Depends(get_db)):
    """Register a new member with a password."""
    existing_user = db.query(User).filter(User.user_id == signup_data.user_id).first()
    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"User with ID {signup_data.user_id} already exists",
        )

    existing_email = db.query(User).filter(User.email == signup_data.email).first()
    if existing_email:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"User with email {signup_data.email} already exists",
        )

    user = User(
        user_id=signup_data.user_id,
        email=signup_data.email,
        full_name=signup_data.full_name,
        phone=signup_data.phone,
        hashed_password=hash_password(signup_data.password),
        is_active=True,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


@router.post("/signin", response_model=TokenResponse)
def signin(signin_data: SigninRequest, db: Session = Depends(get_db)):
    """Authenticate a member and receive a JWT token."""
    user = db.query(User).filter(User.user_id == signin_data.user_id).first()
    if not user or not user.hashed_password or not verify_password(
        signin_data.password, user.hashed_password
    ):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid user ID or password",
        )
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="User account is inactive",
        )
    return TokenResponse(access_token=create_access_token(user.user_id), user_id=user.user_id)
