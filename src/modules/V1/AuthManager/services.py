import hashlib
import hmac
import os
from datetime import datetime, timedelta, timezone

import jwt
from sqlalchemy.ext.asyncio import AsyncSession

from app.settings import get_settings
from .dao import UserDAO
from .schemas import (
    AuthStatusResponse,
    AuthTokenResponse,
    UserLoginRequest,
    UserRegisterRequest,
    UserResponse,
)


class EmailAlreadyExistsError(Exception):
    """Raised when registering an email that is already taken."""


class InvalidCredentialsError(Exception):
    """Raised when login credentials or bearer token are invalid."""


def _get_jwt_secret() -> str:
    settings = get_settings()
    return settings.security.jwt_secret or "local-dev-jwt-secret-change-in-env"


def _hash_password(password: str) -> str:
    salt = os.urandom(16)
    derived = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, 100_000)
    return f"{salt.hex()}:{derived.hex()}"


def _verify_password(password: str, stored_hash: str) -> bool:
    try:
        salt_hex, hash_hex = stored_hash.split(":", 1)
        salt = bytes.fromhex(salt_hex)
        expected = bytes.fromhex(hash_hex)
    except ValueError:
        return False
    derived = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, 100_000)
    return hmac.compare_digest(derived, expected)


def _create_access_token(user_id: int, email: str) -> str:
    settings = get_settings()
    now = datetime.now(timezone.utc)
    expire_minutes = settings.security.access_token_expire_minutes or 60 * 24
    payload = {
        "sub": str(user_id),
        "email": email,
        "iat": now,
        "exp": now + timedelta(minutes=expire_minutes),
    }
    return jwt.encode(
        payload,
        _get_jwt_secret(),
        algorithm=settings.security.jwt_algorithm or "HS384",
    )


class AuthService:
    """Business logic layer for authentication."""

    @staticmethod
    async def get_auth_status(db: AsyncSession) -> AuthStatusResponse:
        has_users = await UserDAO.has_any_user(db)
        return AuthStatusResponse(has_users=has_users)

    @staticmethod
    async def register(
        db: AsyncSession,
        data: UserRegisterRequest,
    ) -> AuthTokenResponse:
        existing = await UserDAO.get_by_email(db, data.email)
        if existing:
            raise EmailAlreadyExistsError("An account with this email already exists")

        user = await UserDAO.create_user(
            db,
            email=data.email,
            hashed_password=_hash_password(data.password),
        )
        token = _create_access_token(user.id, user.email)
        return AuthTokenResponse(
            access_token=token,
            user=UserResponse.model_validate(user),
        )

    @staticmethod
    async def login(
        db: AsyncSession,
        data: UserLoginRequest,
    ) -> AuthTokenResponse:
        user = await UserDAO.get_by_email(db, data.email)
        if not user or not _verify_password(data.password, user.hashed_password):
            raise InvalidCredentialsError("Invalid email or password")

        token = _create_access_token(user.id, user.email)
        return AuthTokenResponse(
            access_token=token,
            user=UserResponse.model_validate(user),
        )

    @staticmethod
    async def get_user_from_token(db: AsyncSession, token: str) -> UserResponse:
        settings = get_settings()
        try:
            payload = jwt.decode(
                token,
                _get_jwt_secret(),
                algorithms=[settings.security.jwt_algorithm or "HS384"],
            )
            user_id = int(payload.get("sub"))
        except (jwt.InvalidTokenError, TypeError, ValueError) as exc:
            raise InvalidCredentialsError("Invalid or expired authentication token") from exc

        user = await UserDAO.get_by_id(db, user_id)
        if not user:
            raise InvalidCredentialsError("User account no longer exists")
        return UserResponse.model_validate(user)
