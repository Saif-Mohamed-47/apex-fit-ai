"""Add coach_invites: one invite code per trainee, revocable and traceable.

Revision ID: e5b2c8d3f4a7
Revises: d4f1b7c9a2e6
Create Date: 2026-12-10
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "e5b2c8d3f4a7"
down_revision: Union[str, Sequence[str], None] = "d4f1b7c9a2e6"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "coach_invites",
        sa.Column("id", sa.Integer(), primary_key=True, nullable=False),
        sa.Column("coach_id", sa.Integer(), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("code", sa.String(), nullable=False, unique=True),
        sa.Column("status", sa.String(), nullable=False, server_default="unused"),
        sa.Column("created_by", sa.Integer(), sa.ForeignKey("users.id"), nullable=True),
        sa.Column("created_at", sa.DateTime(), server_default=sa.func.now(), nullable=True),
        sa.Column("used_by_user_id", sa.Integer(), sa.ForeignKey("users.id"), nullable=True),
        sa.Column("used_at", sa.DateTime(), nullable=True),
    )
    op.create_index("ix_coach_invites_id", "coach_invites", ["id"])
    op.create_index("ix_coach_invites_coach_id", "coach_invites", ["coach_id"])
    op.create_index("ix_coach_invites_code", "coach_invites", ["code"], unique=True)


def downgrade() -> None:
    op.drop_index("ix_coach_invites_code", table_name="coach_invites")
    op.drop_index("ix_coach_invites_coach_id", table_name="coach_invites")
    op.drop_index("ix_coach_invites_id", table_name="coach_invites")
    op.drop_table("coach_invites")
