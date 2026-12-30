"""Link clients and freelancers to projects, record who approved, and store development plans.

Revision ID: 0004_client_freelancer_link
Revises: 0003_discovery_and_origin
Create Date: 2026-12-30
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "0004_client_freelancer_link"
down_revision: Union[str, None] = "0003_discovery_and_origin"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    with op.batch_alter_table("projects") as batch_op:
        batch_op.add_column(sa.Column("client_id", sa.Integer(), nullable=True))
        batch_op.add_column(sa.Column("freelancer_id", sa.Integer(), nullable=True))
        batch_op.add_column(sa.Column("invite_token", sa.String(length=64), nullable=True))
        batch_op.add_column(sa.Column("followups_sent_at", sa.DateTime(timezone=True), nullable=True))
        batch_op.create_foreign_key("fk_projects_client_id", "users", ["client_id"], ["id"], ondelete="SET NULL")
        batch_op.create_foreign_key("fk_projects_freelancer_id", "users", ["freelancer_id"], ["id"], ondelete="SET NULL")
    op.create_index("ix_projects_client_id", "projects", ["client_id"])
    op.create_index("ix_projects_freelancer_id", "projects", ["freelancer_id"])
    op.create_index("ix_projects_invite_token", "projects", ["invite_token"], unique=True)
    # Existing projects: the creator is the client or the freelancer, depending on their account.
    op.execute("UPDATE projects SET client_id = owner_id WHERE owner_id IN (SELECT id FROM users WHERE role = 'client')")
    op.execute("UPDATE projects SET freelancer_id = owner_id WHERE client_id IS NULL")
    op.add_column(
        "approval_records",
        sa.Column("source", sa.String(length=30), server_default="recorded_by_freelancer", nullable=False),
    )
    op.create_table(
        "development_plans",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("project_id", sa.Integer(), nullable=False),
        sa.Column("brief_version_id", sa.Integer(), nullable=False),
        sa.Column("phases", sa.JSON(), nullable=False),
        sa.Column("total_hours", sa.Float(), nullable=False),
        sa.Column("total_weeks", sa.Integer(), nullable=False),
        sa.Column("source", sa.String(length=20), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["project_id"], ["projects.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["brief_version_id"], ["brief_versions.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_development_plans_id", "development_plans", ["id"])
    op.create_index("ix_development_plans_project_id", "development_plans", ["project_id"], unique=True)


def downgrade() -> None:
    op.drop_table("development_plans")
    with op.batch_alter_table("approval_records") as batch_op:
        batch_op.drop_column("source")
    for column in ("invite_token", "freelancer_id", "client_id"):
        op.drop_index(f"ix_projects_{column}", table_name="projects")
    with op.batch_alter_table("projects") as batch_op:
        batch_op.drop_constraint("fk_projects_freelancer_id", type_="foreignkey")
        batch_op.drop_constraint("fk_projects_client_id", type_="foreignkey")
        for column in ("followups_sent_at", "invite_token", "freelancer_id", "client_id"):
            batch_op.drop_column(column)
