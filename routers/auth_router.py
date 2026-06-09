from typing import Callable

from fastapi import APIRouter, Cookie, Depends, HTTPException, Response, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from auth import (
    ACCESS_COOKIE,
    ACCESS_TOKEN_EXPIRE_MINUTES,
    REFRESH_COOKIE,
    REFRESH_TOKEN_EXPIRE_DAYS,
    create_access_token,
    create_refresh_token,
    decode_token,
    hash_password,
    verify_password,
)
from database import get_db
from i18n import get_t
from models import User

router = APIRouter(prefix="/auth", tags=["auth"])

COOKIE_SECURE = False


class RegisterIn(BaseModel):
    username: str = Field(min_length=3, max_length=50)
    password: str = Field(min_length=6)


class LoginIn(BaseModel):
    username: str
    password: str


def _set_auth_cookies(response: Response, user_id: int) -> None:
    response.set_cookie(
        key=ACCESS_COOKIE,
        value=create_access_token(user_id),
        httponly=True,
        secure=COOKIE_SECURE,
        samesite="lax",
        max_age=ACCESS_TOKEN_EXPIRE_MINUTES * 60,
    )
    response.set_cookie(
        key=REFRESH_COOKIE,
        value=create_refresh_token(user_id),
        httponly=True,
        secure=COOKIE_SECURE,
        samesite="lax",
        max_age=REFRESH_TOKEN_EXPIRE_DAYS * 24 * 60 * 60,
    )


@router.post("/register", status_code=status.HTTP_201_CREATED)
def register(body: RegisterIn, db: Session = Depends(get_db), t: Callable = Depends(get_t)):
    if db.query(User).filter(User.username == body.username).first():
        raise HTTPException(status_code=400, detail=t("username_taken"))
    user = User(username=body.username, hashed_password=hash_password(body.password))
    db.add(user)
    db.commit()
    return {"message": t("registered_successfully")}


@router.post("/login")
def login(
    body: LoginIn, response: Response, db: Session = Depends(get_db), t: Callable = Depends(get_t)
):
    user = db.query(User).filter(User.username == body.username).first()
    if not user or not verify_password(body.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail=t("invalid_credentials")
        )
    _set_auth_cookies(response, user.id)
    return {"message": t("logged_in")}


@router.post("/refresh")
def refresh(
    response: Response,
    refresh_token: str | None = Cookie(default=None),
    t: Callable = Depends(get_t),
):
    if not refresh_token:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=t("no_refresh_token"))
    user_id = decode_token(refresh_token, expected_type="refresh")
    response.set_cookie(
        key=ACCESS_COOKIE,
        value=create_access_token(user_id),
        httponly=True,
        secure=COOKIE_SECURE,
        samesite="lax",
        max_age=ACCESS_TOKEN_EXPIRE_MINUTES * 60,
    )
    return {"message": t("token_refreshed")}


@router.post("/logout")
def logout(response: Response, t: Callable = Depends(get_t)):
    response.delete_cookie(ACCESS_COOKIE)
    response.delete_cookie(REFRESH_COOKIE)
    return {"message": t("logged_out")}
