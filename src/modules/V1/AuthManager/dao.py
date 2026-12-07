from typing import Optional
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from .models import User


class UserDAO:
    """Data Access Object for User database operations."""

    @staticmethod
    async def get_by_email(db: AsyncSession, email: str) -> Optional[User]:
        query = select(User).where(User.email == email.lower().strip())
        result = await db.execute(query)
        return result.scalar_one_or_none()

    @staticmethod
    async def get_by_id(db: AsyncSession, user_id: int) -> Optional[User]:
        query = select(User).where(User.id == user_id)
        result = await db.execute(query)
        return result.scalar_one_or_none()

    @staticmethod
    async def has_any_user(db: AsyncSession) -> bool:
        query = select(func.count(User.id))
        result = await db.execute(query)
        count = result.scalar_one() or 0
        return count > 0

    @staticmethod
    async def create_user(
        db: AsyncSession,
        email: str,
        hashed_password: str,
    ) -> User:
        user = User(
            email=email.lower().strip(),
            hashed_password=hashed_password,
        )
        db.add(user)
        await db.commit()
        await db.refresh(user)
        return user
