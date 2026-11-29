"""Place status, soft-delete and timestamp columns consistently."""

from alembic import op

revision = "0009"
down_revision = "0008"
branch_labels = None
depends_on = None


def upgrade():
    op.execute("""
        ALTER TABLE categories
        MODIFY COLUMN status VARCHAR(20) NOT NULL DEFAULT 'active' AFTER image,
        MODIFY COLUMN is_deleted TINYINT(1) NOT NULL DEFAULT 0 AFTER status,
        MODIFY COLUMN created_at DATETIME NOT NULL AFTER is_deleted,
        MODIFY COLUMN updated_at DATETIME NOT NULL AFTER created_at
    """)
    op.execute("""
        ALTER TABLE users
        MODIFY COLUMN status VARCHAR(20) NOT NULL DEFAULT 'active' AFTER profile_image,
        MODIFY COLUMN is_deleted TINYINT(1) NOT NULL DEFAULT 0 AFTER status,
        MODIFY COLUMN created_at DATETIME NOT NULL AFTER is_deleted,
        MODIFY COLUMN updated_at DATETIME NOT NULL AFTER created_at
    """)
    op.execute("""
        ALTER TABLE roles
        MODIFY COLUMN status VARCHAR(20) NOT NULL DEFAULT 'active' AFTER description,
        MODIFY COLUMN is_deleted TINYINT(1) NOT NULL DEFAULT 0 AFTER status,
        MODIFY COLUMN created_at DATETIME NOT NULL AFTER is_deleted,
        MODIFY COLUMN updated_at DATETIME NOT NULL AFTER created_at
    """)


def downgrade():
    op.execute("""
        ALTER TABLE categories
        MODIFY COLUMN created_at DATETIME NOT NULL AFTER image,
        MODIFY COLUMN updated_at DATETIME NOT NULL AFTER created_at,
        MODIFY COLUMN status VARCHAR(20) NOT NULL DEFAULT 'active' AFTER updated_at,
        MODIFY COLUMN is_deleted TINYINT(1) NOT NULL DEFAULT 0 AFTER status
    """)
    op.execute("""
        ALTER TABLE users
        MODIFY COLUMN created_at DATETIME NOT NULL AFTER profile_image,
        MODIFY COLUMN updated_at DATETIME NOT NULL AFTER created_at,
        MODIFY COLUMN status VARCHAR(20) NOT NULL DEFAULT 'active' AFTER updated_at,
        MODIFY COLUMN is_deleted TINYINT(1) NOT NULL DEFAULT 0 AFTER status
    """)
    op.execute("""
        ALTER TABLE roles
        MODIFY COLUMN created_at DATETIME NOT NULL AFTER description,
        MODIFY COLUMN updated_at DATETIME NOT NULL AFTER created_at,
        MODIFY COLUMN status VARCHAR(20) NOT NULL DEFAULT 'active' AFTER updated_at,
        MODIFY COLUMN is_deleted TINYINT(1) NOT NULL DEFAULT 0 AFTER status
    """)
