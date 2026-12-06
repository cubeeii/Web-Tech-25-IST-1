"""Add credentials, role and active state to users."""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "20261206_03"
down_revision: str | None = "20261206_02"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    # Existing Lab 8 readers have no credentials; the unusable hash and inactive
    # state require an administrator to activate them through a password reset.
    op.add_column(
        "users",
        sa.Column("password_hash", sa.String(255), nullable=False, server_default="!"),
    )
    op.add_column(
        "users",
        sa.Column("role", sa.String(20), nullable=False, server_default="member"),
    )
    op.add_column(
        "users",
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.false()),
    )
    with op.batch_alter_table("users") as batch_op:
        batch_op.create_check_constraint("ck_users_role", "role IN ('member', 'librarian')")
    op.create_index(
        "uq_users_email_lower", "users", [sa.text("lower(email)")], unique=True
    )


def downgrade() -> None:
    op.drop_index("uq_users_email_lower", table_name="users")
    with op.batch_alter_table("users") as batch_op:
        batch_op.drop_constraint("ck_users_role", type_="check")
        batch_op.drop_column("is_active")
        batch_op.drop_column("role")
        batch_op.drop_column("password_hash")
