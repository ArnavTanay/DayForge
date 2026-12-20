from pydantic import BaseModel, field_validator, ConfigDict
from typing import Literal
from datetime import datetime
from typing import Literal



class TaskCreate(BaseModel):
    title: str
    description: str | None = None
    priority: Literal["low", "medium", "high"] = "medium"


class TaskUpdate(BaseModel):

    @field_validator("title", "priority", "completed")
    @classmethod
    def not_null(cls, value):
        if value is None:
            raise ValueError("this field cannot be null")
        return value

    title: str | None = None
    description: str | None = None
    priority: Literal["low", "medium", "high"] | None = None
    completed: bool | None = None

class TaskResponse(BaseModel):
    id: int
    title: str
    description: str | None
    completed: bool | None
    priority: str
    due_date: datetime | None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)
