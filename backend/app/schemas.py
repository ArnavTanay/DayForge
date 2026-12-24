import uuid
from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

Priority = Literal["Normal", "High", "Low"]
Status = Literal["To do", "Doing"]
Repeat = Literal["Never", "Daily", "Weekly"]
# The frontend sends "" for "no date", never null
OptionalDate = date | Literal[""]


# Field names match the frontend. goal, project and area are titles ("" = none).
class TaskCreate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    title: str = Field(min_length=1, max_length=200)
    about: str = Field(default="", max_length=10000)
    steps: str = Field(default="", max_length=10000)
    priority: Priority = "Normal"
    status: Status = "To do"
    due: OptionalDate = ""
    repeat: Repeat = "Never"
    tags: str = Field(default="", max_length=500)
    goal: str = Field(default="", max_length=200)
    project: str = Field(default="", max_length=200)
    area: str = Field(default="", max_length=200)
    done: OptionalDate = ""
    estimated_minutes: int | None = Field(default=None, ge=5, le=480)


# Send only the fields that change
class TaskUpdate(TaskCreate):
    title: str = Field(default="", min_length=1, max_length=200)


class TaskResponse(BaseModel):
    id: int
    title: str
    about: str
    steps: str
    priority: str
    status: str
    due: str
    repeat: str
    tags: str
    goal: str
    project: str
    area: str
    done: str
    estimated_minutes: int | None
    planned_start: datetime | None


class HabitCreate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    title: str = Field(min_length=1, max_length=200)
    routine: str = Field(default="", max_length=100)
    area: str = Field(default="", max_length=200)


class HabitUpdate(HabitCreate):
    title: str = Field(default="", min_length=1, max_length=200)


class HabitResponse(BaseModel):
    id: int
    title: str
    routine: str
    area: str
    log: list[str]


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
