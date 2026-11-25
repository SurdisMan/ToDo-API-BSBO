from datetime import datetime
from typing import Any

from fastapi import APIRouter, HTTPException, Response, status

from database import tasks_db
from schemas import TaskCreate, TaskResponse, TaskUpdate

router = APIRouter(prefix="/tasks", tags=["tasks"])

QUADRANTS = {
    (True, True): "Q1",
    (True, False): "Q2",
    (False, True): "Q3",
    (False, False): "Q4",
}


def find_task(task_id: int) -> dict[str, Any]:
    for task in tasks_db:
        if task["id"] == task_id:
            return task
    raise HTTPException(status_code=404, detail="Задача не найдена")


@router.get("")
async def get_all_tasks() -> dict:
    return {
        "count": len(tasks_db),
        "tasks": tasks_db
    }


@router.get("/quadrant/{quadrant}")
async def get_tasks_by_quadrant(quadrant: str) -> dict:
    if quadrant not in ["Q1", "Q2", "Q3", "Q4"]:
        raise HTTPException(
            status_code=400,
            detail="Неверный квадрант. Используйте: Q1, Q2, Q3, Q4"
        )

    filtered_tasks = [
        task for task in tasks_db
        if task["quadrant"] == quadrant
    ]

    return {
        "quadrant": quadrant,
        "count": len(filtered_tasks),
        "tasks": filtered_tasks
    }


@router.get("/status/{status}")
async def get_tasks_by_status(status: str) -> dict:
    if status not in ["completed", "pending"]:
        raise HTTPException(
            status_code=404,
            detail="Статус не найден"
        )

    is_completed = status == "completed"

    filtered_tasks = [
        task for task in tasks_db
        if task["completed"] == is_completed
    ]

    return {
        "status": status,
        "count": len(filtered_tasks),
        "tasks": filtered_tasks
    }


@router.get("/search")
async def search_tasks(q: str) -> dict:
    q = q.strip()

    if len(q) < 2:
        raise HTTPException(
            status_code=400,
            detail="Запрос должен содержать минимум 2 символа"
        )

    filtered_tasks = [
        task for task in tasks_db
        if q.lower() in task["title"].lower()
        or q.lower() in (task.get("description") or "").lower()
    ]

    if not filtered_tasks:
        raise HTTPException(
            status_code=404,
            detail="Задачи не найдены"
        )

    return {
        "query": q,
        "count": len(filtered_tasks),
        "tasks": filtered_tasks
    }


@router.get("/{task_id}", response_model=TaskResponse)
async def get_task_by_id(task_id: int) -> dict[str, Any]:
    return find_task(task_id)


@router.post("", response_model=TaskResponse, status_code=status.HTTP_201_CREATED)
async def create_task(task: TaskCreate) -> dict[str, Any]:
    new_task = {
        **task.model_dump(),
        "id": max((item["id"] for item in tasks_db), default=0) + 1,
        "quadrant": QUADRANTS[task.is_important, task.is_urgent],
        "completed": False,
        "created_at": datetime.now(),
        "completed_at": None,
    }
    tasks_db.append(new_task)
    return new_task


@router.put("/{task_id}", response_model=TaskResponse)
async def update_task(task_id: int, task_update: TaskUpdate) -> dict[str, Any]:
    task = find_task(task_id)
    updates = task_update.model_dump(exclude_unset=True)
    if "completed" in updates and updates["completed"] != task["completed"]:
        task["completed_at"] = datetime.now() if updates["completed"] else None
    task.update(updates)
    task["quadrant"] = QUADRANTS[task["is_important"], task["is_urgent"]]
    return task


@router.patch("/{task_id}/complete", response_model=TaskResponse)
async def complete_task(task_id: int) -> dict[str, Any]:
    task = find_task(task_id)
    task["completed"] = True
    task["completed_at"] = datetime.now()
    return task


@router.delete("/{task_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_task(task_id: int) -> Response:
    tasks_db.remove(find_task(task_id))
    return Response(status_code=status.HTTP_204_NO_CONTENT)
