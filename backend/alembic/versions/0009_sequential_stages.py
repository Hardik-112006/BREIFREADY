"""Add question_round and step1_verified_at to projects.

Revision ID: 0009_sequential_stages
Revises: 0008_password_reset_tokens
Create Date: 2026-12-31 18:00:00
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "0009_sequential_stages"
down_revision: Union[str, None] = "0008_password_reset_tokens"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "projects",
        sa.Column("question_round", sa.Integer(), server_default="0", nullable=False),
    )
    op.add_column(
        "projects",
        sa.Column("step1_verified_at", sa.DateTime(timezone=True), nullable=True),
    )


def downgrade() -> None:
    op.drop_column("projects", "step1_verified_at")
    op.drop_column("projects", "question_round")
