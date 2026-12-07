from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.project_schemas import APIResponse
from .schemas import (
    AuthStatusResponse,
    AuthTokenResponse,
    UserLoginRequest,
    UserRegisterRequest,
    UserResponse,
)
from .services import (
    AuthService,
    EmailAlreadyExistsError,
    InvalidCredentialsError,
)


class AuthController:
    """Controller bridging Auth routers and services."""

    @staticmethod
    async def get_status(db: AsyncSession) -> APIResponse[AuthStatusResponse]:
        result = await AuthService.get_auth_status(db)
        return APIResponse.success(
            message="Auth status fetched successfully",
            data=result,
            code=status.HTTP_200_OK,
        )

    @staticmethod
    async def register(
        db: AsyncSession,
        data: UserRegisterRequest,
    ) -> APIResponse[AuthTokenResponse]:
        try:
            result = await AuthService.register(db, data)
        except EmailAlreadyExistsError as exc:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=str(exc),
            ) from exc
        return APIResponse.success(
            message="Account created successfully",
            data=result,
            code=status.HTTP_201_CREATED,
        )

    @staticmethod
    async def login(
        db: AsyncSession,
        data: UserLoginRequest,
    ) -> APIResponse[AuthTokenResponse]:
        try:
            result = await AuthService.login(db, data)
        except InvalidCredentialsError as exc:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail=str(exc),
            ) from exc
        return APIResponse.success(
            message="Logged in successfully",
            data=result,
            code=status.HTTP_200_OK,
        )

    @staticmethod
    async def get_me(user: UserResponse) -> APIResponse[UserResponse]:
        return APIResponse.success(
            message="Current user fetched successfully",
            data=user,
            code=status.HTTP_200_OK,
        )
