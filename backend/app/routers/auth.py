from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import User
from app.rate_limit import login_limiter, signup_limiter
from app.schemas import LoginRequest, SignupRequest, TokenResponse, UserResponse
from app.security import (
    DUMMY_HASH,
    CurrentUser,
    create_access_token,
    hash_password,
    verify_password,
)

router = APIRouter(prefix="/auth", tags=["auth"])

WHOLE_SITE = "whole site"  # the one key that all signups are counted under


@router.post(
    "/signup", status_code=status.HTTP_201_CREATED, response_model=UserResponse
)
def signup(data: SignupRequest, db: Annotated[Session, Depends(get_db)]) -> User:
    signup_limiter.hit(WHOLE_SITE)
    try:
        user = User(
            email=data.email,
            password_hash=hash_password(data.password.get_secret_value()),
        )
        db.add(user)
        # The unique rule decides, so two signups at once can't both succeed.
        db.commit()
    except Exception as error:
        signup_limiter.undo(WHOLE_SITE)  # only accounts really created count
        if isinstance(error, IntegrityError):
            raise HTTPException(
                status.HTTP_409_CONFLICT, detail="Email is already registered"
            ) from None
        raise
    return user


@router.post("/login")
def login(
    data: LoginRequest, db: Annotated[Session, Depends(get_db)]
) -> TokenResponse:
    # Unknown emails are counted too, so the limit doesn't reveal who has an
    # account. While blocked, even the right password is refused.
    login_limiter.hit(data.email)

    user = db.scalar(select(User).where(User.email == data.email))
    password_hash = user.password_hash if user else DUMMY_HASH
    try:
        password_ok = verify_password(data.password.get_secret_value(), password_hash)
    except HTTPException:
        login_limiter.undo(data.email)  # too busy, so the password wasn't checked
        raise

    if user is None or not password_ok:
        raise HTTPException(
            status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    login_limiter.reset(data.email)
    return TokenResponse(access_token=create_access_token(user.id))


@router.get("/me", response_model=UserResponse)
def me(user: CurrentUser) -> User:
    return user
