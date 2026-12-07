from typing import List, Optional
from sqlalchemy.ext.asyncio import AsyncSession

from .dao import TodoDAO
from .schemas import (
    TodoCreate,
    TodoPatchUpdate,
    TodoPriority,
    TodoPutUpdate,
    TodoResponse,
    TodoSummaryResponse,
)


class TodoNotFoundError(Exception):
    """Raised when a requested Todo item does not exist."""

    pass


class TodoService:
    """Business logic layer for Todo operations."""

    @staticmethod
    async def create_todo(
        db: AsyncSession,
        todo_data: TodoCreate,
        user_id: int,
    ) -> TodoResponse:
        todo = await TodoDAO.create_todo(db, todo_data, user_id=user_id)
        return TodoResponse.model_validate(todo)

    @staticmethod
    async def list_todos(
        db: AsyncSession,
        user_id: int,
        skip: int = 0,
        limit: int = 100,
        is_completed: Optional[bool] = None,
        priority: Optional[TodoPriority] = None,
    ) -> List[TodoResponse]:
        todos = await TodoDAO.get_all_todos(
            db,
            user_id=user_id,
            skip=skip,
            limit=limit,
            is_completed=is_completed,
            priority=priority,
        )
        return [TodoResponse.model_validate(todo) for todo in todos]

    @staticmethod
    async def get_summary(
        db: AsyncSession,
        user_id: int,
    ) -> TodoSummaryResponse:
        counts = await TodoDAO.get_summary(db, user_id=user_id)
        return TodoSummaryResponse(**counts)

    @staticmethod
    async def get_todo(
        db: AsyncSession,
        todo_id: int,
        user_id: int,
    ) -> TodoResponse:
        todo = await TodoDAO.get_todo_by_id(db, todo_id, user_id=user_id)
        if not todo:
            raise TodoNotFoundError(f"Todo with id {todo_id} not found")
        return TodoResponse.model_validate(todo)

    @staticmethod
    async def replace_todo(
        db: AsyncSession,
        todo_id: int,
        todo_data: TodoPutUpdate,
        user_id: int,
    ) -> TodoResponse:
        todo = await TodoDAO.get_todo_by_id(db, todo_id, user_id=user_id)
        if not todo:
            raise TodoNotFoundError(f"Todo with id {todo_id} not found")
        updated = await TodoDAO.replace_todo(db, todo, todo_data)
        return TodoResponse.model_validate(updated)

    @staticmethod
    async def update_todo_partial(
        db: AsyncSession,
        todo_id: int,
        update_data: TodoPatchUpdate,
        user_id: int,
    ) -> TodoResponse:
        todo = await TodoDAO.get_todo_by_id(db, todo_id, user_id=user_id)
        if not todo:
            raise TodoNotFoundError(f"Todo with id {todo_id} not found")
        updated = await TodoDAO.update_todo_partial(db, todo, update_data)
        return TodoResponse.model_validate(updated)

    @staticmethod
    async def delete_todo(
        db: AsyncSession,
        todo_id: int,
        user_id: int,
    ) -> None:
        todo = await TodoDAO.get_todo_by_id(db, todo_id, user_id=user_id)
        if not todo:
            raise TodoNotFoundError(f"Todo with id {todo_id} not found")
        await TodoDAO.delete_todo(db, todo)
