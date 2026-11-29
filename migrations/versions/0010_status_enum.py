"""Convert active/inactive status columns to MySQL ENUM."""

from alembic import op

revision = "0010"
down_revision = "0009"
branch_labels = None
depends_on = None


def upgrade():
    for table in ("users", "roles", "categories"):
        op.execute(f"""
            UPDATE {table}
            SET status = 'active'
            WHERE status NOT IN ('active', 'inactive')
        """)
        op.execute(f"""
            ALTER TABLE {table}
            MODIFY COLUMN status ENUM('active', 'inactive') NOT NULL DEFAULT 'active'
        """)


def downgrade():
    for table in ("users", "roles", "categories"):
        op.execute(f"""
            ALTER TABLE {table}
            MODIFY COLUMN status VARCHAR(20) NOT NULL DEFAULT 'active'
        """)
