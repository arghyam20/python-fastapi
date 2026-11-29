"""Rename password_hash to password, add status and is_delete across tables."""

import sqlalchemy as sa
from alembic import op

revision = "0006"
down_revision = "0005"
branch_labels = None
depends_on = None


def upgrade():
    # users
    op.alter_column(
        "users",
        "password_hash",
        new_column_name="password",
        existing_type=sa.String(255),
        existing_nullable=False,
    )
    op.add_column(
        "users",
        sa.Column("status", sa.String(20), nullable=False, server_default="active"),
    )
    op.drop_column("users", "is_active")
    op.add_column(
        "users",
        sa.Column("is_delete", sa.Boolean(), nullable=False, server_default=sa.text("0")),
    )

    # categories
    op.add_column(
        "categories",
        sa.Column("status", sa.String(20), nullable=False, server_default="active"),
    )
    op.add_column(
        "categories",
        sa.Column("is_delete", sa.Boolean(), nullable=False, server_default=sa.text("0")),
    )

    # roles
    op.add_column(
        "roles",
        sa.Column("status", sa.String(20), nullable=False, server_default="active"),
    )
    op.add_column(
        "roles",
        sa.Column("is_delete", sa.Boolean(), nullable=False, server_default=sa.text("0")),
    )

    # refresh_tokens
    op.add_column(
        "refresh_tokens",
        sa.Column("is_delete", sa.Boolean(), nullable=False, server_default=sa.text("0")),
    )


def downgrade():
    op.drop_column("refresh_tokens", "is_delete")
    op.drop_column("roles", "is_delete")
    op.drop_column("roles", "status")
    op.drop_column("categories", "is_delete")
    op.drop_column("categories", "status")
    op.drop_column("users", "is_delete")
    op.add_column(
        "users",
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.text("1")),
    )
    op.drop_column("users", "status")
    op.alter_column(
        "users",
        "password",
        new_column_name="password_hash",
        existing_type=sa.String(255),
        existing_nullable=False,
    )
