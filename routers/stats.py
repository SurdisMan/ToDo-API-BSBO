from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from database import get_async_session
from models import Task
from schemas import TaskDeadline

router = APIRouter(prefix="/stats", tags=["statistics"])
Session = Annotated[AsyncSession, Depends(get_async_session)]


@router.get("")
async def get_tasks_stats(db: Session) -> dict:
    by_quadrant = dict.fromkeys(("Q1", "Q2", "Q3", "Q4"), 0)
    by_status = {"completed": 0, "pending": 0}
    query = select(Task.quadrant, Task.completed, func.count()).group_by(Task.quadrant, Task.completed)
    for quadrant, completed, count in await db.execute(query):
        by_quadrant[quadrant] += count
        by_status["completed" if completed else "pending"] += count
    return {"total_tasks": sum(by_status.values()), "by_quadrant": by_quadrant, "by_status": by_status}


@router.get("/deadlines", response_model=list[TaskDeadline])
async def get_pending_deadlines(db: Session):
    query = (
        select(Task)
        .where(Task.completed.is_(False), Task.deadline_at.is_not(None))
        .order_by(Task.deadline_at, Task.id)
    )
    return (await db.scalars(query)).all()
