from typing import List, Optional
from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.project_schemas import APIResponse
from .schemas import (
    TodoCreate,
    TodoPatchUpdate,
    TodoPriority,
    TodoPutUpdate,
    TodoResponse,
    TodoSummaryResponse,
)
from .services import TodoNotFoundError, TodoService


class TodoController:
    """Controller bridging Todo routers and services."""

    @staticmethod
    async def create_todo(
        db: AsyncSession,
        todo_data: TodoCreate,
        user_id: int,
    ) -> APIResponse[TodoResponse]:
        todo = await TodoService.create_todo(db, todo_data, user_id=user_id)
        return APIResponse.success(
            message="Todo created successfully",
            data=todo,
            code=status.HTTP_201_CREATED,
        )

    @staticmethod
    async def list_todos(
        db: AsyncSession,
        user_id: int,
        skip: int = 0,
        limit: int = 100,
        is_completed: Optional[bool] = None,
        priority: Optional[TodoPriority] = None,
    ) -> APIResponse[List[TodoResponse]]:
        todos = await TodoService.list_todos(
            db,
            user_id=user_id,
            skip=skip,
            limit=limit,
            is_completed=is_completed,
            priority=priority,
        )
        return APIResponse.success(
            message="Todos fetched successfully",
            data=todos,
            code=status.HTTP_200_OK,
        )

    @staticmethod
    async def get_summary(
        db: AsyncSession,
        user_id: int,
    ) -> APIResponse[TodoSummaryResponse]:
        summary = await TodoService.get_summary(db, user_id=user_id)
        return APIResponse.success(
            message="Todo summary fetched successfully",
            data=summary,
            code=status.HTTP_200_OK,
        )

    @staticmethod
    async def get_todo(
        db: AsyncSession,
        todo_id: int,
        user_id: int,
    ) -> APIResponse[TodoResponse]:
        try:
            todo = await TodoService.get_todo(db, todo_id, user_id=user_id)
        except TodoNotFoundError as exc:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=str(exc),
            ) from exc
        return APIResponse.success(
            message="Todo fetched successfully",
            data=todo,
            code=status.HTTP_200_OK,
        )

    @staticmethod
    async def replace_todo(
        db: AsyncSession,
        todo_id: int,
        todo_data: TodoPutUpdate,
        user_id: int,
    ) -> APIResponse[TodoResponse]:
        try:
            todo = await TodoService.replace_todo(db, todo_id, todo_data, user_id=user_id)
        except TodoNotFoundError as exc:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=str(exc),
            ) from exc
        return APIResponse.success(
            message="Todo replaced successfully",
            data=todo,
            code=status.HTTP_200_OK,
        )

    @staticmethod
    async def update_todo_partial(
        db: AsyncSession,
        todo_id: int,
        update_data: TodoPatchUpdate,
        user_id: int,
    ) -> APIResponse[TodoResponse]:
        try:
            todo = await TodoService.update_todo_partial(db, todo_id, update_data, user_id=user_id)
        except TodoNotFoundError as exc:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=str(exc),
            ) from exc
        return APIResponse.success(
            message="Todo updated successfully",
            data=todo,
            code=status.HTTP_200_OK,
        )

    @staticmethod
    async def delete_todo(
        db: AsyncSession,
        todo_id: int,
        user_id: int,
    ) -> APIResponse[dict]:
        try:
            await TodoService.delete_todo(db, todo_id, user_id=user_id)
        except TodoNotFoundError as exc:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=str(exc),
            ) from exc
        return APIResponse.success(
            message="Todo deleted successfully",
            data={"id": todo_id},
            code=status.HTTP_200_OK,
        )
