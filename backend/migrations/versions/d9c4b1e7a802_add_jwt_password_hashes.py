"""add password hashes for JWT accounts

Revision ID: d9c4b1e7a802
Revises: c8f1d2a4e6b0
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "d9c4b1e7a802"
down_revision: Union[str, Sequence[str], None] = "c8f1d2a4e6b0"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "auth_users",
        sa.Column("password_hash", sa.String(length=255), nullable=True),
    )
    op.execute(
        "CREATE UNIQUE INDEX IF NOT EXISTS uq_auth_users_email_lower "
        "ON auth_users (lower(email)) WHERE email IS NOT NULL"
    )


def downgrade() -> None:
    op.execute("DROP INDEX IF EXISTS uq_auth_users_email_lower")
    op.drop_column("auth_users", "password_hash")
