from sqlalchemy import Column, Integer, String, Boolean, DateTime
from sqlalchemy.sql import func

from app.database import Base
from datetime import datetime
from pydantic import BaseModel, ConfigDict, field_validator


class Task(Base):
    __tablename__ = "tasks"

    id = Column(Integer, primary_key=True, index=True)

    title = Column(String(200), nullable=False)

    description = Column(String, nullable=True)

    completed = Column(Boolean, default=False)

    priority = Column(String(20), default="medium")

    due_date = Column(DateTime(timezone=True), nullable=True)

    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now()
    )

class TaskResponse(BaseModel):
    id: int
    title: str
    description: str | None
    completed: bool | None
    priority: str
    due_date: datetime | None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)