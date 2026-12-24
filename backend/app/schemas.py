import uuid
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

Category = Literal["Study", "Programming", "Career", "Project", "Personal"]


class TaskCreate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    title: str = Field(min_length=1, max_length=200)
    description: str | None = None
    priority: Literal["low", "medium", "high"] = "medium"
    category: Category = "Personal"
    due_date: datetime | None = None
    estimated_minutes: int | None = Field(default=None, ge=5, le=480)
    goal_id: int | None = None


class TaskUpdate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    title: str | None = Field(default=None, min_length=1, max_length=200)
    description: str | None = None
    priority: Literal["low", "medium", "high"] | None = None
    category: Category | None = None
    completed: bool | None = None
    due_date: datetime | None = None
    estimated_minutes: int | None = Field(default=None, ge=5, le=480)
    goal_id: int | None = None

    @field_validator("title", "priority", "category", "completed")
    @classmethod
    def not_null(cls, value):
        if value is None:
            raise ValueError("this field cannot be null")
        return value


class TaskResponse(BaseModel):
    id: int
    title: str
    description: str | None
    completed: bool | None
    priority: str
    category: str
    due_date: datetime | None
    goal_id: int | None
    estimated_minutes: int | None
    planned_start: datetime | None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class GoalCreate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    title: str = Field(min_length=1, max_length=200)
    description: str | None = None
    target_date: datetime | None = None


class GoalUpdate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    title: str | None = Field(default=None, min_length=1, max_length=200)
    description: str | None = None
    completed: bool | None = None
    target_date: datetime | None = None

    @field_validator("title", "completed")
    @classmethod
    def not_null(cls, value):
        if value is None:
            raise ValueError("this field cannot be null")
        return value


class GoalResponse(BaseModel):
    id: int
    title: str
    description: str | None
    completed: bool | None
    target_date: datetime | None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class GoalProgress(BaseModel):
    goal_id: int
    title: str
    total_tasks: int
    completed_tasks: int
    percent: float

class CurrentUser(BaseModel):
    id: uuid.UUID


class ProfileUpdate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    name: str | None = Field(default=None, max_length=100)
    yearly_goal: str | None = Field(default=None, max_length=200)
    dark: bool | None = None
    study_hours: float | None = Field(default=None, ge=0.25, le=16)
    study_start: str | None = Field(default=None, pattern=r"^([01]\d|2[0-3]):[0-5]\d$")

    @field_validator("name", "yearly_goal", "dark", "study_hours", "study_start")
    @classmethod
    def not_null(cls, value):
        if value is None:
            raise ValueError("this field cannot be null")
        return value


class ProfileResponse(BaseModel):
    name: str
    yearly_goal: str
    dark: bool
    study_hours: float
    study_start: str
