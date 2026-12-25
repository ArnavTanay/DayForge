import uuid
from datetime import date, datetime
from typing import Literal

from pydantic import AwareDatetime, BaseModel, ConfigDict, Field, field_validator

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


Level = Literal["Yearly", "Monthly", "Weekly"]


class GoalCreate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    title: str = Field(min_length=1, max_length=200)
    about: str = Field(default="", max_length=10000)
    steps: str = Field(default="", max_length=10000)
    level: Level = "Yearly"
    parent: str = Field(default="", max_length=200)
    area: str = Field(default="", max_length=200)
    due: OptionalDate = ""
    progress: int = Field(default=0, ge=0, le=100)


class GoalUpdate(GoalCreate):
    title: str = Field(default="", min_length=1, max_length=200)


class GoalResponse(BaseModel):
    id: int
    title: str
    about: str
    steps: str
    level: str
    parent: str
    area: str
    due: str
    progress: int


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


Day = date  # fields below are named "date", so the type needs another name
ProjectStatus = Literal["Planned", "Active", "Done"]
TIME = r"^(([01]\d|2[0-3]):[0-5]\d)?$"


class Body(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")


class ProjectCreate(Body):
    title: str = Field(min_length=1, max_length=200)
    about: str = Field(default="", max_length=10000)
    steps: str = Field(default="", max_length=10000)
    status: ProjectStatus = "Planned"
    goal: str = Field(default="", max_length=200)
    area: str = Field(default="", max_length=200)
    due: OptionalDate = ""
    progress: int = Field(default=0, ge=0, le=100)


class ProjectUpdate(ProjectCreate):
    title: str = Field(default="", min_length=1, max_length=200)


class EventCreate(Body):
    title: str = Field(min_length=1, max_length=200)
    date: Day
    time: str = Field(default="", pattern=TIME)


class EventUpdate(EventCreate):
    title: str = Field(default="", min_length=1, max_length=200)
    date: Day = Day.min


class NoteCreate(Body):
    title: str = Field(min_length=1, max_length=200)
    body: str = Field(default="", max_length=50000)
    tags: str = Field(default="", max_length=500)
    area: str = Field(default="", max_length=200)


class NoteUpdate(NoteCreate):
    title: str = Field(default="", min_length=1, max_length=200)


class AreaCreate(Body):
    title: str = Field(min_length=1, max_length=200)
    about: str = Field(default="", max_length=10000)


class AreaUpdate(AreaCreate):
    title: str = Field(default="", min_length=1, max_length=200)


# d, m, t are the frontend's names for date, minutes and task title
class FocusCreate(Body):
    d: Day
    m: int = Field(ge=1, le=180)
    t: str = Field(default="", max_length=200)


class FocusUpdate(FocusCreate):
    d: Day = Day.min
    m: int = Field(default=1, ge=1, le=180)


# ---- Planner ----
class PlanRequest(Body):
    today: Day                  # the browser's date
    start: AwareDatetime        # earliest time to schedule from
    day_end: AwareDatetime      # local midnight tonight


class PlanItem(BaseModel):
    id: int
    title: str
    start: datetime
    minutes: int
    reason: str


class DroppedTask(BaseModel):
    id: int
    title: str
    reason: str


class PlanResponse(BaseModel):
    source: Literal["ai", "rules"]
    notice: str
    items: list[PlanItem]
    dropped: list[DroppedTask]
    minutes_used: int


class ApproveItem(Body):
    id: int
    start: AwareDatetime


class ApproveRequest(Body):
    today: Day
    items: list[ApproveItem] = Field(max_length=100)


# ---- Backup: the file the frontend exports ----
class Loose(BaseModel):
    # Old backups carry extra keys (id, seen, one). Ignore them.
    model_config = ConfigDict(extra="ignore")


class BackupArea(Loose):
    title: str = Field(min_length=1)
    about: str = ""


class BackupGoal(Loose):
    title: str = Field(min_length=1)
    about: str = ""
    steps: str = ""
    level: Level = "Yearly"
    parent: str = ""
    area: str = ""
    due: OptionalDate = ""
    progress: int = Field(default=0, ge=0, le=100)


class BackupProject(Loose):
    title: str = Field(min_length=1)
    about: str = ""
    steps: str = ""
    status: ProjectStatus = "Planned"
    goal: str = ""
    area: str = ""
    due: OptionalDate = ""
    progress: int = Field(default=0, ge=0, le=100)


class BackupTask(Loose):
    title: str = Field(min_length=1)
    about: str = ""
    steps: str = ""
    priority: Priority = "Normal"
    status: Status = "To do"
    due: OptionalDate = ""
    repeat: Repeat = "Never"
    tags: str = ""
    goal: str = ""
    project: str = ""
    area: str = ""
    done: OptionalDate = ""
    spawned: bool = False
    estimated_minutes: int | None = Field(default=None, ge=5, le=480)


class BackupHabit(Loose):
    title: str = Field(min_length=1)
    routine: str = ""
    area: str = ""
    log: list[Day] = Field(default=[], max_length=5000)


class BackupEvent(Loose):
    title: str = Field(min_length=1)
    date: Day
    time: str = Field(default="", pattern=TIME)


class BackupNote(Loose):
    title: str = Field(min_length=1)
    body: str = ""
    tags: str = ""
    area: str = ""


class BackupFocus(Loose):
    d: Day
    m: int = Field(ge=1, le=1440)
    t: str = ""


class Backup(Loose):
    name: str = ""
    dark: bool = False
    areas: list[BackupArea] = Field(max_length=200)
    goals: list[BackupGoal] = Field(max_length=2000)
    projects: list[BackupProject] = Field(max_length=2000)
    tasks: list[BackupTask] = Field(max_length=10000)
    habits: list[BackupHabit] = Field(max_length=500)
    events: list[BackupEvent] = Field(max_length=10000)
    notes: list[BackupNote] = Field(max_length=5000)
    focus: list[BackupFocus] = Field(max_length=10000)
