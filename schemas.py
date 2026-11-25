from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator


class TaskBase(BaseModel):
    title: str = Field(min_length=3, max_length=100)
    description: str | None = Field(default=None, max_length=500)
    is_important: bool
    is_urgent: bool


class TaskCreate(TaskBase):
    pass


class TaskUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=3, max_length=100)
    description: str | None = Field(default=None, max_length=500)
    is_important: bool | None = None
    is_urgent: bool | None = None
    completed: bool | None = None

    @field_validator("title", "is_important", "is_urgent", "completed")
    @classmethod
    def reject_null(cls, value: str | bool | None) -> str | bool:
        if value is None:
            raise ValueError("Передайте значение поля или пропустите его")
        return value


class TaskResponse(TaskBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    quadrant: Literal["Q1", "Q2", "Q3", "Q4"]
    completed: bool = False
    created_at: datetime
    completed_at: datetime | None = None
