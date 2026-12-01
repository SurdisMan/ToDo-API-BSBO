import asyncio
import logging
from zoneinfo import ZoneInfo

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.base import BaseTrigger
from apscheduler.triggers.cron import CronTrigger
from sqlalchemy import or_, update

from database import get_session_factory
from models import Task
from models.task import MOSCOW_ZONE

logger = logging.getLogger("uvicorn.error")


async def update_task_urgency() -> int:
    query = (
        update(Task)
        .where(
            Task.completed.is_(False),
            or_(
                Task.stored_is_urgent.is_distinct_from(Task.is_urgent),
                Task.stored_quadrant.is_distinct_from(Task.quadrant),
            ),
        )
        .values(stored_is_urgent=Task.is_urgent, stored_quadrant=Task.quadrant)
        .returning(Task.id)
    )
    async with get_session_factory().begin() as session:
        updated = len((await session.scalars(query)).all())
    logger.info("Пересчёт дедлайнов: обновлено задач — %d", updated)
    return updated


def start_scheduler(trigger: BaseTrigger | None = None) -> AsyncIOScheduler:
    timezone = ZoneInfo(MOSCOW_ZONE)
    scheduler = AsyncIOScheduler(event_loop=asyncio.get_running_loop(), timezone=timezone)
    scheduler.add_job(
        update_task_urgency,
        trigger=trigger or CronTrigger(hour=9, minute=0, timezone=timezone),
        id="update_urgency",
        max_instances=1,
        coalesce=True,
    )
    scheduler.start()
    logger.info("Следующий пересчёт дедлайнов: %s", scheduler.get_job("update_urgency").next_run_time)
    return scheduler
