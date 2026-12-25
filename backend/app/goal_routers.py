import uuid
from datetime import datetime, time, timezone

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.auth import get_current_user
from app.database import get_db
from app.models import Area, Goal, Task
from app.schemas import GoalCreate, GoalProgress, GoalResponse, GoalUpdate
from app.services import ensure_unique, link_id, titles

router = APIRouter(
    prefix="/goals",
    tags=["Goals"]
)


def get_owned_goal(db: Session, goal_id: int, user_id: uuid.UUID) -> Goal:
    goal = db.query(Goal).filter(Goal.id == goal_id, Goal.user_id == user_id).first()

    if goal is None:
        raise HTTPException(status_code=404, detail="Goal not found")

    return goal


def to_columns(db: Session, data: dict, user_id: uuid.UUID) -> dict:
    """Turn frontend fields into database columns."""
    columns = {}

    for field, value in data.items():
        if field in ("parent", "area"):
            columns[f"{field}_id"] = link_id(db, field, value, user_id)
        elif field == "about":
            columns["description"] = value
        elif field == "due":
            columns["target_date"] = datetime.combine(value, time(), timezone.utc) if value else None
        else:
            columns[field] = value

    return columns


def to_responses(db: Session, goals: list[Goal], user_id: uuid.UUID) -> list[dict]:
    parents = titles(db, Goal, user_id)
    areas = titles(db, Area, user_id)

    return [
        {
            "id": g.id,
            "title": g.title,
            "about": g.description or "",
            "steps": g.steps,
            "level": g.level,
            "parent": parents.get(g.parent_id, ""),
            "area": areas.get(g.area_id, ""),
            "due": g.target_date.isoformat()[:10] if g.target_date else "",
            "progress": g.progress,
        }
        for g in goals
    ]


def ensure_no_loop(db: Session, goal_id: int, parent_id: int | None):
    seen = set()

    while parent_id is not None and parent_id not in seen:
        if parent_id == goal_id:
            raise HTTPException(status_code=422, detail="A goal cannot contribute to itself")
        seen.add(parent_id)
        parent_id = db.query(Goal.parent_id).filter(Goal.id == parent_id).scalar()


@router.post("/", response_model=GoalResponse, status_code=201)
def create_goal(goal: GoalCreate, db: Session = Depends(get_db), user_id: uuid.UUID = Depends(get_current_user)):
    ensure_unique(db, Goal, goal.title, user_id)
    new_goal = Goal(user_id=user_id, **to_columns(db, goal.model_dump(), user_id))

    db.add(new_goal)
    db.commit()

    return to_responses(db, [new_goal], user_id)[0]


@router.get("/", response_model=list[GoalResponse])
def get_goals(db: Session = Depends(get_db), user_id: uuid.UUID = Depends(get_current_user)):
    goals = db.query(Goal).filter(Goal.user_id == user_id).order_by(Goal.id).all()

    return to_responses(db, goals, user_id)


@router.get("/{goal_id}", response_model=GoalResponse)
def get_goal(goal_id: int, db: Session = Depends(get_db), user_id: uuid.UUID = Depends(get_current_user)):
    return to_responses(db, [get_owned_goal(db, goal_id, user_id)], user_id)[0]


@router.get("/{goal_id}/progress", response_model=GoalProgress)
def get_goal_progress(goal_id: int, db: Session = Depends(get_db), user_id: uuid.UUID = Depends(get_current_user)):
    goal = get_owned_goal(db, goal_id, user_id)

    total = (
        db.query(func.count(Task.id))
        .filter(Task.goal_id == goal_id, Task.user_id == user_id)
        .scalar()
    )

    done = (
        db.query(func.count(Task.id))
        .filter(
            Task.goal_id == goal_id,
            Task.user_id == user_id,
            Task.completed.is_(True)
        )
        .scalar()
    )

    percent = round(done / total * 100, 1) if total > 0 else 0.0

    return {
        "goal_id": goal.id,
        "title": goal.title,
        "total_tasks": total,
        "completed_tasks": done,
        "percent": percent
    }


@router.put("/{goal_id}", response_model=GoalResponse)
def update_goal(goal_id: int, goal_update: GoalUpdate, db: Session = Depends(get_db), user_id: uuid.UUID = Depends(get_current_user)):
    changes = to_columns(db, goal_update.model_dump(exclude_unset=True), user_id)
    goal = get_owned_goal(db, goal_id, user_id)

    if "title" in changes and changes["title"] != goal.title:
        ensure_unique(db, Goal, changes["title"], user_id, goal.id)

    ensure_no_loop(db, goal.id, changes.get("parent_id"))

    for field, value in changes.items():
        setattr(goal, field, value)

    db.commit()

    return to_responses(db, [goal], user_id)[0]


@router.delete("/{goal_id}", status_code=204)
def delete_goal(goal_id: int, db: Session = Depends(get_db), user_id: uuid.UUID = Depends(get_current_user)):
    goal = get_owned_goal(db, goal_id, user_id)

    db.delete(goal)
    db.commit()