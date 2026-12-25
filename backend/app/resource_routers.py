"""CRUD for projects, events, notes, areas and focus sessions.

All five behave the same way, so one function builds their routes.
"""
import uuid
from datetime import date

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.auth import get_current_user
from app.database import get_db
from app.models import Area, Event, FocusSession, Goal, Note, Project
from app.profile_routers import get_or_create_profile
from app.schemas import (AreaCreate, AreaUpdate, EventCreate, EventUpdate, FocusCreate, FocusUpdate,
                         NoteCreate, NoteUpdate, ProjectCreate, ProjectUpdate)
from app.services import ensure_unique, link_id, titles

LINK_MODELS = {"goal": Goal, "area": Area}
# Frontend name -> column name, where they differ
RENAMED = {"date": "day", "d": "day", "m": "minutes", "t": "task_title"}


def to_columns(db: Session, data: dict, user_id: uuid.UUID) -> dict:
    columns = {}

    for field, value in data.items():
        if field in LINK_MODELS:
            columns[f"{field}_id"] = link_id(db, field, value, user_id)
        elif field == "due":
            columns["due"] = value or None
        else:
            columns[RENAMED.get(field, field)] = value

    return columns


def to_responses(db: Session, rows: list, fields: list[str], user_id: uuid.UUID) -> list[dict]:
    links = {f: titles(db, LINK_MODELS[f], user_id) for f in fields if f in LINK_MODELS}
    result = []

    for row in rows:
        item = {"id": row.id}

        for field in fields:
            if field in links:
                item[field] = links[field].get(getattr(row, f"{field}_id"), "")
                continue

            value = getattr(row, RENAMED.get(field, field))
            if isinstance(value, date):
                value = value.isoformat()
            item[field] = "" if value is None else value

        result.append(item)

    return result


def build(prefix: str, model, create_schema, update_schema, unique: bool = False) -> APIRouter:
    router = APIRouter(prefix=f"/{prefix}", tags=[prefix.title()])
    fields = list(create_schema.model_fields)

    def respond(db, rows, user_id):
        return to_responses(db, rows, fields, user_id)

    def owned(db: Session, item_id: int, user_id: uuid.UUID):
        row = db.query(model).filter(model.id == item_id, model.user_id == user_id).first()
        if row is None:
            raise HTTPException(status_code=404, detail="Not found")
        return row

    @router.get("/")
    def get_all(db: Session = Depends(get_db), user_id: uuid.UUID = Depends(get_current_user)):
        if model is Area:
            get_or_create_profile(db, user_id)  # makes sure the default areas exist
        rows = db.query(model).filter(model.user_id == user_id).order_by(model.id).all()
        return respond(db, rows, user_id)

    @router.post("/", status_code=201)
    def create(body: create_schema, db: Session = Depends(get_db), user_id: uuid.UUID = Depends(get_current_user)):
        if unique:
            ensure_unique(db, model, body.title, user_id)
        row = model(user_id=user_id, **to_columns(db, body.model_dump(), user_id))
        db.add(row)
        db.commit()
        return respond(db, [row], user_id)[0]

    @router.get("/{item_id}")
    def get_one(item_id: int, db: Session = Depends(get_db), user_id: uuid.UUID = Depends(get_current_user)):
        return respond(db, [owned(db, item_id, user_id)], user_id)[0]

    @router.put("/{item_id}")
    def update(item_id: int, body: update_schema, db: Session = Depends(get_db),
               user_id: uuid.UUID = Depends(get_current_user)):
        changes = to_columns(db, body.model_dump(exclude_unset=True), user_id)
        row = owned(db, item_id, user_id)
        if unique and "title" in changes and changes["title"] != row.title:
            ensure_unique(db, model, changes["title"], user_id, row.id)
        for field, value in changes.items():
            setattr(row, field, value)
        db.commit()
        return respond(db, [row], user_id)[0]

    @router.delete("/{item_id}", status_code=204)
    def delete(item_id: int, db: Session = Depends(get_db), user_id: uuid.UUID = Depends(get_current_user)):
        db.delete(owned(db, item_id, user_id))
        db.commit()

    return router


routers = [
    build("projects", Project, ProjectCreate, ProjectUpdate, unique=True),
    build("events", Event, EventCreate, EventUpdate),
    build("notes", Note, NoteCreate, NoteUpdate),
    build("areas", Area, AreaCreate, AreaUpdate, unique=True),
    build("focus", FocusSession, FocusCreate, FocusUpdate),
]
