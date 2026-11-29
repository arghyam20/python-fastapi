"""Rename category image_path to image and add user profile_image."""

import sqlalchemy as sa
from alembic import op

revision = "0005"
down_revision = "0004"
branch_labels = None
depends_on = None


def upgrade():
    op.alter_column(
        "categories",
        "image_path",
        new_column_name="image",
        existing_type=sa.String(512),
        existing_nullable=True,
    )
    op.add_column("users", sa.Column("profile_image", sa.String(512), nullable=True))


def downgrade():
    op.drop_column("users", "profile_image")
    op.alter_column(
        "categories",
        "image",
        new_column_name="image_path",
        existing_type=sa.String(512),
        existing_nullable=True,
    )
