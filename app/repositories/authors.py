"""Author persistence and query operations."""

from __future__ import annotations

from typing import Any

from app.core.errors import ApiError
from app.repositories.store import InMemoryStore
from app.schemas.authors import AuthorCreate, AuthorUpdate
from app.schemas.common import PageParams


class AuthorRepository:
    """Repository backed by the same injected store as books."""

    def __init__(self, store: InMemoryStore) -> None:
        self._store = store

    def list(self, pagination: PageParams, q: str | None) -> dict[str, Any]:
        authors = list(self._store.authors.values())
        if q:
            needle = q.casefold().strip()
            authors = [author for author in authors if needle in author["name"].casefold()]
        authors.sort(key=lambda author: author["name"].casefold())
        total = len(authors)
        start = (pagination.page - 1) * pagination.size
        return {
            "items": authors[start : start + pagination.size],
            "total": total,
            "page": pagination.page,
            "size": pagination.size,
        }

    def get(self, author_id: int) -> dict[str, Any]:
        author = self._store.authors.get(author_id)
        if author is None:
            raise ApiError(404, "author_not_found", f"Author {author_id} was not found")
        return author

    def create(self, payload: AuthorCreate) -> dict[str, Any]:
        with self._store.lock:
            if self._name_exists(payload.name):
                raise ApiError(
                    409,
                    "duplicate_author",
                    "An author with this name already exists",
                    {"field": "name", "name": payload.name},
                )
            author_id = self._store.next_author_id
            self._store.next_author_id += 1
            author = {"id": author_id, **payload.model_dump(), "internal_revision": 1}
            self._store.authors[author_id] = author
            return author

    def update(self, author_id: int, payload: AuthorUpdate) -> dict[str, Any]:
        with self._store.lock:
            author = self.get(author_id)
            changes = payload.model_dump(exclude_unset=True)
            if "name" in changes and self._name_exists(changes["name"], excluding_id=author_id):
                raise ApiError(
                    409,
                    "duplicate_author",
                    "An author with this name already exists",
                    {"field": "name", "name": changes["name"]},
                )
            author.update(changes)
            author["internal_revision"] += 1
            return author

    def delete(self, author_id: int) -> None:
        with self._store.lock:
            self.get(author_id)
            if any(book["author_id"] == author_id for book in self._store.books.values()):
                raise ApiError(
                    409,
                    "author_has_books",
                    "Delete or reassign this author's books first",
                    {"field": "id", "author_id": author_id},
                )
            del self._store.authors[author_id]

    def _name_exists(self, name: str, excluding_id: int | None = None) -> bool:
        normalized = name.casefold()
        return any(
            author["name"].casefold() == normalized and author["id"] != excluding_id
            for author in self._store.authors.values()
        )
