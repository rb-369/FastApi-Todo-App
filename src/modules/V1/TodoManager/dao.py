from typing import List, Optional
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from .models import Todo
from .schemas import TodoCreate, TodoPatchUpdate, TodoPutUpdate


class TodoDAO:
    """Data Access Object for Todo database operations."""

    @staticmethod
    async def create_todo(db: AsyncSession, todo_data: TodoCreate) -> Todo:
        todo_obj = Todo(**todo_data.model_dump())
        db.add(todo_obj)
        await db.commit()
        await db.refresh(todo_obj)
        return todo_obj

    @staticmethod
    async def get_all_todos(
        db: AsyncSession,
        skip: int = 0,
        limit: int = 100,
        is_completed: Optional[bool] = None,
    ) -> List[Todo]:
        query = select(Todo)
        if is_completed is not None:
            query = query.where(Todo.is_completed == is_completed)
        query = query.order_by(Todo.id.asc()).offset(skip).limit(limit)
        result = await db.execute(query)
        return list(result.scalars().all())

    @staticmethod
    async def get_todo_by_id(db: AsyncSession, todo_id: int) -> Optional[Todo]:
        query = select(Todo).where(Todo.id == todo_id)
        result = await db.execute(query)
        return result.scalar_one_or_none()

    @staticmethod
    async def replace_todo(
        db: AsyncSession,
        todo_obj: Todo,
        todo_data: TodoPutUpdate,
    ) -> Todo:
        for field, value in todo_data.model_dump().items():
            setattr(todo_obj, field, value)
        await db.commit()
        await db.refresh(todo_obj)
        return todo_obj

    @staticmethod
    async def update_todo_partial(
        db: AsyncSession,
        todo_obj: Todo,
        update_data: TodoPatchUpdate,
    ) -> Todo:
        updates = update_data.model_dump(exclude_unset=True)
        for field, value in updates.items():
            setattr(todo_obj, field, value)
        await db.commit()
        await db.refresh(todo_obj)
        return todo_obj

    @staticmethod
    async def delete_todo(db: AsyncSession, todo_obj: Todo) -> None:
        await db.delete(todo_obj)
        await db.commit()
