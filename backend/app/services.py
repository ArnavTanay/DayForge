"""Shared helpers: the frontend links records by title, the database by id."""
import uuid

from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.models import Area, Goal, Project
from app.profile_routers import get_or_create_profile

LINKS = {"goal": Goal, "parent": Goal, "project": Project, "area": Area}


def link_id(db: Session, field: str, title: str, user_id: uuid.UUID) -> int | None:
    if not title:
        return None

    model = LINKS[field]

    if model is Area:
        get_or_create_profile(db, user_id)  # makes sure the default areas exist

    row = (
        db.query(model.id)
        .filter(model.user_id == user_id, model.title == title)
        .order_by(model.id)
        .first()
    )

    if row is None:
        raise HTTPException(status_code=422, detail=f"Unknown {field}: {title}")

    return row[0]


def titles(db: Session, model, user_id: uuid.UUID) -> dict[int, str]:
    return dict(db.query(model.id, model.title).filter(model.user_id == user_id).all())


def ensure_unique(db: Session, model, title: str, user_id: uuid.UUID, own_id: int | None = None):
    """Records are linked by title, so goals, projects and areas cannot share one."""
    query = db.query(model.id).filter(model.user_id == user_id, model.title == title)

    if own_id is not None:
        query = query.filter(model.id != own_id)

    if query.first() is not None:
        raise HTTPException(status_code=409, detail=f"A {model.__name__.lower()} with this title already exists")
