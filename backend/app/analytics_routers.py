import uuid
from datetime import date, timedelta
from typing import Literal

from fastapi import APIRouter, Depends
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.auth import get_current_user
from app.database import get_db
from app.models import FocusSession, Habit, HabitLog, Task

router = APIRouter(prefix="/analytics", tags=["Analytics"])


def counts(db: Session, model, day, value, start: date, end: date, user_id: uuid.UUID, *extra) -> dict:
    return dict(
        db.query(day, value)
        .filter(model.user_id == user_id, day >= start, day <= end, *extra)
        .group_by(day)
        .all()
    )


@router.get("/")
def analytics(
    today: date,  # the browser's date, not the server's
    period: Literal["week", "month"] = "week",
    db: Session = Depends(get_db),
    user_id: uuid.UUID = Depends(get_current_user)
):
    span = 7 if period == "week" else 30
    days = [today - timedelta(days=span - 1 - i) for i in range(span)]
    start = days[0]

    done = counts(db, Task, Task.completed_on, func.count(Task.id), start, today, user_id,
                  Task.completed.is_(True))
    focus = counts(db, FocusSession, FocusSession.day, func.sum(FocusSession.minutes), start, today, user_id)

    logs: dict[int, list[str]] = {}
    for habit_id, day in (db.query(HabitLog.habit_id, HabitLog.day)
                          .filter(HabitLog.user_id == user_id, HabitLog.day >= start, HabitLog.day <= today)
                          .order_by(HabitLog.day)):
        logs.setdefault(habit_id, []).append(day.isoformat())

    habits = db.query(Habit).filter(Habit.user_id == user_id).order_by(Habit.id)

    return {
        "days": [d.isoformat() for d in days],
        "tasks_done": [done.get(d, 0) for d in days],
        "focus_minutes": [focus.get(d, 0) for d in days],
        "habits": [{"id": h.id, "title": h.title, "log": logs.get(h.id, [])} for h in habits],
    }
