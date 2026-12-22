"""add estimated_minutes and planned_start to tasks

Revision ID: d5b8e3f1a6c2
Revises: c1f4a9d2b7e8
"""
from alembic import op
import sqlalchemy as sa

revision = "d5b8e3f1a6c2"
down_revision = "c1f4a9d2b7e8"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("tasks", sa.Column("estimated_minutes", sa.Integer(), nullable=True))
    op.add_column("tasks", sa.Column("planned_start", sa.DateTime(timezone=True), nullable=True))


def downgrade() -> None:
    op.drop_column("tasks", "planned_start")
    op.drop_column("tasks", "estimated_minutes")
