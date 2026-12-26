"""Add cardio_logs: the conditioning block every session now ends with.

The plan asks for a kind, a duration and an intensity; this table records what
the trainee actually did, the distance when the activity has one, and the
energy it cost at their stored body weight.

Revision ID: b3f7a1c9d2e4
Revises: a9e4c7b2d5f1
Create Date: 2026-12-26
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "b3f7a1c9d2e4"
down_revision: Union[str, Sequence[str], None] = "a9e4c7b2d5f1"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "cardio_logs",
        sa.Column("id", sa.Integer(), primary_key=True, nullable=False),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("kind", sa.String(), nullable=False),
        sa.Column("duration_min", sa.Integer(), nullable=False),
        sa.Column("distance_km", sa.Float(), nullable=True),
        sa.Column("intensity", sa.String(), nullable=False, server_default="moderate"),
        sa.Column("calories_kcal", sa.Integer(), nullable=True),
        sa.Column("logged_at", sa.DateTime(), server_default=sa.func.now(), nullable=True),
    )
    op.create_index("ix_cardio_logs_id", "cardio_logs", ["id"])
    op.create_index("ix_cardio_logs_user_id", "cardio_logs", ["user_id"])
    op.create_index("ix_cardio_logs_kind", "cardio_logs", ["kind"])


def downgrade() -> None:
    op.drop_index("ix_cardio_logs_kind", table_name="cardio_logs")
    op.drop_index("ix_cardio_logs_user_id", table_name="cardio_logs")
    op.drop_index("ix_cardio_logs_id", table_name="cardio_logs")
    op.drop_table("cardio_logs")
