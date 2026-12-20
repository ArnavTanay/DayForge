from pydantic import BaseModel, field_validator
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