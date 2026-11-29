"""Remove the unused refresh-token soft-delete column."""

import sqlalchemy as sa
from alembic import op

revision = "0008"
down_revision = "0007"
branch_labels = None
depends_on = None


def upgrade():
    op.drop_column("refresh_tokens", "is_deleted")


def downgrade():
    op.add_column(
        "refresh_tokens",
        sa.Column(
            "is_deleted",
            sa.Boolean(),
            nullable=False,
            server_default=sa.text("0"),
        ),
    )
