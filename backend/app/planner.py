"""Fits open tasks into today's study hours."""
import uuid
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends
from pydantic import AwareDatetime, BaseModel, Field
from sqlalchemy.orm import Session

from app.auth import get_current_user
from app.database import get_db
from app.models import Task

DEFAULT_MINUTES = 30
BREAK_MINUTES = 10
PRIORITY_RANK = {"high": 0, "medium": 1, "low": 2}

router = APIRouter(prefix="/plan", tags=["Planner"])


class PlanRequest(BaseModel):
    start: AwareDatetime       # earliest time to schedule from
    day_start: AwareDatetime   # local midnight today
    day_end: AwareDatetime     # local midnight tonight
    study_minutes: int = Field(ge=15, le=960)


class PlanResponse(BaseModel):
    planned: int
    skipped: list[str]
    minutes_used: int


def aware(value: datetime) -> datetime:
    return value if value.tzinfo else value.replace(tzinfo=timezone.utc)


@router.post("/", response_model=PlanResponse)
def plan_day(
    request: PlanRequest,
    db: Session = Depends(get_db),
    user_id: uuid.UUID = Depends(get_current_user)
):
    tasks = db.query(Task).filter(Task.user_id == user_id).all()

    # Work already finished today counts against the study budget
    used = sum(
        t.estimated_minutes or DEFAULT_MINUTES
        for t in tasks
        if t.completed and t.planned_start
        and request.day_start <= aware(t.planned_start) < request.day_end
    )

    open_tasks = [t for t in tasks if not t.completed]
    far_future = datetime.max.replace(tzinfo=timezone.utc)

    # Due today or overdue first, then priority, then earliest due date
    open_tasks.sort(key=lambda t: (
        0 if t.due_date and aware(t.due_date) < request.day_end else 1,
        PRIORITY_RANK.get(t.priority, 1),
        aware(t.due_date) if t.due_date else far_future,
        t.id
    ))

    cursor = request.start
    planned = 0
    skipped = []

    for task in open_tasks:
        minutes = task.estimated_minutes or DEFAULT_MINUTES
        end = cursor + timedelta(minutes=minutes)

        if used + minutes <= request.study_minutes and end <= request.day_end:
            task.planned_start = cursor
            cursor = end + timedelta(minutes=BREAK_MINUTES)
            used += minutes
            planned += 1
        else:
            task.planned_start = None
            skipped.append(task.title)

    db.commit()

    return {"planned": planned, "skipped": skipped, "minutes_used": used}
