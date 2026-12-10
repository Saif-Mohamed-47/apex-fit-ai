"""Add the admin console: settings, license log, suspension and last-seen.

The owner asked for one page to run the project: real numbers, the payment
queue, every account, every invite code, and the license prices editable from
the screen. That needs a settings table (prices first, environment second), a
log of hand-made license changes, and two columns on users: a suspension flag
that refuses an account at the door, and when it was last seen.

Revision ID: a9e4c7b2d5f1
Revises: f6c3a9d1b8e4
Create Date: 2026-12-10
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "a9e4c7b2d5f1"
down_revision: Union[str, Sequence[str], None] = "f6c3a9d1b8e4"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "app_settings",
        sa.Column("key", sa.String(), primary_key=True, nullable=False),
        sa.Column("value", sa.String(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), server_default=sa.func.now(), nullable=True),
        sa.Column("updated_by", sa.Integer(), sa.ForeignKey("users.id"), nullable=True),
    )

    op.create_table(
        "coach_license_log",
        sa.Column("id", sa.Integer(), primary_key=True, nullable=False),
        sa.Column("coach_id", sa.Integer(), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("action", sa.String(), nullable=False),
        sa.Column("months", sa.Integer(), nullable=True),
        sa.Column("reason", sa.Text(), nullable=False),
        sa.Column("admin_id", sa.Integer(), sa.ForeignKey("users.id"), nullable=True),
        sa.Column("created_at", sa.DateTime(), server_default=sa.func.now(), nullable=True),
        sa.Column("expires_at", sa.Date(), nullable=True),
    )
    op.create_index("ix_coach_license_log_id", "coach_license_log", ["id"])
    op.create_index("ix_coach_license_log_coach_id", "coach_license_log", ["coach_id"])

    # Columns on the existing users table belong here, not only in the SQLite
    # bootstrap: Postgres would answer UndefinedColumn on every users query.
    # Guarded because the bootstrap can add them first on a SQLite database.
    existing = {column["name"] for column in sa.inspect(op.get_bind()).get_columns("users")}
    if "is_suspended" not in existing:
        op.add_column(
            "users",
            sa.Column("is_suspended", sa.Boolean(), nullable=False, server_default=sa.false()),
        )
    if "last_seen_at" not in existing:
        op.add_column("users", sa.Column("last_seen_at", sa.DateTime(), nullable=True))


def downgrade() -> None:
    existing = {column["name"] for column in sa.inspect(op.get_bind()).get_columns("users")}
    if "last_seen_at" in existing:
        op.drop_column("users", "last_seen_at")
    if "is_suspended" in existing:
        op.drop_column("users", "is_suspended")
    op.drop_index("ix_coach_license_log_coach_id", table_name="coach_license_log")
    op.drop_index("ix_coach_license_log_id", table_name="coach_license_log")
    op.drop_table("coach_license_log")
    op.drop_table("app_settings")
