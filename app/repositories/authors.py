"""SQL-only author persistence and query operations."""

from __future__ import annotations

from typing import Any

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import Author, Book
from app.schemas.authors import AuthorCreate, AuthorUpdate
from app.schemas.common import PageParams


class AuthorRepository:
    """Execute author persistence statements without business decisions."""

    def __init__(self, session: Session) -> None:
        self._session = session

    def list(self, pagination: PageParams, q: str | None) -> dict[str, Any]:
        """Search and paginate author rows in SQL."""

        statement = select(Author)
        count_statement = select(func.count(Author.id))
        if q:
            condition = Author.name.ilike(f"%{q.strip()}%")
            statement = statement.where(condition)
            count_statement = count_statement.where(condition)
        total = int(self._session.scalar(count_statement) or 0)
        items = self._session.scalars(
            statement.order_by(Author.name, Author.id)
            .offset((pagination.page - 1) * pagination.size)
            .limit(pagination.size)
        ).all()
        return {
            "items": [self.to_dict(author) for author in items],
            "total": total,
            "page": pagination.page,
            "size": pagination.size,
        }

    def get(self, author_id: int) -> Author | None:
        """Load a single author row."""

        return self._session.get(Author, author_id)

    def name_exists(self, name: str) -> bool:
        """Return whether a normalized author name is already in use."""

        statement = select(Author.id).where(func.lower(Author.name) == name.casefold()).limit(1)
        return self._session.scalar(statement) is not None

    def create(self, payload: AuthorCreate) -> Author:
        """Add a new author row to the request transaction."""

        author = Author(**payload.model_dump())
        self._session.add(author)
        self._session.flush()
        return author

    def update(self, author: Author, changes: dict[str, Any]) -> Author:
        """Apply the already validated partial update."""

        for field, value in changes.items():
            setattr(author, field, value)
        self._session.flush()
        return author

    def delete(self, author: Author) -> None:
        """Stage deletion; author/book conflicts are checked by the service."""

        self._session.delete(author)

    def has_books(self, author_id: int) -> bool:
        """Return whether the author has catalog titles."""

        statement = select(Book.id).where(Book.author_id == author_id).limit(1)
        return self._session.scalar(statement) is not None

    @staticmethod
    def to_dict(author: Author) -> dict[str, Any]:
        return {
            "id": author.id,
            "name": author.name,
            "biography": author.biography,
            "birth_year": author.birth_year,
            "nationality": author.nationality,
        }
