"""Update updated_at on every MySQL row update."""

from alembic import op

revision = "0012"
down_revision = "0011"
branch_labels = None
depends_on = None


def upgrade():
    for table in ("users", "roles", "categories", "blogs"):
        op.execute(f"""
            ALTER TABLE {table}
            MODIFY COLUMN updated_at DATETIME NOT NULL
            DEFAULT CURRENT_TIMESTAMP
            ON UPDATE CURRENT_TIMESTAMP
        """)


def downgrade():
    for table in ("users", "roles", "categories", "blogs"):
        op.execute(f"""
            ALTER TABLE {table}
            MODIFY COLUMN updated_at DATETIME NOT NULL
        """)
