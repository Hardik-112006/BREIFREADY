"""Freelancer profile fields and match requests.

Revision ID: 0011_matching
Revises: 0010_build_completed_by
Create Date: 2026-12-31 23:55:00
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "0011_matching"
down_revision: Union[str, None] = "0010_build_completed_by"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # The app also adds missing tables and columns when it starts, so some may already be there.
    inspector = sa.inspect(op.get_bind())
    existing = {column["name"] for column in inspector.get_columns("users")}
    for column in (
        sa.Column("skills", sa.JSON(), nullable=True),
        sa.Column("min_budget", sa.Integer(), nullable=True),
        sa.Column("is_available", sa.Boolean(), server_default=sa.true(), nullable=False),
    ):
        if column.name not in existing:
            op.add_column("users", column)

    if inspector.has_table("match_requests"):
        return
    op.create_table(
        "match_requests",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("project_id", sa.Integer(), nullable=False),
        sa.Column("freelancer_id", sa.Integer(), nullable=False),
        sa.Column("status", sa.String(length=20), nullable=False),
        sa.Column("score", sa.Integer(), nullable=False),
        sa.Column("reasons", sa.JSON(), nullable=False),
        sa.Column("message", sa.Text(), nullable=True),
        sa.Column("decline_reason", sa.Text(), nullable=True),
        sa.Column("responded_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["project_id"], ["projects.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["freelancer_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_match_requests_id", "match_requests", ["id"], unique=False)
    op.create_index("ix_match_requests_project_id", "match_requests", ["project_id"], unique=False)
    op.create_index("ix_match_requests_freelancer_id", "match_requests", ["freelancer_id"], unique=False)
    op.create_index(
        "uq_match_requests_one_pending", "match_requests", ["project_id"], unique=True,
        postgresql_where=sa.text("status = 'pending'"), sqlite_where=sa.text("status = 'pending'"),
    )


def downgrade() -> None:
    op.drop_table("match_requests")
    with op.batch_alter_table("users") as batch_op:
        batch_op.drop_column("is_available")
        batch_op.drop_column("min_budget")
        batch_op.drop_column("skills")
