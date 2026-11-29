"""Ensure the user role exists and assign it to users without a role."""

import sqlalchemy as sa
from alembic import op

revision = "0003"
down_revision = "0002"
branch_labels = None
depends_on = None


def upgrade():
    # INSERT ... SELECT is repeat-safe and also supports offline SQL generation.
    op.execute(
        sa.text("""
        INSERT INTO roles (name, description, created_at, updated_at)
        SELECT 'user', 'Regular user', CURRENT_TIMESTAMP, CURRENT_TIMESTAMP
        WHERE NOT EXISTS (SELECT 1 FROM roles WHERE name = 'user')
    """)
    )
    op.execute(
        sa.text("""
        UPDATE users SET role_id = (SELECT id FROM roles WHERE name = 'user')
        WHERE role_id IS NULL
    """)
    )


def downgrade():
    # Preserve role assignments: preexisting and backfilled memberships cannot be distinguished.
    pass
