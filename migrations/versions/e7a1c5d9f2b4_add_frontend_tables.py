"""add tables and columns for the new frontend

Revision ID: e7a1c5d9f2b4
Revises: d5b8e3f1a6c2

Only adds things, so the live (old) code keeps working on the same database.
"""
from alembic import op
import sqlalchemy as sa

revision = "e7a1c5d9f2b4"
down_revision = "d5b8e3f1a6c2"
branch_labels = None
depends_on = None

NEW_TABLES = ["profiles", "areas", "projects", "habits", "habit_logs",
              "events", "notes", "focus_sessions"]


def pk():
    return sa.Column("id", sa.Integer(), primary_key=True)


def owner():
    return sa.Column("user_id", sa.Uuid(), nullable=False)


def title():
    return sa.Column("title", sa.String(200), nullable=False)


def text(name):
    return sa.Column(name, sa.Text(), nullable=False, server_default="")


def string(name, size, default):
    return sa.Column(name, sa.String(size), nullable=False, server_default=default)


def number(name, default):
    return sa.Column(name, sa.Integer(), nullable=False, server_default=default)


def flag(name):
    return sa.Column(name, sa.Boolean(), nullable=False, server_default=sa.false())


def created():
    return sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now())


def index(table, *columns):
    for column in columns:
        op.create_index(f"ix_{table}_{column}", table, [column])


def upgrade() -> None:
    op.create_table(
        "profiles",
        sa.Column("user_id", sa.Uuid(), primary_key=True),
        string("name", 100, ""),
        flag("dark"),
        sa.Column("study_hours", sa.Float(), nullable=False, server_default="3"),
        string("study_start", 5, "17:00"),
        created(),
    )

    op.create_table(
        "areas", pk(), owner(), title(), text("about"),
        sa.UniqueConstraint("user_id", "title", name="uq_areas_user_title"),
    )
    index("areas", "id", "user_id")

    op.create_table(
        "projects", pk(), owner(), title(), text("about"), text("steps"),
        string("status", 10, "Planned"),
        sa.Column("goal_id", sa.Integer(), sa.ForeignKey("goals.id", ondelete="SET NULL")),
        sa.Column("area_id", sa.Integer(), sa.ForeignKey("areas.id", ondelete="SET NULL")),
        sa.Column("due", sa.Date()),
        number("progress", "0"),
        created(),
    )
    index("projects", "id", "user_id", "goal_id", "area_id")

    op.create_table(
        "habits", pk(), owner(), title(), string("routine", 100, ""),
        sa.Column("area_id", sa.Integer(), sa.ForeignKey("areas.id", ondelete="SET NULL")),
        created(),
    )
    index("habits", "id", "user_id", "area_id")

    op.create_table(
        "habit_logs", pk(), owner(),
        sa.Column("habit_id", sa.Integer(), sa.ForeignKey("habits.id", ondelete="CASCADE"), nullable=False),
        sa.Column("day", sa.Date(), nullable=False),
        sa.UniqueConstraint("habit_id", "day", name="uq_habit_logs_habit_day"),
    )
    index("habit_logs", "id", "user_id", "habit_id")

    op.create_table(
        "events", pk(), owner(), title(),
        sa.Column("day", sa.Date(), nullable=False),
        string("time", 5, ""),
    )
    index("events", "id", "user_id")

    op.create_table(
        "notes", pk(), owner(), title(), text("body"), text("tags"),
        sa.Column("area_id", sa.Integer(), sa.ForeignKey("areas.id", ondelete="SET NULL")),
        created(),
    )
    index("notes", "id", "user_id", "area_id")

    op.create_table(
        "focus_sessions", pk(), owner(),
        sa.Column("day", sa.Date(), nullable=False),
        sa.Column("minutes", sa.Integer(), nullable=False),
        string("task_title", 200, ""),
        created(),
    )
    index("focus_sessions", "id", "user_id")

    for column in (text("steps"), string("level", 10, "Yearly"), number("progress", "0"),
                   sa.Column("parent_id", sa.Integer()), sa.Column("area_id", sa.Integer())):
        op.add_column("goals", column)

    for column in (text("steps"), string("status", 10, "To do"), string("repeat", 10, "Never"),
                   text("tags"), sa.Column("completed_on", sa.Date()), flag("spawned"),
                   sa.Column("project_id", sa.Integer()), sa.Column("area_id", sa.Integer())):
        op.add_column("tasks", column)

    for table, column, target in (("goals", "parent_id", "goals"), ("goals", "area_id", "areas"),
                                  ("tasks", "project_id", "projects"), ("tasks", "area_id", "areas")):
        op.create_foreign_key(f"fk_{table}_{column}", table, target, [column], ["id"], ondelete="SET NULL")
        index(table, column)

    # Supabase's public key can reach any table that has RLS off
    for table in NEW_TABLES:
        op.execute(f"ALTER TABLE {table} ENABLE ROW LEVEL SECURITY")


def downgrade() -> None:
    for table, column in (("goals", "parent_id"), ("goals", "area_id"),
                          ("tasks", "project_id"), ("tasks", "area_id")):
        op.drop_constraint(f"fk_{table}_{column}", table, type_="foreignkey")
        op.drop_index(f"ix_{table}_{column}", table_name=table)

    for column in ("steps", "level", "progress", "parent_id", "area_id"):
        op.drop_column("goals", column)

    for column in ("steps", "status", "repeat", "tags", "completed_on", "spawned",
                   "project_id", "area_id"):
        op.drop_column("tasks", column)

    for table in reversed(NEW_TABLES):
        op.drop_table(table)
