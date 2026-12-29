"""Add conditional discovery tables and row origin tracking.

Revision ID: 0003_discovery_and_origin
Revises: 0002_enrich_schema_constraints
Create Date: 2026-12-29
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "0003_discovery_and_origin"
down_revision: Union[str, None] = "0002_enrich_schema_constraints"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

ORIGIN_TABLES = ("requirements", "evidence", "questions", "scenarios", "feasibility_assessments")
# Declared by the models since 0001 but never created by a migration.
MISSING_INDEXES = (
    ("approval_records", "brief_version_id"),
    ("approval_records", "project_id"),
    ("approved_scopes", "project_id"),
    ("brief_versions", "project_id"),
    ("client_responses", "project_id"),
    ("feasibility_assessments", "project_id"),
    ("questions", "requirement_id"),
    ("scope_changes", "project_id"),
)


def upgrade() -> None:
    op.create_table(
        "discovery_sessions",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("project_id", sa.Integer(), nullable=False),
        sa.Column("status", sa.String(length=50), nullable=False),
        sa.Column("share_token", sa.String(length=64), nullable=True),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["project_id"], ["projects.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_discovery_sessions_id", "discovery_sessions", ["id"])
    op.create_index(
        "ix_discovery_sessions_project_id", "discovery_sessions", ["project_id"], unique=True
    )
    op.create_index(
        "ix_discovery_sessions_share_token", "discovery_sessions", ["share_token"], unique=True
    )
    op.create_table(
        "discovery_answers",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("session_id", sa.Integer(), nullable=False),
        sa.Column("question_id", sa.String(length=10), nullable=False),
        sa.Column("options", sa.JSON(), nullable=False),
        sa.Column("detail", sa.Text(), nullable=True),
        sa.Column("answered_by", sa.String(length=30), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["session_id"], ["discovery_sessions.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "session_id", "question_id", name="uq_discovery_answers_session_question"
        ),
    )
    op.create_index("ix_discovery_answers_id", "discovery_answers", ["id"])
    op.create_index("ix_discovery_answers_session_id", "discovery_answers", ["session_id"])
    for table in ORIGIN_TABLES:
        op.add_column(
            table,
            sa.Column("origin", sa.String(length=20), server_default="manual", nullable=False),
        )
    for table, column in MISSING_INDEXES:
        op.create_index(f"ix_{table}_{column}", table, [column])
    op.execute("UPDATE approval_records SET approved_at = created_at WHERE approved_at IS NULL")
    with op.batch_alter_table("approval_records") as batch_op:
        batch_op.alter_column(
            "approved_at", existing_type=sa.DateTime(timezone=True), nullable=False
        )


def downgrade() -> None:
    with op.batch_alter_table("approval_records") as batch_op:
        batch_op.alter_column(
            "approved_at", existing_type=sa.DateTime(timezone=True), nullable=True
        )
    for table, column in reversed(MISSING_INDEXES):
        op.drop_index(f"ix_{table}_{column}", table_name=table)
    for table in reversed(ORIGIN_TABLES):
        with op.batch_alter_table(table) as batch_op:
            batch_op.drop_column("origin")
    op.drop_table("discovery_answers")
    op.drop_table("discovery_sessions")
