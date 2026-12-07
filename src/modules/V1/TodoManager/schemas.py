from datetime import datetime, timezone
from typing import Literal, Optional
from pydantic import BaseModel, ConfigDict, Field, field_validator

TodoPriority = Literal["low", "medium", "high"]


def _validate_future_deadline(value: Optional[datetime]) -> Optional[datetime]:
    """Ensure optional deadline is not in the past."""
    if value is None:
        return None
    normalized = (
        value.replace(tzinfo=timezone.utc)
        if value.tzinfo is None
        else value.astimezone(timezone.utc)
    )
    if normalized < datetime.now(timezone.utc):
        raise ValueError("Deadline (due_date) cannot be in the past")
    return normalized


class TodoBase(BaseModel):
    """Shared fields for Todo schemas."""

    title: str = Field(..., min_length=1, max_length=255)
    description: Optional[str] = None
    is_completed: bool = False
    priority: TodoPriority = "medium"
    due_date: Optional[datetime] = None


class TodoCreate(TodoBase):
    """Schema for creating a new Todo."""

    @field_validator("due_date")
    @classmethod
    def check_due_date_not_past(cls, value: Optional[datetime]) -> Optional[datetime]:
        return _validate_future_deadline(value)


class TodoPutUpdate(BaseModel):
    """Schema for full replacement (PUT) of an existing Todo."""

    title: str = Field(..., min_length=1, max_length=255)
    description: Optional[str] = Field(...)
    is_completed: bool = Field(...)
    priority: TodoPriority = Field(...)
    due_date: Optional[datetime] = None

    @field_validator("due_date")
    @classmethod
    def check_due_date_not_past(cls, value: Optional[datetime]) -> Optional[datetime]:
        return _validate_future_deadline(value)


class TodoPatchUpdate(BaseModel):
    """Schema for partial updates (PATCH) of an existing Todo."""

    title: Optional[str] = Field(default=None, min_length=1, max_length=255)
    description: Optional[str] = None
    is_completed: Optional[bool] = None
    priority: Optional[TodoPriority] = None
    due_date: Optional[datetime] = None

    @field_validator("due_date")
    @classmethod
    def check_due_date_not_past(cls, value: Optional[datetime]) -> Optional[datetime]:
        return _validate_future_deadline(value)


class TodoResponse(TodoBase):
    """Schema returned in Todo API responses."""

    id: int
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class TodoSummaryResponse(BaseModel):
    """Aggregated counts across all status and priority categories for the user."""

    total: int
    active: int
    completed: int
    high: int
    medium: int
    low: int
