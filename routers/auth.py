from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Response, status
from fastapi.concurrency import run_in_threadpool
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from auth_utils import DUMMY_PASSWORD_HASH, create_access_token, password_hasher
from dependencies import CurrentUser, Session, invalid_credentials
from models import User
from schemas_auth import PasswordChange, Token, UserCreate, UserResponse

router = APIRouter(prefix="/auth", tags=["authentication"])


@router.post("/register", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
async def register(data: UserCreate, db: Session) -> User:
    hashed_password = await run_in_threadpool(password_hasher.hash, data.password.get_secret_value())
    user = User(nickname=data.nickname, email=data.email.casefold(), hashed_password=hashed_password)
    db.add(user)
    try:
        await db.commit()
    except IntegrityError as error:
        if getattr(error.orig, "sqlstate", None) == "23505":
            raise HTTPException(status_code=400, detail="Email или никнейм уже занят") from None
        raise
    return user


@router.post("/login", response_model=Token)
async def login(form: Annotated[OAuth2PasswordRequestForm, Depends()], db: Session, response: Response) -> Token:
    user = await db.scalar(select(User).where(User.email == form.username.strip().casefold()))
    valid = len(form.password) <= 128 and await run_in_threadpool(
        password_hasher.verify, form.password, user.hashed_password if user else DUMMY_PASSWORD_HASH
    )
    if user is None or not valid:
        raise invalid_credentials("Неверный email или пароль")
    response.headers["Cache-Control"] = "no-store"
    return Token(access_token=create_access_token(user.id))


@router.get("/me", response_model=UserResponse)
async def get_me(user: CurrentUser) -> User:
    return user


@router.patch("/change-password", status_code=status.HTTP_204_NO_CONTENT)
async def change_password(data: PasswordChange, user: CurrentUser, db: Session) -> Response:
    locked = await db.scalar(
        select(User).where(User.id == user.id).with_for_update().execution_options(populate_existing=True)
    )
    if locked is None:
        raise invalid_credentials()
    if not await run_in_threadpool(password_hasher.verify, data.old_password.get_secret_value(), locked.hashed_password):
        raise HTTPException(status_code=400, detail="Неверный текущий пароль")
    locked.hashed_password = await run_in_threadpool(password_hasher.hash, data.new_password.get_secret_value())
    await db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
