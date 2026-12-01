from datetime import datetime, timezone
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from database import get_async_session
from models import Task
from models.task import moscow_date
from schemas import TaskCreate, TaskResponse, TaskUpdate

router = APIRouter(prefix="/tasks", tags=["tasks"])
Session = Annotated[AsyncSession, Depends(get_async_session)]


async def find_task(db: AsyncSession, task_id: int, *, for_update: bool = False) -> Task:
    task = await db.get(Task, task_id, with_for_update=for_update)
    if task is None:
        raise HTTPException(status_code=404, detail="Задача не найдена")
    return task


@router.get("", response_model=list[TaskResponse])
async def get_all_tasks(db: Session):
    return (await db.scalars(select(Task).order_by(Task.id))).all()


@router.get("/quadrant/{quadrant}", response_model=list[TaskResponse])
async def get_tasks_by_quadrant(quadrant: str, db: Session):
    if quadrant not in {"Q1", "Q2", "Q3", "Q4"}:
        raise HTTPException(status_code=400, detail="Неверный квадрант. Используйте Q1, Q2, Q3, Q4")
    query = select(Task).where(Task.quadrant == quadrant).order_by(Task.id)
    return (await db.scalars(query)).all()


@router.get("/search", response_model=list[TaskResponse])
async def search_tasks(q: Annotated[str, Query(min_length=2)], db: Session):
    keyword = q.strip()
    if len(keyword) < 2:
        raise HTTPException(status_code=400, detail="Запрос должен содержать минимум 2 символа")
    query = select(Task).where(
        or_(
            Task.title.icontains(keyword, autoescape=True),
            Task.description.icontains(keyword, autoescape=True),
        )
    ).order_by(Task.id)
    tasks = (await db.scalars(query)).all()
    if not tasks:
        raise HTTPException(status_code=404, detail="По данному запросу ничего не найдено")
    return tasks


@router.get("/status/{status}", response_model=list[TaskResponse])
async def get_tasks_by_status(status: str, db: Session):
    if status not in {"completed", "pending"}:
        raise HTTPException(status_code=404, detail="Недопустимый статус. Используйте completed или pending")
    query = select(Task).where(Task.completed.is_(status == "completed")).order_by(Task.id)
    return (await db.scalars(query)).all()


@router.get("/today", response_model=list[TaskResponse])
async def get_tasks_due_today(db: Session):
    query = select(Task).where(Task.deadline_at == moscow_date(func.now())).order_by(Task.id)
    return (await db.scalars(query)).all()


async def save_task(db: AsyncSession, task: Task) -> None:
    await db.flush()
    await db.refresh(task)
    task.stored_is_urgent = task.is_urgent
    task.stored_quadrant = task.quadrant
    await db.commit()


@router.get("/{task_id}", response_model=TaskResponse)
async def get_task_by_id(task_id: int, db: Session) -> Task:
    return await find_task(db, task_id)


@router.post("", response_model=TaskResponse, status_code=status.HTTP_201_CREATED)
async def create_task(task: TaskCreate, db: Session) -> Task:
    new_task = Task(**task.model_dump())
    db.add(new_task)
    await save_task(db, new_task)
    return new_task


@router.put("/{task_id}", response_model=TaskResponse)
async def update_task(task_id: int, task_update: TaskUpdate, db: Session) -> Task:
    task = await find_task(db, task_id, for_update=True)
    updates = task_update.model_dump(exclude_unset=True)
    if "completed" in updates and updates["completed"] != task.completed:
        task.completed_at = datetime.now(timezone.utc) if updates["completed"] else None
    for field, value in updates.items():
        setattr(task, field, value)
    await save_task(db, task)
    return task


@router.patch("/{task_id}/complete", response_model=TaskResponse)
async def complete_task(task_id: int, db: Session) -> Task:
    task = await find_task(db, task_id, for_update=True)
    if not task.completed:
        task.completed = True
        task.completed_at = datetime.now(timezone.utc)
        await save_task(db, task)
    return task


@router.delete("/{task_id}")
async def delete_task(task_id: int, db: Session) -> dict:
    task = await find_task(db, task_id, for_update=True)
    deleted = {"message": "Задача успешно удалена", "id": task.id, "title": task.title}
    await db.delete(task)
    await db.commit()
    return deleted
