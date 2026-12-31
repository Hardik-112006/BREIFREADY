"""Add brief_versions.is_locked and rich MCQ metadata columns on questions.

Revision ID: 0007_brief_lock_and_mcq_fields
Revises: 0006_followup_submit_and_mcqs
Create Date: 2026-12-31
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "0007_brief_lock_and_mcq_fields"
down_revision: Union[str, None] = "0006_followup_submit_and_mcqs"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    with op.batch_alter_table("brief_versions") as batch_op:
        batch_op.add_column(
            sa.Column("is_locked", sa.Boolean(), server_default=sa.false(), nullable=False)
        )

    with op.batch_alter_table("questions") as batch_op:
        batch_op.add_column(sa.Column("bank_question_id", sa.String(length=30), nullable=True))
        batch_op.add_column(
            sa.Column("multi_select", sa.Boolean(), server_default=sa.false(), nullable=False)
        )
        batch_op.add_column(
            sa.Column("allow_other", sa.Boolean(), server_default=sa.true(), nullable=False)
        )
        batch_op.add_column(
            sa.Column("is_required", sa.Boolean(), server_default=sa.true(), nullable=False)
        )
        batch_op.add_column(sa.Column("selected_options", sa.Text(), nullable=True))
        batch_op.add_column(sa.Column("client_comment", sa.Text(), nullable=True))
        batch_op.add_column(sa.Column("batch_id", sa.String(length=64), nullable=True))


def downgrade() -> None:
    with op.batch_alter_table("questions") as batch_op:
        batch_op.drop_column("batch_id")
        batch_op.drop_column("client_comment")
        batch_op.drop_column("selected_options")
        batch_op.drop_column("is_required")
        batch_op.drop_column("allow_other")
        batch_op.drop_column("multi_select")
        batch_op.drop_column("bank_question_id")

    with op.batch_alter_table("brief_versions") as batch_op:
        batch_op.drop_column("is_locked")
