"""Rename is_delete to is_deleted across tables."""

import sqlalchemy as sa
from alembic import op

revision = "0007"
down_revision = "0006"
branch_labels = None
depends_on = None


def upgrade():
    for table in ("users", "categories", "roles", "refresh_tokens"):
        op.alter_column(
            table,
            "is_delete",
            new_column_name="is_deleted",
            existing_type=sa.Boolean(),
            existing_nullable=False,
            existing_server_default=sa.text("0"),
        )


def downgrade():
    for table in ("users", "categories", "roles", "refresh_tokens"):
        op.alter_column(
            table,
            "is_deleted",
            new_column_name="is_delete",
            existing_type=sa.Boolean(),
            existing_nullable=False,
            existing_server_default=sa.text("0"),
        )
