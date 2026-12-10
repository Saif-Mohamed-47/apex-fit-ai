"""add weight_entries

Revision ID: 8c24d6e1a903
Revises: 3f7c1a9d2b64
Create Date: 2026-12-10 02:10:00.000000

"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "8c24d6e1a903"
down_revision: Union[str, Sequence[str], None] = "3f7c1a9d2b64"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Body-weight history: one reading per user per app-local day."""
    op.create_table(
        "weight_entries",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("weight_kg", sa.Float(), nullable=False),
        sa.Column("measured_on", sa.Date(), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=True),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"]),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("user_id", "measured_on", name="uq_weight_entries_user_day"),
    )
    op.create_index("ix_weight_entries_id", "weight_entries", ["id"], unique=False)
    op.create_index("ix_weight_entries_user_id", "weight_entries", ["user_id"], unique=False)
    op.create_index("ix_weight_entries_measured_on", "weight_entries", ["measured_on"], unique=False)


def downgrade() -> None:
    op.drop_index("ix_weight_entries_measured_on", table_name="weight_entries")
    op.drop_index("ix_weight_entries_user_id", table_name="weight_entries")
    op.drop_index("ix_weight_entries_id", table_name="weight_entries")
    op.drop_table("weight_entries")
