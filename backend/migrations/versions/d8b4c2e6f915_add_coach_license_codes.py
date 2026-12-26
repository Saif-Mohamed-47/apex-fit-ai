"""Add coach_license_codes: one activation code, spent by one coach.

This migration has to survive a database where the table already exists. The
app creates its tables at import time, so a deploy that carried the model but
not yet this file left the table behind; the next deploy then failed with
DuplicateTable and took the whole service down. So the table is created only
when it is missing, and anything partial is completed instead of assumed.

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

TABLE = "coach_license_codes"
ID_INDEX = "ix_coach_license_codes_id"
CODE_INDEX = "ix_coach_license_codes_code"


def _columns() -> list:
    return [
        sa.Column("id", sa.Integer(), primary_key=True, nullable=False),
        sa.Column("code", sa.String(), nullable=False),
        sa.Column("status", sa.String(), nullable=False, server_default="unused"),
        sa.Column("plan_months", sa.Integer(), nullable=False, server_default="1"),
        sa.Column("note", sa.String(), nullable=True),
        sa.Column("created_by_admin_id", sa.Integer(), sa.ForeignKey("users.id"), nullable=True),
        sa.Column("created_at", sa.DateTime(), server_default=sa.func.now(), nullable=True),
        sa.Column("used_by_coach_id", sa.Integer(), sa.ForeignKey("users.id"), nullable=True),
        sa.Column("used_at", sa.DateTime(), nullable=True),
    ]


def _has_unique_on_code(inspector) -> bool:
    """A unique index or a unique constraint on `code` — either one is enough."""
    for index in inspector.get_indexes(TABLE):
        if index.get("unique") and index.get("column_names") == ["code"]:
            return True
    for constraint in inspector.get_unique_constraints(TABLE):
        if constraint.get("column_names") == ["code"]:
            return True
    return False


def upgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)

    if not inspector.has_table(TABLE):
        op.create_table(TABLE, *_columns())
    else:
        # Already there (created by the app at import time): add only what this
        # revision would have added, and leave the existing rows alone.
        existing = {column["name"] for column in inspector.get_columns(TABLE)}
        for column in _columns():
            if column.name not in existing:
                op.add_column(TABLE, column)
        inspector = sa.inspect(bind)

    index_names = {index["name"] for index in inspector.get_indexes(TABLE)}
    if ID_INDEX not in index_names:
        op.create_index(ID_INDEX, TABLE, ["id"])
    if not _has_unique_on_code(inspector):
        op.create_index(CODE_INDEX, TABLE, ["code"], unique=True)


def downgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    if not inspector.has_table(TABLE):
        return
    index_names = {index["name"] for index in inspector.get_indexes(TABLE)}
    if CODE_INDEX in index_names:
        op.drop_index(CODE_INDEX, table_name=TABLE)
    if ID_INDEX in index_names:
        op.drop_index(ID_INDEX, table_name=TABLE)
    op.drop_table(TABLE)
