from fastapi import APIRouter
from sqlalchemy import func, select

from dependencies import CurrentAdmin, Session
from models import Task, User
from schemas_auth import UserWithTaskCount

router = APIRouter(prefix="/admin", tags=["administration"])


@router.get("/users", response_model=list[UserWithTaskCount])
async def list_users(db: Session, admin: CurrentAdmin):
    query = (
        select(User.id, User.nickname, User.email, User.role, func.count(Task.id).label("task_count"))
        .outerjoin(Task, Task.user_id == User.id)
        .group_by(User.id)
        .order_by(User.id)
    )
    return (await db.execute(query)).mappings().all()
