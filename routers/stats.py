from fastapi import APIRouter
from sqlalchemy import func, select

from dependencies import CurrentUser, Session, scope_tasks
from models import Task
from models.task import moscow_date
from schemas import TaskDeadline, TimingStatsResponse

router = APIRouter(prefix="/stats", tags=["statistics"])


@router.get("")
async def get_tasks_stats(db: Session, user: CurrentUser) -> dict:
    by_quadrant = dict.fromkeys(("Q1", "Q2", "Q3", "Q4"), 0)
    by_status = {"completed": 0, "pending": 0}
    query = select(Task.quadrant, Task.completed, func.count()).group_by(Task.quadrant, Task.completed)
    for quadrant, completed, count in await db.execute(scope_tasks(query, user)):
        by_quadrant[quadrant] += count
        by_status["completed" if completed else "pending"] += count
    return {"total_tasks": sum(by_status.values()), "by_quadrant": by_quadrant, "by_status": by_status}


@router.get("/deadlines", response_model=list[TaskDeadline])
async def get_pending_deadlines(db: Session, user: CurrentUser):
    query = (
        select(Task)
        .where(Task.completed.is_(False), Task.deadline_at.is_not(None))
        .order_by(Task.deadline_at, Task.id)
    )
    return (await db.scalars(scope_tasks(query, user))).all()


@router.get("/timing", response_model=TimingStatsResponse)
async def get_timing_stats(db: Session, user: CurrentUser) -> TimingStatsResponse:
    completed = Task.completed.is_(True)
    pending = Task.completed.is_(False)
    finished_on = moscow_date(Task.completed_at)
    query = select(
        func.count().filter(completed, finished_on <= Task.deadline_at).label("completed_on_time"),
        func.count().filter(completed, finished_on > Task.deadline_at).label("completed_late"),
        func.count().filter(pending, Task.days_until_deadline >= 0).label("on_plan_pending"),
        func.count().filter(pending, Task.days_until_deadline < 0).label("overtime_pending"),
    ).select_from(Task)
    counters = (await db.execute(scope_tasks(query, user))).mappings().one()
    return TimingStatsResponse.model_validate(counters)
