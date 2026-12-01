from datetime import date, datetime

from sqlalchemy import Boolean, Date, DateTime, String, Text, case, cast, false, func
from sqlalchemy.orm import Mapped, column_property, mapped_column

from models.base import Base


MOSCOW_ZONE = "Europe/Moscow"


def moscow_date(timestamp):
    return cast(func.timezone(MOSCOW_ZONE, timestamp), Date)


class Task(Base):
    __tablename__ = "tasks"

    id: Mapped[int] = mapped_column(primary_key=True)
    title: Mapped[str] = mapped_column(Text)
    description: Mapped[str | None] = mapped_column(Text)
    is_important: Mapped[bool] = mapped_column(Boolean, server_default=false())
    completed: Mapped[bool] = mapped_column(Boolean, server_default=false())
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    deadline_at: Mapped[date | None] = mapped_column(Date)

    stored_is_urgent: Mapped[bool | None] = mapped_column("is_urgent", Boolean)
    stored_quadrant: Mapped[str | None] = mapped_column("quadrant", String(2))

    days_until_deadline = column_property(
        deadline_at.column - moscow_date(func.now()), expire_on_flush=False
    )
    is_urgent = column_property(
        func.coalesce(days_until_deadline.expression <= 3, false()), expire_on_flush=False
    )
    quadrant = column_property(
        cast(
            case(
                (is_urgent.expression & is_important.column, "Q1"),
                (is_important.column, "Q2"),
                (is_urgent.expression, "Q3"),
                else_="Q4",
            ),
            String(2),
        ),
        expire_on_flush=False,
    )
