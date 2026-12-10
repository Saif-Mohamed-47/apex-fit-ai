"""add ramadan settings

Revision ID: a7c4d2e9f615
Revises: 5b2e8c41d7f9
Create Date: 2026-12-10 05:35:00.000000

"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "a7c4d2e9f615"
down_revision: Union[str, Sequence[str], None] = "5b2e8c41d7f9"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """A user's own Ramadan day. No rows are created by this migration."""
    op.create_table(
        "ramadan_settings",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("enabled", sa.Boolean(), nullable=False),
        sa.Column("fasting", sa.Boolean(), nullable=False),
        sa.Column("suhoor_time", sa.Time(), nullable=False),
        sa.Column("fajr_time", sa.Time(), nullable=False),
        sa.Column("iftar_time", sa.Time(), nullable=False),
        sa.Column("training_timing", sa.String(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=True),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"]),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("user_id", name="uq_ramadan_settings_user"),
    )
    op.create_index("ix_ramadan_settings_id", "ramadan_settings", ["id"], unique=False)
    op.create_index("ix_ramadan_settings_user_id", "ramadan_settings", ["user_id"], unique=False)


def downgrade() -> None:
    op.drop_index("ix_ramadan_settings_user_id", table_name="ramadan_settings")
    op.drop_index("ix_ramadan_settings_id", table_name="ramadan_settings")
    op.drop_table("ramadan_settings")
