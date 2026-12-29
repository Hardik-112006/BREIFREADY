"""Enrich schema with scenario options, assessment breakdowns, FKs, and unique brief version constraint.

Revision ID: 0002_enrich_schema_constraints
Revises: 0001_initial_schema
Create Date: 2026-12-29
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "0002_enrich_schema_constraints"
down_revision: Union[str, None] = "0001_initial_schema"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("scenarios", sa.Column("available_options", sa.Text(), nullable=True))

    op.add_column(
        "feasibility_assessments",
        sa.Column("budget_assessment", sa.String(length=50), nullable=True),
    )
    op.add_column(
        "feasibility_assessments",
        sa.Column("timeline_assessment", sa.String(length=50), nullable=True),
    )
    op.add_column(
        "feasibility_assessments",
        sa.Column("feature_assessment", sa.String(length=50), nullable=True),
    )

    with op.batch_alter_table("scope_changes") as batch_op:
        batch_op.add_column(sa.Column("scope_id", sa.Integer(), nullable=True))
        batch_op.create_index("ix_scope_changes_scope_id", ["scope_id"], unique=False)
        batch_op.create_foreign_key(
            "fk_scope_changes_scope_id",
            "approved_scopes",
            ["scope_id"],
            ["id"],
            ondelete="SET NULL",
        )

    with op.batch_alter_table("brief_versions") as batch_op:
        batch_op.create_unique_constraint(
            "uq_brief_versions_project_ver", ["project_id", "version_number"]
        )

    with op.batch_alter_table("client_responses") as batch_op:
        batch_op.add_column(sa.Column("question_id", sa.Integer(), nullable=True))
        batch_op.create_index("ix_client_responses_question_id", ["question_id"], unique=False)
        batch_op.create_foreign_key(
            "fk_client_responses_question_id",
            "questions",
            ["question_id"],
            ["id"],
            ondelete="SET NULL",
        )

    with op.batch_alter_table("approval_records") as batch_op:
        batch_op.add_column(sa.Column("approver_id", sa.Integer(), nullable=True))
        batch_op.add_column(sa.Column("approved_at", sa.DateTime(timezone=True), nullable=True))
        batch_op.create_index("ix_approval_records_approver_id", ["approver_id"], unique=False)
        batch_op.create_foreign_key(
            "fk_approval_records_approver_id",
            "users",
            ["approver_id"],
            ["id"],
            ondelete="SET NULL",
        )


def downgrade() -> None:
    with op.batch_alter_table("approval_records") as batch_op:
        batch_op.drop_constraint("fk_approval_records_approver_id", type_="foreignkey")
        batch_op.drop_index("ix_approval_records_approver_id")
        batch_op.drop_column("approved_at")
        batch_op.drop_column("approver_id")

    with op.batch_alter_table("client_responses") as batch_op:
        batch_op.drop_constraint("fk_client_responses_question_id", type_="foreignkey")
        batch_op.drop_index("ix_client_responses_question_id")
        batch_op.drop_column("question_id")

    with op.batch_alter_table("brief_versions") as batch_op:
        batch_op.drop_constraint("uq_brief_versions_project_ver", type_="unique")

    with op.batch_alter_table("scope_changes") as batch_op:
        batch_op.drop_constraint("fk_scope_changes_scope_id", type_="foreignkey")
        batch_op.drop_index("ix_scope_changes_scope_id")
        batch_op.drop_column("scope_id")

    op.drop_column("feasibility_assessments", "feature_assessment")
    op.drop_column("feasibility_assessments", "timeline_assessment")
    op.drop_column("feasibility_assessments", "budget_assessment")
    op.drop_column("scenarios", "available_options")
