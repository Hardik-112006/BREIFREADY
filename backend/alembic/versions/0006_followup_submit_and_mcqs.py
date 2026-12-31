"""Add followups_submitted_at, client_comments, and question MCQ/condition columns.

Revision ID: 0006_followup_submit_and_mcqs
Revises: 0005_workflow_and_delivery
Create Date: 2026-12-31
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "0006_followup_submit_and_mcqs"
down_revision: Union[str, None] = "0005_workflow_and_delivery"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    with op.batch_alter_table("projects") as batch_op:
        batch_op.add_column(sa.Column("followups_submitted_at", sa.DateTime(timezone=True), nullable=True))
        batch_op.add_column(sa.Column("client_comments", sa.Text(), nullable=True))

    with op.batch_alter_table("questions") as batch_op:
        batch_op.add_column(sa.Column("options", sa.Text(), nullable=True))
        batch_op.add_column(sa.Column("condition_question_id", sa.Integer(), nullable=True))
        batch_op.add_column(sa.Column("condition_expected_answer", sa.String(length=255), nullable=True))


def downgrade() -> None:
    with op.batch_alter_table("questions") as batch_op:
        batch_op.drop_column("condition_expected_answer")
        batch_op.drop_column("condition_question_id")
        batch_op.drop_column("options")

    with op.batch_alter_table("projects") as batch_op:
        batch_op.drop_column("client_comments")
        batch_op.drop_column("followups_submitted_at")
