"""Add the trainee plan payment queue, its subscription log, and users.plan_expires_at.

A trainee pays a plan by hand: an InstaPay transfer, a screenshot of it, and an
admin who approves it. plan_payment_requests is that queue and keeps the image;
plan_subscription_log is what the owner reads months later; users.plan_expires_at
is when the plan stops, kept apart from a coach's subscription_expires_at.

Revision ID: c7d2e9b41f58
Revises: d8b4c2e6f915
Create Date: 2026-12-26
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "c7d2e9b41f58"
down_revision: Union[str, Sequence[str], None] = "d8b4c2e6f915"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def _tables() -> set:
    return set(sa.inspect(op.get_bind()).get_table_names())


def upgrade() -> None:
    tables = _tables()

    # A deploy that imported the model before the migration shipped would have
    # created the table already; DuplicateTable would kill the container, which
    # is exactly how the site went down once before.
    if "plan_payment_requests" not in tables:
        op.create_table(
            "plan_payment_requests",
            sa.Column("id", sa.Integer(), primary_key=True, nullable=False),
            sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id"), nullable=False),
            sa.Column("plan_id", sa.String(), nullable=False),
            sa.Column("plan_label", sa.String(), nullable=False),
            sa.Column("amount_egp", sa.Integer(), nullable=False),
            sa.Column("months", sa.Integer(), nullable=False, server_default="1"),
            sa.Column("status", sa.String(), nullable=False, server_default="pending"),
            sa.Column("proof_image", sa.LargeBinary(), nullable=True),
            sa.Column("proof_mime", sa.String(), nullable=True),
            sa.Column("proof_filename", sa.String(), nullable=True),
            sa.Column("proof_size", sa.Integer(), nullable=True),
            sa.Column("note", sa.Text(), nullable=True),
            sa.Column("created_at", sa.DateTime(), server_default=sa.func.now(), nullable=True),
            sa.Column("reviewed_at", sa.DateTime(), nullable=True),
            sa.Column("reviewed_by", sa.Integer(), sa.ForeignKey("users.id"), nullable=True),
            sa.Column("rejection_reason", sa.Text(), nullable=True),
            sa.Column("starts_at", sa.Date(), nullable=True),
            sa.Column("expires_at", sa.Date(), nullable=True),
        )
        op.create_index("ix_plan_payment_requests_id", "plan_payment_requests", ["id"])
        op.create_index("ix_plan_payment_requests_user_id", "plan_payment_requests", ["user_id"])
        op.create_index("ix_plan_payment_requests_status", "plan_payment_requests", ["status"])

    if "plan_subscription_log" not in tables:
        op.create_table(
            "plan_subscription_log",
            sa.Column("id", sa.Integer(), primary_key=True, nullable=False),
            sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id"), nullable=False),
            sa.Column("plan_id", sa.String(), nullable=False),
            sa.Column("plan_label", sa.String(), nullable=False),
            sa.Column("action", sa.String(), nullable=False),
            sa.Column("months", sa.Integer(), nullable=True),
            sa.Column("amount_egp", sa.Integer(), nullable=True),
            sa.Column("reason", sa.Text(), nullable=False),
            sa.Column("admin_id", sa.Integer(), sa.ForeignKey("users.id"), nullable=True),
            sa.Column(
                "payment_request_id",
                sa.Integer(),
                sa.ForeignKey("plan_payment_requests.id"),
                nullable=True,
            ),
            sa.Column("starts_at", sa.Date(), nullable=True),
            sa.Column("expires_at", sa.Date(), nullable=True),
            sa.Column("created_at", sa.DateTime(), server_default=sa.func.now(), nullable=True),
        )
        op.create_index("ix_plan_subscription_log_id", "plan_subscription_log", ["id"])
        op.create_index("ix_plan_subscription_log_user_id", "plan_subscription_log", ["user_id"])

    # A new column on an existing table belongs here, not only in the SQLite
    # bootstrap: Postgres answers UndefinedColumn on every users query without it.
    existing = {column["name"] for column in sa.inspect(op.get_bind()).get_columns("users")}
    if "plan_expires_at" not in existing:
        op.add_column("users", sa.Column("plan_expires_at", sa.Date(), nullable=True))


def downgrade() -> None:
    existing = {column["name"] for column in sa.inspect(op.get_bind()).get_columns("users")}
    if "plan_expires_at" in existing:
        op.drop_column("users", "plan_expires_at")

    tables = _tables()
    if "plan_subscription_log" in tables:
        op.drop_index("ix_plan_subscription_log_user_id", table_name="plan_subscription_log")
        op.drop_index("ix_plan_subscription_log_id", table_name="plan_subscription_log")
        op.drop_table("plan_subscription_log")

    if "plan_payment_requests" in tables:
        op.drop_index("ix_plan_payment_requests_status", table_name="plan_payment_requests")
        op.drop_index("ix_plan_payment_requests_user_id", table_name="plan_payment_requests")
        op.drop_index("ix_plan_payment_requests_id", table_name="plan_payment_requests")
        op.drop_table("plan_payment_requests")
