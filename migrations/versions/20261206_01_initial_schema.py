"""Create normalized BookNest tables and constraints."""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "20261206_01"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "authors",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("name", sa.String(120), nullable=False),
        sa.Column("biography", sa.String(2000), nullable=False, server_default=""),
        sa.Column("birth_year", sa.Integer()),
        sa.Column("nationality", sa.String(80)),
        sa.UniqueConstraint("name", name="uq_authors_name"),
        sa.CheckConstraint("length(trim(name)) >= 2", name="ck_authors_name_nonblank"),
        sa.CheckConstraint(
            "birth_year IS NULL OR birth_year BETWEEN 1000 AND 2100",
            name="ck_authors_birth_year",
        ),
        sa.CheckConstraint(
            "nationality IS NULL OR length(trim(nationality)) >= 2",
            name="ck_authors_nationality_nonblank",
        ),
    )
    op.create_table(
        "genres",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("slug", sa.String(40), nullable=False),
        sa.Column("name", sa.String(80), nullable=False),
        sa.UniqueConstraint("slug", name="uq_genres_slug"),
        sa.UniqueConstraint("name", name="uq_genres_name"),
        sa.CheckConstraint("length(slug) BETWEEN 2 AND 40", name="ck_genres_slug"),
        sa.CheckConstraint("length(trim(name)) >= 2", name="ck_genres_name_nonblank"),
    )
    op.create_table(
        "books",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("author_id", sa.Integer(), nullable=False),
        sa.Column("title", sa.String(180), nullable=False),
        sa.Column("isbn", sa.String(13), nullable=False),
        sa.Column("published_year", sa.Integer(), nullable=False),
        sa.Column("pages", sa.Integer(), nullable=False),
        sa.Column("total_copies", sa.Integer(), nullable=False, server_default="1"),
        sa.Column("available_copies", sa.Integer(), nullable=False, server_default="1"),
        sa.ForeignKeyConstraint(
            ["author_id"], ["authors.id"], ondelete="RESTRICT", name="fk_books_author"
        ),
        sa.UniqueConstraint("isbn", name="uq_books_isbn"),
        sa.CheckConstraint("length(trim(title)) > 0", name="ck_books_title_nonblank"),
        sa.CheckConstraint("length(isbn) IN (10, 13)", name="ck_books_isbn_length"),
        sa.CheckConstraint(
            "published_year BETWEEN 1450 AND 2100", name="ck_books_published_year"
        ),
        sa.CheckConstraint("pages BETWEEN 1 AND 10000", name="ck_books_pages"),
        sa.CheckConstraint("total_copies >= 1", name="ck_books_total_copies"),
        sa.CheckConstraint(
            "available_copies BETWEEN 0 AND total_copies", name="ck_books_available_copies"
        ),
    )
    op.create_table(
        "book_genres",
        sa.Column("book_id", sa.Integer(), nullable=False),
        sa.Column("genre_id", sa.Integer(), nullable=False),
        sa.ForeignKeyConstraint(
            ["book_id"], ["books.id"], ondelete="CASCADE", name="fk_book_genres_book"
        ),
        sa.ForeignKeyConstraint(
            ["genre_id"], ["genres.id"], ondelete="RESTRICT", name="fk_book_genres_genre"
        ),
        sa.PrimaryKeyConstraint("book_id", "genre_id", name="pk_book_genres"),
    )
    op.create_table(
        "users",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("email", sa.String(254), nullable=False),
        sa.Column("full_name", sa.String(160), nullable=False),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()
        ),
        sa.UniqueConstraint("email", name="uq_users_email"),
        sa.CheckConstraint("length(email) >= 5 AND email LIKE '%@%.%'", name="ck_users_email"),
        sa.CheckConstraint("length(trim(full_name)) >= 2", name="ck_users_full_name"),
    )
    op.create_table(
        "profiles",
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("bio", sa.String(1000), nullable=False, server_default=""),
        sa.Column("avatar_url", sa.Text()),
        sa.ForeignKeyConstraint(
            ["user_id"], ["users.id"], ondelete="CASCADE", name="fk_profiles_user"
        ),
        sa.PrimaryKeyConstraint("user_id", name="pk_profiles"),
        sa.CheckConstraint(
            "avatar_url IS NULL OR avatar_url LIKE 'http://%' OR avatar_url LIKE 'https://%'",
            name="ck_profiles_avatar_url",
        ),
    )
    op.create_table(
        "loans",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("book_id", sa.Integer(), nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("loaned_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("due_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("returned_at", sa.DateTime(timezone=True)),
        sa.ForeignKeyConstraint(
            ["book_id"], ["books.id"], ondelete="RESTRICT", name="fk_loans_book"
        ),
        sa.ForeignKeyConstraint(
            ["user_id"], ["users.id"], ondelete="RESTRICT", name="fk_loans_user"
        ),
        sa.CheckConstraint("due_at > loaned_at", name="ck_loans_due_after_checkout"),
        sa.CheckConstraint(
            "returned_at IS NULL OR returned_at >= loaned_at",
            name="ck_loans_return_after_checkout",
        ),
    )


def downgrade() -> None:
    op.drop_table("loans")
    op.drop_table("profiles")
    op.drop_table("users")
    op.drop_table("book_genres")
    op.drop_table("books")
    op.drop_table("genres")
    op.drop_table("authors")
