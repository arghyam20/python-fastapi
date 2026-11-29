"""Use database defaults for created_at and remove it from refresh tokens."""

import sqlalchemy as sa
from alembic import op

revision = "0014"
down_revision = "0013"
branch_labels = None
depends_on = None


def upgrade():
    for table in ("users", "roles", "categories", "blogs"):
        op.execute(f"""
            ALTER TABLE {table}
            MODIFY COLUMN created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
        """)
    op.drop_column("refresh_tokens", "created_at")


def downgrade():
    for table in ("users", "roles", "categories", "blogs"):
        op.execute(f"""
            ALTER TABLE {table}
            MODIFY COLUMN created_at DATETIME NOT NULL
        """)
    op.add_column(
        "refresh_tokens",
        sa.Column(
            "created_at",
            sa.DateTime(),
            nullable=False,
            server_default=sa.func.current_timestamp(),
        ),
    )
