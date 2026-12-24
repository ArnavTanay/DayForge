import uuid
from datetime import date, datetime, time, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.auth import get_current_user
from app.database import get_db
from app.models import Area, Goal, Project, Task
from app.schemas import Priority, TaskCreate, TaskResponse, TaskUpdate
from app.services import link_id, titles

router = APIRouter(
    prefix="/tasks",
    tags=["Tasks"]
)

# The frontend says "Normal", the database keeps "medium"
TO_DB_PRIORITY = {"Normal": "medium", "High": "high", "Low": "low"}
FROM_DB_PRIORITY = {value: key for key, value in TO_DB_PRIORITY.items()}


def get_owned_task(db: Session, task_id: int, user_id: uuid.UUID, lock: bool = False) -> Task:
    query = db.query(Task).filter(Task.id == task_id, Task.user_id == user_id)

    if lock:
        # Stops two quick clicks from creating a repeating task twice
        query = query.with_for_update()

    task = query.first()

    # Same 404 for "missing" and "not yours", so ids leak nothing
    if task is None:
        raise HTTPException(status_code=404, detail="Task not found")

    return task


def to_columns(db: Session, data: dict, user_id: uuid.UUID) -> dict:
    """Turn frontend fields into database columns."""
    columns = {}

    for field, value in data.items():
        if field in ("goal", "project", "area"):
            columns[f"{field}_id"] = link_id(db, field, value, user_id)
        elif field == "about":
            columns["description"] = value
        elif field == "due":
            columns["due_date"] = datetime.combine(value, time(), timezone.utc) if value else None
        elif field == "done":
            columns["completed"] = bool(value)
            columns["completed_on"] = value or None
        elif field == "priority":
            columns["priority"] = TO_DB_PRIORITY[value]
        else:
            columns[field] = value

    return columns


def due_day(task: Task) -> date | None:
    value = task.due_date

    if value is None:
        return None

    return (value.astimezone(timezone.utc) if value.tzinfo else value).date()


def done_day(task: Task) -> str:
    if not task.completed:
        return ""

    # Rows completed before this version have no completed_on
    day = task.completed_on or task.created_at
    return day.isoformat()[:10]


def to_responses(db: Session, tasks: list[Task], user_id: uuid.UUID) -> list[dict]:
    goals = titles(db, Goal, user_id)
    projects = titles(db, Project, user_id)
    areas = titles(db, Area, user_id)

    return [
        {
            "id": t.id,
            "title": t.title,
            "about": t.description or "",
            "steps": t.steps,
            "priority": FROM_DB_PRIORITY.get(t.priority, "Normal"),
            "status": t.status,
            "due": due_day(t).isoformat() if t.due_date else "",
            "repeat": t.repeat,
            "tags": t.tags,
            "goal": goals.get(t.goal_id, ""),
            "project": projects.get(t.project_id, ""),
            "area": areas.get(t.area_id, ""),
            "done": done_day(t),
            "estimated_minutes": t.estimated_minutes,
            "planned_start": t.planned_start,
        }
        for t in tasks
    ]


def next_repeat(task: Task) -> Task:
    """The next copy of a repeating task, with its steps unticked."""
    day = (due_day(task) or task.completed_on) + timedelta(days=1 if task.repeat == "Daily" else 7)

    return Task(
        user_id=task.user_id,
        title=task.title,
        description=task.description,
        steps="\n".join(line.removeprefix("✓") for line in task.steps.split("\n")),
        priority=task.priority,
        status="To do",
        repeat=task.repeat,
        tags=task.tags,
        category=task.category,
        estimated_minutes=task.estimated_minutes,
        goal_id=task.goal_id,
        project_id=task.project_id,
        area_id=task.area_id,
        due_date=datetime.combine(day, time(), timezone.utc),
    )


def spawn_if_finished(db: Session, task: Task):
    if task.completed and task.repeat != "Never" and not task.spawned:
        task.spawned = True
        db.add(next_repeat(task))


@router.post("/", response_model=TaskResponse, status_code=201)
def create_task(task: TaskCreate, db: Session = Depends(get_db), user_id: uuid.UUID = Depends(get_current_user)):
    new_task = Task(user_id=user_id, **to_columns(db, task.model_dump(), user_id))

    db.add(new_task)
    db.flush()
    spawn_if_finished(db, new_task)
    db.commit()

    return to_responses(db, [new_task], user_id)[0]


@router.get("/", response_model=list[TaskResponse])
def get_tasks(
    priority: Priority | None = None,
    completed: bool | None = None,
    goal_id: int | None = None,
    db: Session = Depends(get_db),
    user_id: uuid.UUID = Depends(get_current_user)
):
    query = db.query(Task).filter(Task.user_id == user_id)

    if priority is not None:
        query = query.filter(Task.priority == TO_DB_PRIORITY[priority])

    if completed is not None:
        query = query.filter(Task.completed == completed)

    if goal_id is not None:
        query = query.filter(Task.goal_id == goal_id)

    return to_responses(db, query.order_by(Task.id).all(), user_id)


@router.get("/{task_id}", response_model=TaskResponse)
def get_task(task_id: int, db: Session = Depends(get_db), user_id: uuid.UUID = Depends(get_current_user)):
    task = get_owned_task(db, task_id, user_id)

    return to_responses(db, [task], user_id)[0]


@router.put("/{task_id}", response_model=TaskResponse)
def update_task(task_id: int, task_update: TaskUpdate, db: Session = Depends(get_db), user_id: uuid.UUID = Depends(get_current_user)):
    # Resolve titles first: it may commit, which would release the row lock
    changes = to_columns(db, task_update.model_dump(exclude_unset=True), user_id)
    task = get_owned_task(db, task_id, user_id, lock=True)

    for field, value in changes.items():
        setattr(task, field, value)

    spawn_if_finished(db, task)
    db.commit()

    return to_responses(db, [task], user_id)[0]


@router.delete("/{task_id}", status_code=204)
def delete_task(task_id: int, db: Session = Depends(get_db), user_id: uuid.UUID = Depends(get_current_user)):
    task = get_owned_task(db, task_id, user_id)

    db.delete(task)
    db.commit()
