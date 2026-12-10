"""add foods and meal items

Revision ID: 1d4b9f0c7a21
Revises: 8c24d6e1a903
Create Date: 2026-12-10 04:55:00.000000

"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "1d4b9f0c7a21"
down_revision: Union[str, Sequence[str], None] = "8c24d6e1a903"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Foods carry their own portion units and the source of their numbers."""
    op.create_table(
        "foods",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("name_ar", sa.String(), nullable=False),
        sa.Column("name_en", sa.String(), nullable=False),
        sa.Column("aliases", sa.Text(), nullable=True),
        sa.Column("category", sa.String(), nullable=True),
        sa.Column("kcal", sa.Float(), nullable=False),
        sa.Column("protein_g", sa.Float(), nullable=False),
        sa.Column("carbs_g", sa.Float(), nullable=False),
        sa.Column("fat_g", sa.Float(), nullable=False),
        sa.Column("fiber_g", sa.Float(), nullable=False),
        sa.Column("units", sa.Text(), nullable=True),
        sa.Column("source_type", sa.String(), nullable=False),
        sa.Column("source_url", sa.String(), nullable=False),
        sa.Column("source_note", sa.Text(), nullable=True),
        sa.Column("components", sa.Text(), nullable=True),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("name_ar"),
    )
    op.create_index("ix_foods_id", "foods", ["id"], unique=False)
    op.create_index("ix_foods_name_ar", "foods", ["name_ar"], unique=True)
    op.create_index("ix_foods_category", "foods", ["category"], unique=False)

    op.create_table(
        "meal_items",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("meal_id", sa.Integer(), nullable=False),
        sa.Column("food_id", sa.Integer(), nullable=False),
        sa.Column("quantity", sa.Float(), nullable=False),
        sa.Column("unit", sa.String(), nullable=False),
        sa.Column("grams", sa.Float(), nullable=False),
        sa.Column("kcal", sa.Float(), nullable=False),
        sa.Column("protein_g", sa.Float(), nullable=False),
        sa.Column("carbs_g", sa.Float(), nullable=False),
        sa.Column("fat_g", sa.Float(), nullable=False),
        sa.Column("fiber_g", sa.Float(), nullable=True),
        sa.Column("raw_text", sa.String(), nullable=True),
        sa.ForeignKeyConstraint(["meal_id"], ["meals.id"]),
        sa.ForeignKeyConstraint(["food_id"], ["foods.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_meal_items_id", "meal_items", ["id"], unique=False)
    op.create_index("ix_meal_items_meal_id", "meal_items", ["meal_id"], unique=False)
    op.create_index("ix_meal_items_food_id", "meal_items", ["food_id"], unique=False)


def downgrade() -> None:
    op.drop_index("ix_meal_items_food_id", table_name="meal_items")
    op.drop_index("ix_meal_items_meal_id", table_name="meal_items")
    op.drop_index("ix_meal_items_id", table_name="meal_items")
    op.drop_table("meal_items")
    op.drop_index("ix_foods_category", table_name="foods")
    op.drop_index("ix_foods_name_ar", table_name="foods")
    op.drop_index("ix_foods_id", table_name="foods")
    op.drop_table("foods")
