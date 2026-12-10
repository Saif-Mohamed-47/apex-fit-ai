"""Add coach_notes: the coach's own plan and notes per trainee.

Check-ins carry the trainee's report and one feedback line; a program needs a
row of its own that the coach edits, and it must survive the week it was written
in.

Revision ID: d4f1b7c9a2e6
Revises: c1d5a3f70b42
Create Date: 2026-12-10
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "d4f1b7c9a2e6"
down_revision: Union[str, Sequence[str], None] = "c1d5a3f70b42"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "coach_notes",
        sa.Column("id", sa.Integer(), primary_key=True, nullable=False),
        sa.Column("coach_id", sa.Integer(), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("client_id", sa.Integer(), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("plan", sa.Text(), nullable=True),
        sa.Column("note", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(), server_default=sa.func.now(), nullable=True),
        sa.Column("updated_at", sa.DateTime(), server_default=sa.func.now(), nullable=True),
        sa.UniqueConstraint("coach_id", "client_id", name="uq_coach_note_pair"),
    )
    op.create_index("ix_coach_notes_id", "coach_notes", ["id"])
    op.create_index("ix_coach_notes_coach_id", "coach_notes", ["coach_id"])
    op.create_index("ix_coach_notes_client_id", "coach_notes", ["client_id"])

    # The trainee's training facts live on users. init_db_migrations adds them
    # on SQLite, but it is gated on the dialect, so a Postgres database would
    # keep a users table without them and every User query would fail. Add them
    # here, skipping any the shim already created.
    existing = {column["name"] for column in sa.inspect(op.get_bind()).get_columns("users")}
    for name, column_type in (
        ("injuries", sa.Text()),
        ("available_equipment", sa.Text()),
        ("preferred_days", sa.String()),
        ("preferred_times", sa.String()),
        ("avatar_url", sa.String()),
    ):
        if name not in existing:
            op.add_column("users", sa.Column(name, column_type, nullable=True))


TRAINEE_COLUMNS = ("injuries", "available_equipment", "preferred_days", "preferred_times", "avatar_url")


def downgrade() -> None:
    existing = {column["name"] for column in sa.inspect(op.get_bind()).get_columns("users")}
    for name in TRAINEE_COLUMNS:
        if name in existing:
            with op.batch_alter_table("users") as batch:
                batch.drop_column(name)
    op.drop_index("ix_coach_notes_client_id", table_name="coach_notes")
    op.drop_index("ix_coach_notes_coach_id", table_name="coach_notes")
    op.drop_index("ix_coach_notes_id", table_name="coach_notes")
    op.drop_table("coach_notes")
