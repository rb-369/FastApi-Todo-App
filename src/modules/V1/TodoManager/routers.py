from typing import List, Optional
from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_axentra_db
from app.project_schemas import APIResponse
from .api_docs import todos_handler
from .controller import TodoController
from .schemas import TodoCreate, TodoPatchUpdate, TodoPutUpdate, TodoResponse

router = APIRouter(prefix="/todos", tags=["Todos"])


@router.post(
    "/",
    status_code=status.HTTP_201_CREATED,
    response_model=APIResponse[TodoResponse],
    summary=todos_handler["POST"]["summary"],
    description=todos_handler["POST"]["description"],
    openapi_extra=todos_handler["POST"]["openapi_extra"],
)
async def create_todo(
    todo_data: TodoCreate,
    db: AsyncSession = Depends(get_axentra_db),
):
    return await TodoController.create_todo(db, todo_data)


@router.get(
    "/",
    status_code=status.HTTP_200_OK,
    response_model=APIResponse[List[TodoResponse]],
    summary=todos_handler["GET_ALL"]["summary"],
    description=todos_handler["GET_ALL"]["description"],
    openapi_extra=todos_handler["GET_ALL"]["openapi_extra"],
)
async def list_todos(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=500),
    is_completed: Optional[bool] = Query(None),
    db: AsyncSession = Depends(get_axentra_db),
):
    return await TodoController.list_todos(
        db,
        skip=skip,
        limit=limit,
        is_completed=is_completed,
    )


@router.get(
    "/{todo_id}",
    status_code=status.HTTP_200_OK,
    response_model=APIResponse[TodoResponse],
    summary=todos_handler["GET_ONE"]["summary"],
    description=todos_handler["GET_ONE"]["description"],
    openapi_extra=todos_handler["GET_ONE"]["openapi_extra"],
)
async def get_todo(
    todo_id: int,
    db: AsyncSession = Depends(get_axentra_db),
):
    return await TodoController.get_todo(db, todo_id)


@router.put(
    "/{todo_id}",
    status_code=status.HTTP_200_OK,
    response_model=APIResponse[TodoResponse],
    summary=todos_handler["PUT"]["summary"],
    description=todos_handler["PUT"]["description"],
    openapi_extra=todos_handler["PUT"]["openapi_extra"],
)
async def replace_todo(
    todo_id: int,
    todo_data: TodoPutUpdate,
    db: AsyncSession = Depends(get_axentra_db),
):
    return await TodoController.replace_todo(db, todo_id, todo_data)


@router.patch(
    "/{todo_id}",
    status_code=status.HTTP_200_OK,
    response_model=APIResponse[TodoResponse],
    summary=todos_handler["PATCH"]["summary"],
    description=todos_handler["PATCH"]["description"],
    openapi_extra=todos_handler["PATCH"]["openapi_extra"],
)
async def update_todo_partial(
    todo_id: int,
    update_data: TodoPatchUpdate,
    db: AsyncSession = Depends(get_axentra_db),
):
    return await TodoController.update_todo_partial(db, todo_id, update_data)


@router.delete(
    "/{todo_id}",
    status_code=status.HTTP_200_OK,
    response_model=APIResponse[dict],
    summary=todos_handler["DELETE"]["summary"],
    description=todos_handler["DELETE"]["description"],
    openapi_extra=todos_handler["DELETE"]["openapi_extra"],
)
async def delete_todo(
    todo_id: int,
    db: AsyncSession = Depends(get_axentra_db),
):
    return await TodoController.delete_todo(db, todo_id)
