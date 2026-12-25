import uuid

from fastapi import APIRouter, Depends
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.auth import get_current_user
from app.database import get_db
from app.models import Area, Goal, Profile
from app.schemas import CurrentUser, ProfileResponse, ProfileUpdate

router = APIRouter(tags=["Account"])

DEFAULT_AREAS = ["Career", "Education", "Health", "Finance", "Personal Growth",
                 "Relationships", "Spirituality", "Hobbies"]


def get_or_create_profile(db: Session, user_id: uuid.UUID) -> Profile:
    profile = db.get(Profile, user_id)

    if profile is not None:
        return profile

    # First visit: create the profile and the frontend's default life areas
    existing = {title for (title,) in db.query(Area.title).filter(Area.user_id == user_id)}
    db.add(Profile(user_id=user_id))
    db.add_all([Area(user_id=user_id, title=t) for t in DEFAULT_AREAS if t not in existing])

    try:
        db.commit()
    except IntegrityError:
        db.rollback()  # another request created it first
        profile = db.get(Profile, user_id)
        if profile is None:
            raise
        return profile

    return db.get(Profile, user_id)


def yearly_goal(db: Session, user_id: uuid.UUID) -> Goal | None:
    return (
        db.query(Goal)
        .filter(Goal.user_id == user_id, Goal.level == "Yearly")
        .order_by(Goal.id)
        .first()
    )


def profile_response(db: Session, profile: Profile) -> dict:
    goal = yearly_goal(db, profile.user_id)

    return {
        "name": profile.name,
        "yearly_goal": goal.title if goal else "",
        "dark": profile.dark,
        "study_hours": profile.study_hours,
        "study_start": profile.study_start,
    }


@router.get("/auth/me", response_model=CurrentUser)
def current_user(user_id: uuid.UUID = Depends(get_current_user)):
    return {"id": user_id}


@router.get("/profile", response_model=ProfileResponse)
def get_profile(db: Session = Depends(get_db), user_id: uuid.UUID = Depends(get_current_user)):
    return profile_response(db, get_or_create_profile(db, user_id))


@router.put("/profile", response_model=ProfileResponse)
def update_profile(
    update: ProfileUpdate,
    db: Session = Depends(get_db),
    user_id: uuid.UUID = Depends(get_current_user)
):
    from app.services import ensure_unique  # here to avoid a circular import

    profile = get_or_create_profile(db, user_id)
    changes = update.model_dump(exclude_unset=True)
    title = changes.pop("yearly_goal", None)

    for field, value in changes.items():
        setattr(profile, field, value)

    # Same rule as the frontend: rename the first yearly goal, or create one.
    # An empty value leaves the goal as it is.
    if title:
        goal = yearly_goal(db, user_id)
        if goal:
            if goal.title != title:
                ensure_unique(db, Goal, title, user_id, goal.id)
            goal.title = title
        else:
            ensure_unique(db, Goal, title, user_id)
            db.add(Goal(user_id=user_id, title=title, level="Yearly"))

    db.commit()
    return profile_response(db, profile)
