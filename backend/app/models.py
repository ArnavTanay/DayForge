from sqlalchemy import Column, Integer, String, Boolean, DateTime, ForeignKey, Uuid
from sqlalchemy.sql import func

from app.database import Base


class Goal(Base):
    __tablename__ = "goals"

    id = Column(Integer, primary_key=True, index=True)

    user_id = Column(Uuid, nullable=False, index=True)

    title = Column(String(200), nullable=False)

    description = Column(String, nullable=True)

    completed = Column(Boolean, default=False)

    target_date = Column(DateTime(timezone=True), nullable=True)

    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now()
    )


class Task(Base):
    __tablename__ = "tasks"

    id = Column(Integer, primary_key=True, index=True)

    user_id = Column(Uuid, nullable=False, index=True)

    title = Column(String(200), nullable=False)

    description = Column(String, nullable=True)

    completed = Column(Boolean, default=False)

    priority = Column(String(20), default="medium")

    category = Column(String(50), nullable=False, server_default="Personal")

    due_date = Column(DateTime(timezone=True), nullable=True)

    estimated_minutes = Column(Integer, nullable=True)

    planned_start = Column(DateTime(timezone=True), nullable=True)

    goal_id = Column(
        Integer,
        ForeignKey("goals.id", ondelete="SET NULL"),
        nullable=True,
        index=True
    )

    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now()
    )