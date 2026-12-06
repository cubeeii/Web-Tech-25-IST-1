"""Persistence operations for user accounts."""

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import User


class UserRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def get_by_id(self, user_id: int) -> User | None:
        return self._session.get(User, user_id)

    def get_by_email(self, email: str) -> User | None:
        statement = select(User).where(func.lower(User.email) == email.casefold())
        return self._session.scalar(statement)

    def create(self, email: str, full_name: str, password_hash: str) -> User:
        user = User(
            email=email,
            full_name=full_name,
            password_hash=password_hash,
            role="member",
            is_active=True,
        )
        self._session.add(user)
        self._session.flush()
        return user
