from datetime import datetime
from typing import Literal, Optional
from pydantic import BaseModel, ConfigDict, Field

TodoPriority = Literal["low", "medium", "high"]


class TodoBase(BaseModel):
    """Shared fields for Todo schemas."""

    title: str = Field(..., min_length=1, max_length=255)
    description: Optional[str] = None
    is_completed: bool = False
    priority: TodoPriority = "medium"


class TodoCreate(TodoBase):
    """Schema for creating a new Todo."""

    pass


class TodoPutUpdate(BaseModel):
    """Schema for full replacement (PUT) of an existing Todo."""

    title: str = Field(..., min_length=1, max_length=255)
    description: Optional[str] = Field(...)
    is_completed: bool = Field(...)
    priority: TodoPriority = Field(...)


class TodoPatchUpdate(BaseModel):
    """Schema for partial updates (PATCH) of an existing Todo."""

    title: Optional[str] = Field(default=None, min_length=1, max_length=255)
    description: Optional[str] = None
    is_completed: Optional[bool] = None
    priority: Optional[TodoPriority] = None


class TodoResponse(TodoBase):
    """Schema returned in Todo API responses."""

    id: int
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)
