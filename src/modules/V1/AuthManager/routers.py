from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_axentra_db
from app.project_schemas import APIResponse
from .api_docs import auth_handler
from .controller import AuthController
from .schemas import (
    AuthStatusResponse,
    AuthTokenResponse,
    UserLoginRequest,
    UserRegisterRequest,
    UserResponse,
)
from .services import AuthService, InvalidCredentialsError

router = APIRouter(prefix="/auth", tags=["Auth"])
_bearer_scheme = HTTPBearer(auto_error=False)


async def get_current_user(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(_bearer_scheme),
    db: AsyncSession = Depends(get_axentra_db),
) -> UserResponse:
    """FastAPI dependency that validates the Bearer JWT and returns the current user."""
    if not credentials or not credentials.credentials:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required",
        )
    try:
        return await AuthService.get_user_from_token(db, credentials.credentials)
    except InvalidCredentialsError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=str(exc),
        ) from exc


@router.get(
    "/status",
    status_code=status.HTTP_200_OK,
    response_model=APIResponse[AuthStatusResponse],
    summary=auth_handler["STATUS"]["summary"],
    description=auth_handler["STATUS"]["description"],
)
async def get_auth_status(db: AsyncSession = Depends(get_axentra_db)):
    return await AuthController.get_status(db)


@router.post(
    "/register",
    status_code=status.HTTP_201_CREATED,
    response_model=APIResponse[AuthTokenResponse],
    summary=auth_handler["REGISTER"]["summary"],
    description=auth_handler["REGISTER"]["description"],
)
async def register_user(
    data: UserRegisterRequest,
    db: AsyncSession = Depends(get_axentra_db),
):
    return await AuthController.register(db, data)


@router.post(
    "/login",
    status_code=status.HTTP_200_OK,
    response_model=APIResponse[AuthTokenResponse],
    summary=auth_handler["LOGIN"]["summary"],
    description=auth_handler["LOGIN"]["description"],
)
async def login_user(
    data: UserLoginRequest,
    db: AsyncSession = Depends(get_axentra_db),
):
    return await AuthController.login(db, data)


@router.get(
    "/me",
    status_code=status.HTTP_200_OK,
    response_model=APIResponse[UserResponse],
    summary=auth_handler["ME"]["summary"],
    description=auth_handler["ME"]["description"],
)
async def get_me(current_user: UserResponse = Depends(get_current_user)):
    return await AuthController.get_me(current_user)
