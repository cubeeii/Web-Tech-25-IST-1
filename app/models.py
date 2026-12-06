"""SQLAlchemy 2.x models for the normalized BookNest schema."""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
    func,
    text,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class Base(DeclarativeBase):
    """Metadata root used by Alembic migrations."""


class Author(Base):
    __tablename__ = "authors"
    __table_args__ = (
        UniqueConstraint("name", name="uq_authors_name"),
        CheckConstraint("length(trim(name)) >= 2", name="ck_authors_name_nonblank"),
        CheckConstraint(
            "birth_year IS NULL OR birth_year BETWEEN 1000 AND 2100",
            name="ck_authors_birth_year",
        ),
        CheckConstraint(
            "nationality IS NULL OR length(trim(nationality)) >= 2",
            name="ck_authors_nationality_nonblank",
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    biography: Mapped[str] = mapped_column(
        String(2000), nullable=False, default="", server_default=""
    )
    birth_year: Mapped[int | None] = mapped_column(Integer)
    nationality: Mapped[str | None] = mapped_column(String(80))
    books: Mapped[list[Book]] = relationship(back_populates="author", lazy="selectin")


class Genre(Base):
    __tablename__ = "genres"
    __table_args__ = (
        UniqueConstraint("slug", name="uq_genres_slug"),
        UniqueConstraint("name", name="uq_genres_name"),
        CheckConstraint("length(slug) BETWEEN 2 AND 40", name="ck_genres_slug"),
        CheckConstraint("length(trim(name)) >= 2", name="ck_genres_name_nonblank"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    slug: Mapped[str] = mapped_column(String(40), nullable=False)
    name: Mapped[str] = mapped_column(String(80), nullable=False)
    book_links: Mapped[list[BookGenre]] = relationship(back_populates="genre")


class Book(Base):
    __tablename__ = "books"
    __table_args__ = (
        UniqueConstraint("isbn", name="uq_books_isbn"),
        CheckConstraint("length(trim(title)) > 0", name="ck_books_title_nonblank"),
        CheckConstraint("length(isbn) IN (10, 13)", name="ck_books_isbn_length"),
        CheckConstraint("published_year BETWEEN 1450 AND 2100", name="ck_books_published_year"),
        CheckConstraint("pages BETWEEN 1 AND 10000", name="ck_books_pages"),
        CheckConstraint("total_copies >= 1", name="ck_books_total_copies"),
        CheckConstraint(
            "available_copies BETWEEN 0 AND total_copies", name="ck_books_available_copies"
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    author_id: Mapped[int] = mapped_column(
        ForeignKey("authors.id", ondelete="RESTRICT"), nullable=False
    )
    title: Mapped[str] = mapped_column(String(180), nullable=False)
    isbn: Mapped[str] = mapped_column(String(13), nullable=False)
    published_year: Mapped[int] = mapped_column(Integer, nullable=False)
    pages: Mapped[int] = mapped_column(Integer, nullable=False)
    total_copies: Mapped[int] = mapped_column(
        Integer, nullable=False, default=1, server_default="1"
    )
    available_copies: Mapped[int] = mapped_column(
        Integer, nullable=False, default=1, server_default="1"
    )
    author: Mapped[Author] = relationship(back_populates="books", lazy="selectin")
    genre_links: Mapped[list[BookGenre]] = relationship(
        back_populates="book", cascade="all, delete-orphan", lazy="selectin"
    )
    loans: Mapped[list[Loan]] = relationship(back_populates="book")

    @property
    def available(self) -> bool:
        """Keep the Lab7 API boolean while storing inventory as copy counts."""

        return self.available_copies > 0


class BookGenre(Base):
    __tablename__ = "book_genres"

    book_id: Mapped[int] = mapped_column(
        ForeignKey("books.id", ondelete="CASCADE"), primary_key=True
    )
    genre_id: Mapped[int] = mapped_column(
        ForeignKey("genres.id", ondelete="RESTRICT"), primary_key=True
    )
    book: Mapped[Book] = relationship(back_populates="genre_links")
    genre: Mapped[Genre] = relationship(back_populates="book_links", lazy="selectin")


class User(Base):
    __tablename__ = "users"
    __table_args__ = (
        UniqueConstraint("email", name="uq_users_email"),
        CheckConstraint("role IN ('member', 'librarian')", name="ck_users_role"),
        CheckConstraint("length(email) >= 5 AND email LIKE '%@%.%'", name="ck_users_email"),
        CheckConstraint("length(trim(full_name)) >= 2", name="ck_users_full_name"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    email: Mapped[str] = mapped_column(String(254), nullable=False)
    full_name: Mapped[str] = mapped_column(String(160), nullable=False)
    password_hash: Mapped[str] = mapped_column(
        String(255), nullable=False, server_default="!"
    )
    role: Mapped[str] = mapped_column(
        String(20), nullable=False, default="member", server_default="member"
    )
    is_active: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default=text("false")
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    profile: Mapped[Profile | None] = relationship(
        back_populates="user", cascade="all, delete-orphan", uselist=False
    )
    loans: Mapped[list[Loan]] = relationship(back_populates="user")


class Profile(Base):
    __tablename__ = "profiles"
    __table_args__ = (
        CheckConstraint(
            "avatar_url IS NULL OR avatar_url LIKE 'http://%' OR avatar_url LIKE 'https://%'",
            name="ck_profiles_avatar_url",
        ),
    )

    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), primary_key=True
    )
    bio: Mapped[str] = mapped_column(String(1000), nullable=False, default="", server_default="")
    avatar_url: Mapped[str | None] = mapped_column(Text)
    user: Mapped[User] = relationship(back_populates="profile")


class Loan(Base):
    __tablename__ = "loans"
    __table_args__ = (
        CheckConstraint("due_at > loaned_at", name="ck_loans_due_after_checkout"),
        CheckConstraint(
            "returned_at IS NULL OR returned_at >= loaned_at",
            name="ck_loans_return_after_checkout",
        ),
        Index(
            "ix_loans_overdue",
            "due_at",
            "user_id",
            postgresql_where=text("returned_at IS NULL"),
            sqlite_where=text("returned_at IS NULL"),
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    book_id: Mapped[int] = mapped_column(
        ForeignKey("books.id", ondelete="RESTRICT"), nullable=False
    )
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="RESTRICT"), nullable=False
    )
    loaned_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    due_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    returned_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    book: Mapped[Book] = relationship(back_populates="loans", lazy="selectin")
    user: Mapped[User] = relationship(back_populates="loans", lazy="selectin")


Index("ix_books_author_year", Book.author_id, Book.published_year.desc())
Index("uq_authors_name_lower", func.lower(Author.name), unique=True)
Index("uq_users_email_lower", func.lower(User.email), unique=True)
