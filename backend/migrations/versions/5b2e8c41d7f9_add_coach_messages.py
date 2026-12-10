"""add coach messages

Revision ID: 5b2e8c41d7f9
Revises: 1d4b9f0c7a21
Create Date: 2026-12-10 05:10:00.000000

"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "5b2e8c41d7f9"
down_revision: Union[str, Sequence[str], None] = "1d4b9f0c7a21"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Queued coach messages, and the switch that stops them for good."""
    op.add_column("users", sa.Column("coach_notifications_opted_out_at", sa.DateTime(), nullable=True))

    op.create_table(
        "coach_messages",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("kind", sa.String(), nullable=False),
        sa.Column("status", sa.String(), nullable=False),
        sa.Column("body", sa.Text(), nullable=False),
        sa.Column("reason", sa.String(), nullable=False),
        sa.Column("data", sa.Text(), nullable=True),
        sa.Column("for_date", sa.Date(), nullable=False),
        sa.Column("dedupe_key", sa.String(), nullable=False),
        sa.Column("scheduled_for", sa.DateTime(), nullable=False),
        sa.Column("sent_at", sa.DateTime(), nullable=True),
        sa.Column("cancelled_reason", sa.String(), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=True),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"]),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("user_id", "dedupe_key", name="uq_coach_messages_user_key"),
    )
    op.create_index("ix_coach_messages_id", "coach_messages", ["id"], unique=False)
    op.create_index("ix_coach_messages_user_id", "coach_messages", ["user_id"], unique=False)
    op.create_index("ix_coach_messages_kind", "coach_messages", ["kind"], unique=False)
    op.create_index("ix_coach_messages_status", "coach_messages", ["status"], unique=False)
    op.create_index("ix_coach_messages_for_date", "coach_messages", ["for_date"], unique=False)


def downgrade() -> None:
    op.drop_index("ix_coach_messages_for_date", table_name="coach_messages")
    op.drop_index("ix_coach_messages_status", table_name="coach_messages")
    op.drop_index("ix_coach_messages_kind", table_name="coach_messages")
    op.drop_index("ix_coach_messages_user_id", table_name="coach_messages")
    op.drop_index("ix_coach_messages_id", table_name="coach_messages")
    op.drop_table("coach_messages")
    op.drop_column("users", "coach_notifications_opted_out_at")
