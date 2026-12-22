import uuid
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.auth import get_current_user
from app.database import get_db
from app.models import Goal, Task
from app.schemas import TaskCreate, TaskResponse, TaskUpdate

router = APIRouter(
    prefix="/tasks",
    tags=["Tasks"]
)


def ensure_goal_exists(db: Session, goal_id: int | None, user_id: uuid.UUID):
    if goal_id is None:
        return

    goal = db.query(Goal).filter(Goal.id == goal_id, Goal.user_id == user_id).first()

    if goal is None:
        raise HTTPException(status_code=404, detail="Goal not found")


def get_owned_task(db: Session, task_id: int, user_id: uuid.UUID) -> Task:
    task = db.query(Task).filter(Task.id == task_id, Task.user_id == user_id).first()

    # Same 404 for "missing" and "not yours", so ids leak nothing
    if task is None:
        raise HTTPException(status_code=404, detail="Task not found")

    return task


@router.post("/", response_model=TaskResponse, status_code=201)
def create_task(task: TaskCreate, db: Session = Depends(get_db), user_id: uuid.UUID = Depends(get_current_user)):
    ensure_goal_exists(db, task.goal_id, user_id)

    new_task = Task(
        user_id=user_id,
        title=task.title,
        description=task.description,
        priority=task.priority,
        category=task.category,
        due_date=task.due_date,
        estimated_minutes=task.estimated_minutes,
        goal_id=task.goal_id
    )

    db.add(new_task)
    db.commit()
    db.refresh(new_task)

    return new_task


@router.get("/", response_model=list[TaskResponse])
def get_tasks(
    priority: Literal["low", "medium", "high"] | None = None,
    completed: bool | None = None,
    goal_id: int | None = None,
    db: Session = Depends(get_db),
    user_id: uuid.UUID = Depends(get_current_user)
):
    query = db.query(Task).filter(Task.user_id == user_id)

    if priority is not None:
        query = query.filter(Task.priority == priority)

    if completed is not None:
        query = query.filter(Task.completed == completed)

    if goal_id is not None:
        query = query.filter(Task.goal_id == goal_id)

    return query.all()


@router.get("/{task_id}", response_model=TaskResponse)
def get_task(task_id: int, db: Session = Depends(get_db), user_id: uuid.UUID = Depends(get_current_user)):
    task = get_owned_task(db, task_id, user_id)

    return task


@router.put("/{task_id}", response_model=TaskResponse)
def update_task(task_id: int, task_update: TaskUpdate, db: Session = Depends(get_db), user_id: uuid.UUID = Depends(get_current_user)):
    task = get_owned_task(db, task_id, user_id)

    changes = task_update.model_dump(exclude_unset=True)

    if "goal_id" in changes:
        ensure_goal_exists(db, changes["goal_id"], user_id)

    for field, value in changes.items():
        setattr(task, field, value)

    db.commit()
    db.refresh(task)

    return task


@router.delete("/{task_id}", status_code=204)
def delete_task(task_id: int, db: Session = Depends(get_db), user_id: uuid.UUID = Depends(get_current_user)):
    task = get_owned_task(db, task_id, user_id)

    db.delete(task)
    db.commit()