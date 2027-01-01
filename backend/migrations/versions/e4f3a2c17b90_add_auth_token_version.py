"""add auth token version for session revocation

Revision ID: e4f3a2c17b90
Revises: d9c4b1e7a802
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "e4f3a2c17b90"
down_revision: Union[str, Sequence[str], None] = "d9c4b1e7a802"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "auth_users",
        sa.Column(
            "token_version",
            sa.Integer(),
            server_default="0",
            nullable=False,
        ),
    )


def downgrade() -> None:
    op.drop_column("auth_users", "token_version")
