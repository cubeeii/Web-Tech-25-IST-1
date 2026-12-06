"""Add the catalog and overdue-loan query indexes."""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "20261206_02"
down_revision: str | None = "20261206_01"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_index("uq_authors_name_lower", "authors", [sa.text("lower(name)")], unique=True)
    op.create_index(
        "ix_books_author_year",
        "books",
        ["author_id", sa.text("published_year DESC")],
    )
    op.create_index(
        "ix_loans_overdue",
        "loans",
        ["due_at", "user_id"],
        postgresql_where=sa.text("returned_at IS NULL"),
        sqlite_where=sa.text("returned_at IS NULL"),
    )


def downgrade() -> None:
    op.drop_index("ix_loans_overdue", table_name="loans")
    op.drop_index("ix_books_author_year", table_name="books")
    op.drop_index("uq_authors_name_lower", table_name="authors")
