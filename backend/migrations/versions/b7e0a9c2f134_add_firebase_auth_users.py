"""add Firebase users and image ownership

Revision ID: b7e0a9c2f134
Revises: a4a3698d6d9a
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "b7e0a9c2f134"
down_revision: Union[str, Sequence[str], None] = "a4a3698d6d9a"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "auth_users",
        sa.Column("uid", sa.String(length=128), nullable=False),
        sa.Column("email", sa.String(length=320), nullable=True),
        sa.Column("display_name", sa.String(length=255), nullable=True),
        sa.Column("photo_url", sa.String(length=2048), nullable=True),
        sa.Column("provider", sa.String(length=64), nullable=False),
        sa.Column("email_verified", sa.Boolean(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("last_login_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("uid"),
    )
    op.add_column(
        "image_uploads",
        sa.Column("owner_id", sa.String(length=128), nullable=True),
    )
    op.create_index(
        "ix_image_uploads_owner_id", "image_uploads", ["owner_id"], unique=False
    )
    op.create_foreign_key(
        "fk_image_uploads_owner_id_auth_users",
        "image_uploads",
        "auth_users",
        ["owner_id"],
        ["uid"],
        ondelete="SET NULL",
    )


def downgrade() -> None:
    op.drop_constraint(
        "fk_image_uploads_owner_id_auth_users",
        "image_uploads",
        type_="foreignkey",
    )
    op.drop_index("ix_image_uploads_owner_id", table_name="image_uploads")
    op.drop_column("image_uploads", "owner_id")
    op.drop_table("auth_users")
