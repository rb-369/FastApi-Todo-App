from typing import List, Optional
from sqlalchemy.ext.asyncio import AsyncSession

from .dao import TodoDAO
from .schemas import TodoCreate, TodoPatchUpdate, TodoPutUpdate, TodoResponse


class TodoNotFoundError(Exception):
    """Raised when a requested Todo item does not exist."""

    pass


class TodoService:
    """Business logic layer for Todo operations."""

    @staticmethod
    async def create_todo(db: AsyncSession, todo_data: TodoCreate) -> TodoResponse:
        todo = await TodoDAO.create_todo(db, todo_data)
        return TodoResponse.model_validate(todo)

    @staticmethod
    async def list_todos(
        db: AsyncSession,
        skip: int = 0,
        limit: int = 100,
        is_completed: Optional[bool] = None,
    ) -> List[TodoResponse]:
        todos = await TodoDAO.get_all_todos(
            db,
            skip=skip,
            limit=limit,
            is_completed=is_completed,
        )
        return [TodoResponse.model_validate(todo) for todo in todos]

    @staticmethod
    async def get_todo(db: AsyncSession, todo_id: int) -> TodoResponse:
        todo = await TodoDAO.get_todo_by_id(db, todo_id)
        if not todo:
            raise TodoNotFoundError(f"Todo with id {todo_id} not found")
        return TodoResponse.model_validate(todo)

    @staticmethod
    async def replace_todo(
        db: AsyncSession,
        todo_id: int,
        todo_data: TodoPutUpdate,
    ) -> TodoResponse:
        todo = await TodoDAO.get_todo_by_id(db, todo_id)
        if not todo:
            raise TodoNotFoundError(f"Todo with id {todo_id} not found")
        updated = await TodoDAO.replace_todo(db, todo, todo_data)
        return TodoResponse.model_validate(updated)

    @staticmethod
    async def update_todo_partial(
        db: AsyncSession,
        todo_id: int,
        update_data: TodoPatchUpdate,
    ) -> TodoResponse:
        todo = await TodoDAO.get_todo_by_id(db, todo_id)
        if not todo:
            raise TodoNotFoundError(f"Todo with id {todo_id} not found")
        updated = await TodoDAO.update_todo_partial(db, todo, update_data)
        return TodoResponse.model_validate(updated)

    @staticmethod
    async def delete_todo(db: AsyncSession, todo_id: int) -> None:
        todo = await TodoDAO.get_todo_by_id(db, todo_id)
        if not todo:
            raise TodoNotFoundError(f"Todo with id {todo_id} not found")
        await TodoDAO.delete_todo(db, todo)
