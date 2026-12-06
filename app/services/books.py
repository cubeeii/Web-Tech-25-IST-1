"""Book domain rules and transaction boundaries."""

from __future__ import annotations

from typing import Any

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.errors import ApiError
from app.models import Genre
from app.repositories.authors import AuthorRepository
from app.repositories.books import BookRepository
from app.schemas.books import BookCreate, BookSort, BookUpdate
from app.schemas.common import PageParams


class BookService:
    """Apply book-domain validation and commit repository operations."""

    def __init__(self, session: Session) -> None:
        self._session = session
        self._books = BookRepository(session)
        self._authors = AuthorRepository(session)

    def list(
        self,
        pagination: PageParams,
        q: str | None,
        genre: str | None,
        available_only: bool,
        sort: BookSort,
    ) -> dict[str, Any]:
        return self._books.list(pagination, q, genre, available_only, sort)

    def get(self, book_id: int) -> dict[str, Any]:
        book = self._books.get(book_id)
        if book is None:
            raise ApiError(404, "book_not_found", f"Book {book_id} was not found")
        return self._books.to_dict(book)

    def create(self, payload: BookCreate) -> dict[str, Any]:
        self._require_author(payload.author_id)
        if self._books.isbn_exists(payload.isbn):
            raise self._duplicate_isbn(payload.isbn)
        genre = self._resolve_genre(payload.genre)
        try:
            book = self._books.create(payload, genre)
            self._session.commit()
        except IntegrityError as exc:
            self._session.rollback()
            raise self._duplicate_isbn(payload.isbn) from exc
        return self._books.to_dict(book)

    def update(self, book_id: int, payload: BookUpdate) -> dict[str, Any]:
        book = self._books.get(book_id)
        if book is None:
            raise ApiError(404, "book_not_found", f"Book {book_id} was not found")
        changes = payload.model_dump(exclude_unset=True)
        if "author_id" in changes:
            self._require_author(changes["author_id"])
        if "isbn" in changes and changes["isbn"] != book.isbn:
            if self._books.isbn_exists(changes["isbn"], excluding_id=book_id):
                raise self._duplicate_isbn(changes["isbn"])
        genre: Genre | None = None
        if "genre" in changes:
            genre = self._resolve_genre(changes["genre"])
        try:
            self._books.update(book, changes, genre)
            self._session.commit()
        except IntegrityError as exc:
            self._session.rollback()
            raise self._duplicate_isbn(changes.get("isbn", book.isbn)) from exc
        return self._books.to_dict(book)

    def delete(self, book_id: int) -> None:
        book = self._books.get(book_id)
        if book is None:
            raise ApiError(404, "book_not_found", f"Book {book_id} was not found")
        if self._books.has_loans(book_id):
            raise ApiError(
                409,
                "book_has_loans",
                "A book with loan history cannot be deleted",
                {"field": "id"},
            )
        self._books.delete(book)
        self._session.commit()

    def by_author(self, author_id: int) -> list[dict[str, Any]]:
        self._require_author(author_id)
        return self._books.by_author(author_id)

    def _require_author(self, author_id: int) -> None:
        if self._authors.get(author_id) is None:
            raise ApiError(
                404,
                "author_not_found",
                f"Author {author_id} was not found",
                {"field": "author_id"},
            )

    def _resolve_genre(self, slug: str) -> Genre | None:
        if slug == "other":
            return None
        genre = self._books.get_genre(slug)
        if genre is None:
            raise ApiError(
                422,
                "unknown_genre",
                "Genre is not present in the genre catalog",
                {"field": "genre"},
            )
        return genre

    @staticmethod
    def _duplicate_isbn(isbn: str) -> ApiError:
        return ApiError(
            409,
            "duplicate_isbn",
            "A book with this ISBN already exists",
            {"field": "isbn", "isbn": isbn},
        )
