from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.auth import (
    CurrentFinisherId,
    authenticate,
    create_access_token,
    get_current_user,
)
from app.db import get_session
from app.models import User

router = APIRouter(prefix="/auth", tags=["auth"])


class LoginRequest(BaseModel):
    email: str
    password: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"


@router.post("/login")
def login(
    body: LoginRequest, session: Annotated[Session, Depends(get_session)]
) -> TokenResponse:
    user = authenticate(session, body.email, body.password)
    if user is None:
        # One message for unknown email and wrong password alike.
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return TokenResponse(access_token=create_access_token(user.user_id))


class MeResponse(BaseModel):
    email: str
    finisher_id: str


@router.get("/me")
def me(
    user: Annotated[User, Depends(get_current_user)],
    finisher_id: CurrentFinisherId,
) -> MeResponse:
    return MeResponse(email=user.email, finisher_id=finisher_id)
