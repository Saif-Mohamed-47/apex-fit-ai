"""Add coach_license_codes: one activation code, spent by one coach.

Revision ID: d8b4c2e6f915
Revises: b3f7a1c9d2e4
Create Date: 2026-12-26
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "d8b4c2e6f915"
down_revision: Union[str, Sequence[str], None] = "b3f7a1c9d2e4"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "coach_license_codes",
        sa.Column("id", sa.Integer(), primary_key=True, nullable=False),
        sa.Column("code", sa.String(), nullable=False, unique=True),
        sa.Column("status", sa.String(), nullable=False, server_default="unused"),
        sa.Column("plan_months", sa.Integer(), nullable=False, server_default="1"),
        sa.Column("note", sa.String(), nullable=True),
        sa.Column("created_by_admin_id", sa.Integer(), sa.ForeignKey("users.id"), nullable=True),
        sa.Column("created_at", sa.DateTime(), server_default=sa.func.now(), nullable=True),
        sa.Column("used_by_coach_id", sa.Integer(), sa.ForeignKey("users.id"), nullable=True),
        sa.Column("used_at", sa.DateTime(), nullable=True),
    )
    op.create_index("ix_coach_license_codes_id", "coach_license_codes", ["id"])
    op.create_index("ix_coach_license_codes_code", "coach_license_codes", ["code"], unique=True)


def downgrade() -> None:
    op.drop_index("ix_coach_license_codes_code", table_name="coach_license_codes")
    op.drop_index("ix_coach_license_codes_id", table_name="coach_license_codes")
    op.drop_table("coach_license_codes")
