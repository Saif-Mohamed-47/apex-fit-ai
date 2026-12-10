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


# The old five-step activity_level maps onto the new lifestyle levels. Copied
# here on purpose: a migration describes the data as it was at this point, so it
# must not import the app's current mapping.
LEGACY_ACTIVITY_TO_LIFESTYLE = {
    "sedentary": "desk",
    "light": "mixed",
    "moderate": "mixed",
    "active": "on_feet",
    "extreme": "on_feet",
}


def upgrade() -> None:
    """Habitual lifestyle activity, and minutes per training session.

    Every existing row already says how active the user is, in the old
    five-step field, so the new column is filled from it instead of asking the
    user for something the database already knows. A row whose stored value is
    missing or unrecognised stays NULL, and the API falls back with a note that
    tells the user to set it.
    """
    with op.batch_alter_table("users", schema=None) as batch_op:
        batch_op.add_column(sa.Column("lifestyle_activity", sa.String(), nullable=True))
        batch_op.add_column(sa.Column("session_minutes", sa.Integer(), nullable=True))

    connection = op.get_bind()
    for legacy, lifestyle in LEGACY_ACTIVITY_TO_LIFESTYLE.items():
        connection.execute(
            sa.text(
                "UPDATE users SET lifestyle_activity = :lifestyle "
                "WHERE lifestyle_activity IS NULL "
                "AND lower(trim(activity_level)) = :legacy"
            ),
            {"lifestyle": lifestyle, "legacy": legacy},
        )


def downgrade() -> None:
    with op.batch_alter_table("users", schema=None) as batch_op:
        batch_op.drop_column("session_minutes")
        batch_op.drop_column("lifestyle_activity")
