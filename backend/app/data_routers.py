"""Backup export, import and reset, using the frontend's backup format."""
import uuid
from datetime import datetime, time, timezone

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app import goal_routers, habit_routers, resource_routers, routers
from app.auth import get_current_user
from app.database import get_db
from app.models import Area, Event, FocusSession, Goal, Habit, HabitLog, Note, Project, Task
from app.profile_routers import DEFAULT_AREAS, get_or_create_profile
from app.schemas import AreaCreate, Backup, EventCreate, FocusCreate, NoteCreate, ProjectCreate

router = APIRouter(prefix="/backup", tags=["Backup"])

# Children before parents
ALL_MODELS = [HabitLog, Habit, Task, Project, Goal, Note, Event, FocusSession, Area]


def delete_everything(db: Session, user_id: uuid.UUID):
    for model in ALL_MODELS:
        db.query(model).filter(model.user_id == user_id).delete(synchronize_session=False)


def midnight(day):
    return datetime.combine(day, time(), timezone.utc) if day else None


@router.get("/export")
def export_backup(db: Session = Depends(get_db), user_id: uuid.UUID = Depends(get_current_user)):
    profile = get_or_create_profile(db, user_id)

    def rows(model):
        return db.query(model).filter(model.user_id == user_id).order_by(model.id).all()

    def simple(model, schema):
        return resource_routers.to_responses(db, rows(model), list(schema.model_fields), user_id)

    tasks = rows(Task)
    exported = routers.to_responses(db, tasks, user_id)
    for item, task in zip(exported, tasks):
        item["spawned"] = int(task.spawned)
        item.pop("planned_start")

    return {
        "name": profile.name,
        "dark": int(profile.dark),
        "areas": simple(Area, AreaCreate),
        "goals": goal_routers.to_responses(db, rows(Goal), user_id),
        "projects": simple(Project, ProjectCreate),
        "tasks": exported,
        "habits": habit_routers.to_responses(db, rows(Habit), user_id),
        "events": simple(Event, EventCreate),
        "notes": simple(Note, NoteCreate),
        "focus": simple(FocusSession, FocusCreate),
    }


@router.post("/import")
def import_backup(backup: Backup, db: Session = Depends(get_db), user_id: uuid.UUID = Depends(get_current_user)):
    """Replaces all of this user's data. It either all works or nothing changes."""
    profile = get_or_create_profile(db, user_id)
    delete_everything(db, user_id)
    profile.name = backup.name[:100]
    profile.dark = backup.dark

    def add(model, **columns):
        if "title" in columns:
            columns["title"] = columns["title"][:200]
        row = model(user_id=user_id, **columns)
        db.add(row)
        return row

    def by_title(rows):
        db.flush()
        found = {}
        for row in rows:
            found.setdefault(row.title, row.id)
        return found

    def key(title):
        return title[:200]

    unique_areas = {key(a.title): a for a in reversed(backup.areas)}
    areas = by_title([add(Area, title=a.title, about=a.about) for a in reversed(list(unique_areas.values()))])

    goal_rows = [
        add(Goal, title=g.title, description=g.about, steps=g.steps, level=g.level,
            area_id=areas.get(key(g.area)), target_date=midnight(g.due), progress=g.progress)
        for g in backup.goals
    ]
    goals = by_title(goal_rows)
    for row, goal in zip(goal_rows, backup.goals):
        parent = goals.get(key(goal.parent))
        row.parent_id = parent if parent != row.id else None

    projects = by_title([
        add(Project, title=p.title, about=p.about, steps=p.steps, status=p.status, due=p.due or None,
            goal_id=goals.get(key(p.goal)), area_id=areas.get(key(p.area)), progress=p.progress)
        for p in backup.projects
    ])

    for t in backup.tasks:
        add(Task, title=t.title, description=t.about, steps=t.steps,
            priority=routers.TO_DB_PRIORITY[t.priority], status=t.status, repeat=t.repeat, tags=t.tags,
            due_date=midnight(t.due), completed=bool(t.done), completed_on=t.done or None,
            spawned=t.spawned, estimated_minutes=t.estimated_minutes, goal_id=goals.get(key(t.goal)),
            project_id=projects.get(key(t.project)), area_id=areas.get(key(t.area)))

    for h in backup.habits:
        habit = add(Habit, title=h.title, routine=h.routine[:100], area_id=areas.get(key(h.area)))
        db.flush()
        for day in set(h.log):
            add(HabitLog, habit_id=habit.id, day=day)

    for e in backup.events:
        add(Event, title=e.title, day=e.date, time=e.time)

    for n in backup.notes:
        add(Note, title=n.title, body=n.body, tags=n.tags, area_id=areas.get(key(n.area)))

    for f in backup.focus:
        add(FocusSession, day=f.d, minutes=f.m, task_title=f.t[:200])

    db.commit()

    return {"imported": True, "tasks": len(backup.tasks)}


@router.delete("/data", status_code=204)
def reset_data(db: Session = Depends(get_db), user_id: uuid.UUID = Depends(get_current_user)):
    get_or_create_profile(db, user_id)
    delete_everything(db, user_id)
    db.add_all([Area(user_id=user_id, title=title) for title in DEFAULT_AREAS])
    db.commit()
