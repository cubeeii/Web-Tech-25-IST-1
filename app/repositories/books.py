"""SQL-only book persistence and query operations."""

from __future__ import annotations

from typing import Any

from sqlalchemy import Select, distinct, func, or_, select
from sqlalchemy.orm import Session, selectinload

from app.models import Author, Book, BookGenre, Genre, Loan
from app.schemas.books import BookCreate, BookSort, BookUpdate
from app.schemas.common import PageParams


class BookRepository:
    """Perform SQL statements for books without applying business rules."""

    def __init__(self, session: Session) -> None:
        self._session = session

    def list(
        self,
        pagination: PageParams,
        q: str | None,
        genre: str | None,
        available_only: bool,
        sort: BookSort,
    ) -> dict[str, Any]:
        """Filter, sort, count and paginate in PostgreSQL, eager-loading genre links."""

        statement = select(Book).options(
            selectinload(Book.genre_links).selectinload(BookGenre.genre)
        )
        count_statement = select(func.count(distinct(Book.id))).select_from(Book)
        if q:
            statement = statement.join(Book.author)
            count_statement = count_statement.join(Book.author)
            condition = or_(Book.title.ilike(f"%{q.strip()}%"), Author.name.ilike(f"%{q.strip()}%"))
            statement = statement.where(condition)
            count_statement = count_statement.where(condition)
        if genre:
            if genre == "other":
                condition = ~Book.genre_links.any()
            else:
                condition = Book.genre_links.any(BookGenre.genre.has(Genre.slug == genre))
            statement = statement.where(condition)
            count_statement = count_statement.where(condition)
        if available_only:
            statement = statement.where(Book.available_copies > 0)
            count_statement = count_statement.where(Book.available_copies > 0)

        statement = statement.order_by(*self._sort_expressions(sort), Book.id.asc())
        total = int(self._session.scalar(count_statement) or 0)
        items = self._session.scalars(
            statement.offset((pagination.page - 1) * pagination.size).limit(pagination.size)
        ).unique().all()
        return {
            "items": [self.to_dict(book) for book in items],
            "total": total,
            "page": pagination.page,
            "size": pagination.size,
        }

    @staticmethod
    def _sort_expressions(sort: BookSort) -> list[Any]:
        """Map the validated public sort contract to safe SQL column expressions."""

        fields = {
            "title": Book.title,
            "published_year": Book.published_year,
            "pages": Book.pages,
            "genre": (
                select(Genre.slug)
                .join(BookGenre, BookGenre.genre_id == Genre.id)
                .where(BookGenre.book_id == Book.id)
                .order_by(Genre.slug)
                .limit(1)
                .scalar_subquery()
            ),
        }
        expressions: list[Any] = []
        for item in sort.split(","):
            descending = item.startswith("-")
            expression = fields[item.removeprefix("-")]
            expressions.append(expression.desc() if descending else expression.asc())
        return expressions

    def get(self, book_id: int) -> Book | None:
        """Fetch one book with all related genre rows in one bounded eager load."""

        return self._session.scalar(
            select(Book)
            .options(selectinload(Book.genre_links).selectinload(BookGenre.genre))
            .where(Book.id == book_id)
        )

    def isbn_exists(self, isbn: str, excluding_id: int | None = None) -> bool:
        """Return whether another record owns this unique ISBN."""

        statement: Select[tuple[int]] = select(Book.id).where(Book.isbn == isbn)
        if excluding_id is not None:
            statement = statement.where(Book.id != excluding_id)
        return self._session.scalar(statement.limit(1)) is not None

    def get_genre(self, slug: str) -> Genre | None:
        """Find a normalized genre row by its public slug."""

        return self._session.scalar(select(Genre).where(Genre.slug == slug))

    def create(self, payload: BookCreate, genre: Genre | None) -> Book:
        """Insert the book and its optional normalized genre relation."""

        copies = 1 if payload.available else 0
        book = Book(
            author_id=payload.author_id,
            title=payload.title,
            isbn=payload.isbn,
            published_year=payload.published_year,
            pages=payload.pages,
            total_copies=1,
            available_copies=copies,
        )
        self._session.add(book)
        self._session.flush()
        if genre is not None:
            book.genre_links.append(BookGenre(genre=genre))
            self._session.flush()
        return book

    def update(self, book: Book, changes: dict[str, Any], genre: Genre | None) -> Book:
        """Apply already-validated values and synchronize the API's single-genre view."""

        for field in ("title", "author_id", "isbn", "published_year", "pages"):
            if field in changes:
                setattr(book, field, changes[field])
        if "available" in changes:
            book.available_copies = book.total_copies if changes["available"] else 0
        if genre is not None or changes.get("genre") == "other":
            book.genre_links.clear()
            if genre is not None:
                book.genre_links.append(BookGenre(genre=genre))
        self._session.flush()
        return book

    def delete(self, book: Book) -> None:
        """Delete a book; related-loan protection is handled by its service."""

        self._session.delete(book)

    def by_author(self, author_id: int) -> list[dict[str, Any]]:
        """Return an author's books with genre rows eager-loaded."""

        statement = (
            select(Book)
            .where(Book.author_id == author_id)
            .options(selectinload(Book.genre_links).selectinload(BookGenre.genre))
            .order_by(Book.title, Book.id)
        )
        return [self.to_dict(book) for book in self._session.scalars(statement).unique().all()]

    def has_loans(self, book_id: int) -> bool:
        """Check whether historical loans prevent destructive deletion."""

        statement = select(Loan.id).where(Loan.book_id == book_id).limit(1)
        return self._session.scalar(statement) is not None

    @staticmethod
    def to_dict(book: Book) -> dict[str, Any]:
        genres = sorted(link.genre.slug for link in book.genre_links)
        return {
            "id": book.id,
            "title": book.title,
            "author_id": book.author_id,
            "isbn": book.isbn,
            "genre": genres[0] if genres else "other",
            "published_year": book.published_year,
            "pages": book.pages,
            "available": book.available,
        }
