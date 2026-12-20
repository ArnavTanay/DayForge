from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Goal, Task
from app.schemas import GoalCreate, GoalProgress, GoalResponse, GoalUpdate

router = APIRouter(
    prefix="/goals",
    tags=["Goals"]
)


@router.post("/", response_model=GoalResponse, status_code=201)
def create_goal(goal: GoalCreate, db: Session = Depends(get_db)):
    new_goal = Goal(
        title=goal.title,
        description=goal.description,
        target_date=goal.target_date
    )

    db.add(new_goal)
    db.commit()
    db.refresh(new_goal)

    return new_goal


@router.get("/", response_model=list[GoalResponse])
def get_goals(completed: bool | None = None, db: Session = Depends(get_db)):
    query = db.query(Goal)

    if completed is not None:
        query = query.filter(Goal.completed == completed)

    return query.all()


@router.get("/{goal_id}", response_model=GoalResponse)
def get_goal(goal_id: int, db: Session = Depends(get_db)):
    goal = db.query(Goal).filter(Goal.id == goal_id).first()

    if goal is None:
        raise HTTPException(status_code=404, detail="Goal not found")

    return goal


@router.get("/{goal_id}/progress", response_model=GoalProgress)
def get_goal_progress(goal_id: int, db: Session = Depends(get_db)):
    goal = db.query(Goal).filter(Goal.id == goal_id).first()

    if goal is None:
        raise HTTPException(status_code=404, detail="Goal not found")

    total = (
        db.query(func.count(Task.id))
        .filter(Task.goal_id == goal_id)
        .scalar()
    )

    done = (
        db.query(func.count(Task.id))
        .filter(Task.goal_id == goal_id, Task.completed.is_(True))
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
def update_goal(goal_id: int, goal_update: GoalUpdate, db: Session = Depends(get_db)):
    goal = db.query(Goal).filter(Goal.id == goal_id).first()

    if goal is None:
        raise HTTPException(status_code=404, detail="Goal not found")

    changes = goal_update.model_dump(exclude_unset=True)

    for field, value in changes.items():
        setattr(goal, field, value)

    db.commit()
    db.refresh(goal)

    return goal


@router.delete("/{goal_id}", status_code=204)
def delete_goal(goal_id: int, db: Session = Depends(get_db)):
    goal = db.query(Goal).filter(Goal.id == goal_id).first()

    if goal is None:
        raise HTTPException(status_code=404, detail="Goal not found")

    db.delete(goal)
    db.commit()