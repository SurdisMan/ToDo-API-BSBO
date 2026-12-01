from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, computed_field, field_validator


class TaskBase(BaseModel):
    title: str = Field(min_length=3, max_length=100)
    description: str | None = Field(default=None, max_length=500)
    is_important: bool


class TaskCreate(TaskBase):
    model_config = ConfigDict(extra="forbid")

    deadline_at: date | None = Field(default=None, description="Плановая дата в формате YYYY-MM-DD")


class TaskUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    title: str | None = Field(default=None, min_length=3, max_length=100)
    description: str | None = Field(default=None, max_length=500)
    is_important: bool | None = None
    completed: bool | None = None
    deadline_at: date | None = None

    @field_validator("title", "is_important", "completed")
    @classmethod
    def reject_null(cls, value: str | bool | None) -> str | bool:
        if value is None:
            raise ValueError("Передайте значение поля или пропустите его")
        return value


class TaskResponse(TaskBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int | None
    is_urgent: bool
    quadrant: Literal["Q1", "Q2", "Q3", "Q4"]
    completed: bool
    created_at: datetime
    completed_at: datetime | None
    deadline_at: date | None
    days_until_deadline: int | None


    @computed_field
    @property
    def status_message(self) -> str:
        if self.completed:
            return "Задача завершена"
        if self.days_until_deadline is None:
            return "Дедлайн не указан"
        if self.days_until_deadline < 0:
            return "Задача просрочена"
        if self.days_until_deadline == 0:
            return "Дедлайн сегодня"
        return "До дедлайна есть время"


class TaskDeadline(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    title: str
    description: str | None
    created_at: datetime
    deadline_at: date
    days_until_deadline: int


class TimingStatsResponse(BaseModel):
    completed_on_time: int
    completed_late: int
    on_plan_pending: int
    overtime_pending: int
