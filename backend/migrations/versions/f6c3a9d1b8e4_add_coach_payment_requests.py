"""Add coach_payment_requests, and users.is_admin for the review queue.

The coach license is paid by hand: a transfer to a published number, a reference
the coach types, and an admin who approves it. This table is that queue, and
users.is_admin is who may review it.

Revision ID: f6c3a9d1b8e4
Revises: e5b2c8d3f4a7
Create Date: 2026-12-10
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "f6c3a9d1b8e4"
down_revision: Union[str, Sequence[str], None] = "e5b2c8d3f4a7"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "coach_payment_requests",
        sa.Column("id", sa.Integer(), primary_key=True, nullable=False),
        sa.Column("coach_id", sa.Integer(), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("plan_months", sa.Integer(), nullable=False, server_default="1"),
        sa.Column("amount_egp", sa.Integer(), nullable=False),
        sa.Column("method", sa.String(), nullable=False),
        sa.Column("reference", sa.String(), nullable=False),
        sa.Column("proof_url", sa.String(), nullable=True),
        sa.Column("status", sa.String(), nullable=False, server_default="pending"),
        sa.Column("created_at", sa.DateTime(), server_default=sa.func.now(), nullable=True),
        sa.Column("reviewed_at", sa.DateTime(), nullable=True),
        sa.Column("reviewed_by", sa.Integer(), sa.ForeignKey("users.id"), nullable=True),
        sa.Column("rejection_reason", sa.Text(), nullable=True),
    )
    op.create_index("ix_coach_payment_requests_id", "coach_payment_requests", ["id"])
    op.create_index("ix_coach_payment_requests_coach_id", "coach_payment_requests", ["coach_id"])
    op.create_index("ix_coach_payment_requests_status", "coach_payment_requests", ["status"])

    # A new column on an existing table belongs here, not only in the SQLite
    # bootstrap: Postgres would answer UndefinedColumn on every users query.
    # Guarded because the SQLite bootstrap can add it first when alembic runs
    # against a database the app already opened.
    existing = {column["name"] for column in sa.inspect(op.get_bind()).get_columns("users")}
    if "is_admin" not in existing:
        op.add_column(
            "users",
            sa.Column("is_admin", sa.Boolean(), nullable=False, server_default=sa.false()),
        )


def downgrade() -> None:
    existing = {column["name"] for column in sa.inspect(op.get_bind()).get_columns("users")}
    if "is_admin" in existing:
        op.drop_column("users", "is_admin")
    op.drop_index("ix_coach_payment_requests_status", table_name="coach_payment_requests")
    op.drop_index("ix_coach_payment_requests_coach_id", table_name="coach_payment_requests")
    op.drop_index("ix_coach_payment_requests_id", table_name="coach_payment_requests")
    op.drop_table("coach_payment_requests")
