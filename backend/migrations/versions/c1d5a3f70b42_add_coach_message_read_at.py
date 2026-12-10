"""Add read_at to coach messages, so the bell counts unread instead of sent.

Revision ID: c1d5a3f70b42
Revises: a7c4d2e9f615
Create Date: 2026-12-10
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "c1d5a3f70b42"
down_revision: Union[str, Sequence[str], None] = "a7c4d2e9f615"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("coach_messages", sa.Column("read_at", sa.DateTime(), nullable=True))


def downgrade() -> None:
    op.drop_column("coach_messages", "read_at")
