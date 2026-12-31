"""Add workflow status, ScenarioStress tracking, build completion, and client delivery fields.

Revision ID: 0005_workflow_and_delivery
Revises: 0004_client_freelancer_link
Create Date: 2026-12-31
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "0005_workflow_and_delivery"
down_revision: Union[str, None] = "0004_client_freelancer_link"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    with op.batch_alter_table("projects") as batch_op:
        batch_op.add_column(sa.Column("scenario_tested_at", sa.DateTime(timezone=True), nullable=True))
        batch_op.add_column(sa.Column("workflow_status", sa.String(length=50), nullable=True))
        batch_op.add_column(
            sa.Column("build_completed", sa.Boolean(), server_default=sa.false(), nullable=False)
        )
        batch_op.add_column(sa.Column("build_completed_at", sa.DateTime(timezone=True), nullable=True))
        batch_op.add_column(sa.Column("delivery_url", sa.String(length=500), nullable=True))
        batch_op.add_column(
            sa.Column("delivery_status", sa.String(length=30), server_default="pending", nullable=False)
        )
        batch_op.add_column(sa.Column("delivered_at", sa.DateTime(timezone=True), nullable=True))


def downgrade() -> None:
    with op.batch_alter_table("projects") as batch_op:
        batch_op.drop_column("delivered_at")
        batch_op.drop_column("delivery_status")
        batch_op.drop_column("delivery_url")
        batch_op.drop_column("build_completed_at")
        batch_op.drop_column("build_completed")
        batch_op.drop_column("workflow_status")
        batch_op.drop_column("scenario_tested_at")
