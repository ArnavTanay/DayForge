"""add user_id to tasks and goals, enable RLS

Revision ID: c1f4a9d2b7e8
Revises: a92cc4705e26

WARNING: deletes ALL existing tasks and goals (old test data has no owner).
"""
from alembic import op
import sqlalchemy as sa

revision = "c1f4a9d2b7e8"
down_revision = "a92cc4705e26"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("DELETE FROM tasks")
    op.execute("DELETE FROM goals")

    for table in ("goals", "tasks"):
        op.add_column(table, sa.Column("user_id", sa.Uuid(), nullable=False))
        op.create_index(f"ix_{table}_user_id", table, ["user_id"])

    # The publishable key is public. RLS with no policies blocks Supabase's
    # auto-generated REST API; the backend connects as the table owner.
    for table in ("goals", "tasks", "alembic_version"):
        op.execute(f"ALTER TABLE {table} ENABLE ROW LEVEL SECURITY")


def downgrade() -> None:
    for table in ("goals", "tasks", "alembic_version"):
        op.execute(f"ALTER TABLE {table} DISABLE ROW LEVEL SECURITY")

    for table in ("goals", "tasks"):
        op.drop_index(f"ix_{table}_user_id", table_name=table)
        op.drop_column(table, "user_id")
