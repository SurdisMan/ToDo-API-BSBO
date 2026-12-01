from typing import Annotated

from fastapi import Depends, HTTPException
from fastapi.security import OAuth2PasswordBearer
from jwt import InvalidTokenError
from sqlalchemy.ext.asyncio import AsyncSession

from auth_utils import decode_access_token
from database import get_async_session
from models import Task, User, UserRole

API_PREFIX = "/api/v2"
oauth2_scheme = OAuth2PasswordBearer(tokenUrl=f"{API_PREFIX}/auth/login")
Session = Annotated[AsyncSession, Depends(get_async_session)]


def invalid_credentials(detail: str = "Не удалось проверить учётные данные") -> HTTPException:
    return HTTPException(status_code=401, detail=detail, headers={"WWW-Authenticate": "Bearer"})


async def get_current_user(token: Annotated[str, Depends(oauth2_scheme)], db: Session) -> User:
    try:
        user_id = decode_access_token(token)
    except (InvalidTokenError, ValueError):
        raise invalid_credentials() from None
    user = await db.get(User, user_id)
    if user is None:
        raise invalid_credentials()
    return user


CurrentUser = Annotated[User, Depends(get_current_user)]


async def get_current_admin(current_user: CurrentUser) -> User:
    if current_user.role != UserRole.ADMIN:
        raise HTTPException(status_code=403, detail="Недостаточно прав доступа")
    return current_user


CurrentAdmin = Annotated[User, Depends(get_current_admin)]


def scope_tasks(query, user: User):
    if user.role == UserRole.ADMIN:
        return query
    return query.where(Task.user_id == user.id)
