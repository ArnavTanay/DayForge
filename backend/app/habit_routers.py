import uuid
from datetime import date

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.auth import get_current_user
from app.database import get_db
from app.models import Area, Habit, HabitLog
from app.schemas import HabitCreate, HabitResponse, HabitUpdate
from app.services import link_id, titles

router = APIRouter(
    prefix="/habits",
    tags=["Habits"]
)


def get_owned_habit(db: Session, habit_id: int, user_id: uuid.UUID) -> Habit:
    habit = db.query(Habit).filter(Habit.id == habit_id, Habit.user_id == user_id).first()

    if habit is None:
        raise HTTPException(status_code=404, detail="Habit not found")

    return habit


def to_responses(db: Session, habits: list[Habit], user_id: uuid.UUID) -> list[dict]:
    areas = titles(db, Area, user_id)
    logs: dict[int, list[str]] = {}

    rows = (
        db.query(HabitLog.habit_id, HabitLog.day)
        .filter(HabitLog.user_id == user_id, HabitLog.habit_id.in_([h.id for h in habits]))
        .order_by(HabitLog.day)
    )
    for habit_id, day in rows:
        logs.setdefault(habit_id, []).append(day.isoformat())

    return [
        {
            "id": h.id,
            "title": h.title,
            "routine": h.routine,
            "area": areas.get(h.area_id, ""),
            "log": logs.get(h.id, []),
        }
        for h in habits
    ]


@router.post("/", response_model=HabitResponse, status_code=201)
def create_habit(habit: HabitCreate, db: Session = Depends(get_db), user_id: uuid.UUID = Depends(get_current_user)):
    new_habit = Habit(
        user_id=user_id,
        title=habit.title,
        routine=habit.routine,
        area_id=link_id(db, "area", habit.area, user_id)
    )

    db.add(new_habit)
    db.commit()

    return to_responses(db, [new_habit], user_id)[0]


@router.get("/", response_model=list[HabitResponse])
def get_habits(db: Session = Depends(get_db), user_id: uuid.UUID = Depends(get_current_user)):
    habits = db.query(Habit).filter(Habit.user_id == user_id).order_by(Habit.id).all()

    return to_responses(db, habits, user_id)


@router.put("/{habit_id}", response_model=HabitResponse)
def update_habit(habit_id: int, update: HabitUpdate, db: Session = Depends(get_db), user_id: uuid.UUID = Depends(get_current_user)):
    habit = get_owned_habit(db, habit_id, user_id)
    changes = update.model_dump(exclude_unset=True)

    if "area" in changes:
        changes["area_id"] = link_id(db, "area", changes.pop("area"), user_id)

    for field, value in changes.items():
        setattr(habit, field, value)

    db.commit()

    return to_responses(db, [habit], user_id)[0]


@router.delete("/{habit_id}", status_code=204)
def delete_habit(habit_id: int, db: Session = Depends(get_db), user_id: uuid.UUID = Depends(get_current_user)):
    db.delete(get_owned_habit(db, habit_id, user_id))
    db.commit()


# Tick and untick one day. Repeating either request changes nothing.
@router.put("/{habit_id}/log/{day}", response_model=HabitResponse)
def tick_habit(habit_id: int, day: date, db: Session = Depends(get_db), user_id: uuid.UUID = Depends(get_current_user)):
    habit = get_owned_habit(db, habit_id, user_id)

    if db.query(HabitLog.id).filter(HabitLog.habit_id == habit.id, HabitLog.day == day).first() is None:
        db.add(HabitLog(user_id=user_id, habit_id=habit.id, day=day))
        try:
            db.commit()
        except IntegrityError:
            db.rollback()  # ticked by another request at the same moment

    return to_responses(db, [habit], user_id)[0]


@router.delete("/{habit_id}/log/{day}", response_model=HabitResponse)
def untick_habit(habit_id: int, day: date, db: Session = Depends(get_db), user_id: uuid.UUID = Depends(get_current_user)):
    habit = get_owned_habit(db, habit_id, user_id)

    db.query(HabitLog).filter(HabitLog.habit_id == habit.id, HabitLog.day == day).delete()
    db.commit()

    return to_responses(db, [habit], user_id)[0]
