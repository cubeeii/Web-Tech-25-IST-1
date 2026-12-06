"""Author domain rules and transaction boundaries."""

from __future__ import annotations

from typing import Any

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.errors import ApiError
from app.repositories.authors import AuthorRepository
from app.schemas.authors import AuthorCreate, AuthorUpdate
from app.schemas.common import PageParams


class AuthorService:
    """Apply author-domain validation and commit repository operations."""

    def __init__(self, session: Session) -> None:
        self._session = session
        self._authors = AuthorRepository(session)

    def list(self, pagination: PageParams, q: str | None) -> dict[str, Any]:
        return self._authors.list(pagination, q)

    def get(self, author_id: int) -> dict[str, Any]:
        author = self._authors.get(author_id)
        if author is None:
            raise self._not_found(author_id)
        return self._authors.to_dict(author)

    def create(self, payload: AuthorCreate) -> dict[str, Any]:
        if self._authors.name_exists(payload.name):
            raise self._duplicate_name(payload.name)
        try:
            author = self._authors.create(payload)
            self._session.commit()
        except IntegrityError as exc:
            self._session.rollback()
            raise self._duplicate_name(payload.name) from exc
        return self._authors.to_dict(author)

    def update(self, author_id: int, payload: AuthorUpdate) -> dict[str, Any]:
        author = self._authors.get(author_id)
        if author is None:
            raise self._not_found(author_id)
        changes = payload.model_dump(exclude_unset=True)
        if "name" in changes and self._authors.name_exists(changes["name"]):
            if changes["name"].casefold() != author.name.casefold():
                raise self._duplicate_name(changes["name"])
        try:
            self._authors.update(author, changes)
            self._session.commit()
        except IntegrityError as exc:
            self._session.rollback()
            raise self._duplicate_name(changes.get("name", author.name)) from exc
        return self._authors.to_dict(author)

    def delete(self, author_id: int) -> None:
        author = self._authors.get(author_id)
        if author is None:
            raise self._not_found(author_id)
        if self._authors.has_books(author_id):
            raise ApiError(
                409,
                "author_has_books",
                "Delete or reassign this author's books first",
                {"field": "id", "author_id": author_id},
            )
        self._authors.delete(author)
        self._session.commit()

    @staticmethod
    def _not_found(author_id: int) -> ApiError:
        return ApiError(404, "author_not_found", f"Author {author_id} was not found")

    @staticmethod
    def _duplicate_name(name: str) -> ApiError:
        return ApiError(
            409,
            "duplicate_author",
            "An author with this name already exists",
            {"field": "name", "name": name},
        )
