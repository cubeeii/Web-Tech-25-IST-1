"""Book persistence and query operations."""

from __future__ import annotations

from typing import Any

from app.core.errors import ApiError
from app.repositories.store import InMemoryStore
from app.schemas.books import BookCreate, BookSort, BookUpdate
from app.schemas.common import PageParams

SortKey = BookSort


class BookRepository:
    """Repository backed by an injected in-memory store."""

    def __init__(self, store: InMemoryStore) -> None:
        self._store = store

    def list(
        self,
        pagination: PageParams,
        q: str | None,
        genre: str | None,
        available_only: bool,
        sort: SortKey,
    ) -> dict[str, Any]:
        books = list(self._store.books.values())
        if q:
            needle = q.casefold().strip()
            books = [
                book
                for book in books
                if needle in book["title"].casefold()
                or needle
                in self._store.authors.get(book["author_id"], {}).get("name", "").casefold()
            ]
        if genre:
            books = [book for book in books if book["genre"] == genre]
        if available_only:
            books = [book for book in books if book["available"]]
        books = self._sort(books, sort)
        total = len(books)
        start = (pagination.page - 1) * pagination.size
        return {
            "items": books[start : start + pagination.size],
            "total": total,
            "page": pagination.page,
            "size": pagination.size,
        }

    @staticmethod
    def _sort(books: list[dict[str, Any]], sort: SortKey) -> list[dict[str, Any]]:
        keys = sort.split(",")
        for key in reversed(keys):
            descending = key.startswith("-")
            field = key.removeprefix("-")
            books.sort(
                key=lambda book: (
                    book[field] if isinstance(book[field], int) else str(book[field]).casefold()
                ),
                reverse=descending,
            )
        return books

    def get(self, book_id: int) -> dict[str, Any]:
        book = self._store.books.get(book_id)
        if book is None:
            raise ApiError(404, "book_not_found", f"Book {book_id} was not found")
        return book

    def create(self, payload: BookCreate) -> dict[str, Any]:
        with self._store.lock:
            if payload.author_id not in self._store.authors:
                raise ApiError(
                    404,
                    "author_not_found",
                    f"Author {payload.author_id} was not found",
                    {"field": "author_id"},
                )
            if self._isbn_exists(payload.isbn):
                raise ApiError(
                    409,
                    "duplicate_isbn",
                    "A book with this ISBN already exists",
                    {"field": "isbn", "isbn": payload.isbn},
                )
            book_id = self._store.next_book_id
            self._store.next_book_id += 1
            book = {"id": book_id, **payload.model_dump(), "internal_revision": 1}
            self._store.books[book_id] = book
            return book

    def update(self, book_id: int, payload: BookUpdate) -> dict[str, Any]:
        with self._store.lock:
            book = self.get(book_id)
            changes = payload.model_dump(exclude_unset=True)
            if "author_id" in changes and changes["author_id"] not in self._store.authors:
                raise ApiError(
                    404,
                    "author_not_found",
                    f"Author {changes['author_id']} was not found",
                    {"field": "author_id"},
                )
            if (
                "isbn" in changes
                and changes["isbn"] != book["isbn"]
                and self._isbn_exists(changes["isbn"], excluding_id=book_id)
            ):
                raise ApiError(
                    409,
                    "duplicate_isbn",
                    "A book with this ISBN already exists",
                    {"field": "isbn", "isbn": changes["isbn"]},
                )
            book.update(changes)
            book["internal_revision"] += 1
            return book

    def delete(self, book_id: int) -> None:
        with self._store.lock:
            self.get(book_id)
            del self._store.books[book_id]

    def by_author(self, author_id: int) -> list[dict[str, Any]]:
        return [book for book in self._store.books.values() if book["author_id"] == author_id]

    def _isbn_exists(self, isbn: str, excluding_id: int | None = None) -> bool:
        return any(
            book["isbn"] == isbn and book["id"] != excluding_id
            for book in self._store.books.values()
        )
