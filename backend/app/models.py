from sqlalchemy import (Boolean, Column, Date, DateTime, Float, ForeignKey,
                        Integer, String, Text, UniqueConstraint, Uuid, false)
from sqlalchemy.sql import func

from app.database import Base


def primary_key():
    return Column(Integer, primary_key=True, index=True)


def owner():
    return Column(Uuid, nullable=False, index=True)


def link(table, ondelete="SET NULL", nullable=True):
    return Column(Integer, ForeignKey(f"{table}.id", ondelete=ondelete), nullable=nullable, index=True)


def text_column():
    return Column(Text, nullable=False, server_default="")


def created():
    return Column(DateTime(timezone=True), server_default=func.now())


class Profile(Base):
    # One row per Supabase user. The yearly goal lives in goals (level "Yearly").
    __tablename__ = "profiles"

    user_id = Column(Uuid, primary_key=True)
    name = Column(String(100), nullable=False, server_default="")
    dark = Column(Boolean, nullable=False, server_default=false())
    study_hours = Column(Float, nullable=False, server_default="3")
    study_start = Column(String(5), nullable=False, server_default="17:00")
    created_at = created()


class Area(Base):
    __tablename__ = "areas"
    __table_args__ = (UniqueConstraint("user_id", "title", name="uq_areas_user_title"),)

    id = primary_key()
    user_id = owner()
    title = Column(String(200), nullable=False)
    about = text_column()


class Goal(Base):
    __tablename__ = "goals"

    id = primary_key()
    user_id = owner()
    title = Column(String(200), nullable=False)
    description = Column(String, nullable=True)
    completed = Column(Boolean, default=False)
    target_date = Column(DateTime(timezone=True), nullable=True)
    steps = text_column()
    level = Column(String(10), nullable=False, server_default="Yearly")
    parent_id = link("goals")
    area_id = link("areas")
    progress = Column(Integer, nullable=False, server_default="0")
    created_at = created()


class Project(Base):
    __tablename__ = "projects"

    id = primary_key()
    user_id = owner()
    title = Column(String(200), nullable=False)
    about = text_column()
    steps = text_column()
    status = Column(String(10), nullable=False, server_default="Planned")
    goal_id = link("goals")
    area_id = link("areas")
    due = Column(Date, nullable=True)
    progress = Column(Integer, nullable=False, server_default="0")
    created_at = created()


class Task(Base):
    __tablename__ = "tasks"

    id = primary_key()
    user_id = owner()
    title = Column(String(200), nullable=False)
    description = Column(String, nullable=True)
    completed = Column(Boolean, default=False)
    priority = Column(String(20), default="medium")
    category = Column(String(50), nullable=False, server_default="Personal")
    due_date = Column(DateTime(timezone=True), nullable=True)
    estimated_minutes = Column(Integer, nullable=True)
    planned_start = Column(DateTime(timezone=True), nullable=True)
    goal_id = link("goals")
    project_id = link("projects")
    area_id = link("areas")
    steps = text_column()
    status = Column(String(10), nullable=False, server_default="To do")
    repeat = Column(String(10), nullable=False, server_default="Never")
    tags = text_column()
    completed_on = Column(Date, nullable=True)
    spawned = Column(Boolean, nullable=False, server_default=false())
    created_at = created()


class Habit(Base):
    __tablename__ = "habits"

    id = primary_key()
    user_id = owner()
    title = Column(String(200), nullable=False)
    routine = Column(String(100), nullable=False, server_default="")
    area_id = link("areas")
    created_at = created()


class HabitLog(Base):
    __tablename__ = "habit_logs"
    __table_args__ = (UniqueConstraint("habit_id", "day", name="uq_habit_logs_habit_day"),)

    id = primary_key()
    user_id = owner()
    habit_id = link("habits", ondelete="CASCADE", nullable=False)
    day = Column(Date, nullable=False)


class Event(Base):
    __tablename__ = "events"

    id = primary_key()
    user_id = owner()
    title = Column(String(200), nullable=False)
    day = Column(Date, nullable=False)
    time = Column(String(5), nullable=False, server_default="")


class Note(Base):
    # Journal entries and daily reviews are notes too, as in the frontend.
    __tablename__ = "notes"

    id = primary_key()
    user_id = owner()
    title = Column(String(200), nullable=False)
    body = text_column()
    tags = text_column()
    area_id = link("areas")
    created_at = created()


class FocusSession(Base):
    __tablename__ = "focus_sessions"

    id = primary_key()
    user_id = owner()
    day = Column(Date, nullable=False)
    minutes = Column(Integer, nullable=False)
    task_title = Column(String(200), nullable=False, server_default="")
    created_at = created()
