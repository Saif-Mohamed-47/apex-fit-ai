"""add lifestyle_activity and session_minutes

Revision ID: 3f7c1a9d2b64
Revises: 728aa1341bf4
Create Date: 2026-12-10 02:05:00.000000

"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "3f7c1a9d2b64"
down_revision: Union[str, Sequence[str], None] = "728aa1341bf4"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Habitual lifestyle activity, and minutes per training session."""
    with op.batch_alter_table("users", schema=None) as batch_op:
        batch_op.add_column(sa.Column("lifestyle_activity", sa.String(), nullable=True))
        batch_op.add_column(sa.Column("session_minutes", sa.Integer(), nullable=True))


def downgrade() -> None:
    with op.batch_alter_table("users", schema=None) as batch_op:
        batch_op.drop_column("session_minutes")
        batch_op.drop_column("lifestyle_activity")
