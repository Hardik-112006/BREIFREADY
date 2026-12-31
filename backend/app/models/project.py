"""Project and ProjectRequest ORM models."""

from datetime import datetime
from typing import TYPE_CHECKING, List, Optional

from sqlalchemy import Boolean, DateTime, ForeignKey, Index, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin

if TYPE_CHECKING:
    from app.models.brief import ApprovalRecord, BriefVersion, ClientResponse
    from app.models.discovery import DiscoverySession
    from app.models.feasibility import ApprovedScope, FeasibilityAssessment, ScopeChange
    from app.models.match import MatchRequest
    from app.models.plan import DevelopmentPlan
    from app.models.requirement import Evidence, Question, Requirement, Scenario
    from app.models.user import User


class Project(TimestampMixin, Base):
    """Top-level client project tracked in BriefReady."""

    __tablename__ = "projects"
    __table_args__ = (Index("ix_projects_owner_status", "owner_id", "status"),)

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    owner_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    client_name: Mapped[str] = mapped_column(String(150), nullable=False)
    client_email: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    summary: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    status: Mapped[str] = mapped_column(String(50), default="draft", index=True, nullable=False)

    # The two sides of the project. The owner is always one of them.
    client_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL", name="fk_projects_client_id"), index=True, nullable=True
    )
    freelancer_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL", name="fk_projects_freelancer_id"), index=True, nullable=True
    )
    invite_token: Mapped[Optional[str]] = mapped_column(
        String(64), unique=True, index=True, nullable=True
    )  # single-use link that lets a freelancer accept a client's project
    followups_sent_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )  # the client sees follow-up questions only after this is set
    followups_submitted_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )  # set when client explicitly submits their follow-up answers
    client_comments: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    scenario_tested_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    question_round: Mapped[int] = mapped_column(
        Integer, default=0, server_default="0", nullable=False
    )
    step1_verified_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    workflow_status: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    build_completed: Mapped[bool] = mapped_column(Boolean, default=False, server_default="false", nullable=False)
    build_completed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    build_completed_by_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL", name="fk_projects_build_completed_by_id"),
        nullable=True,
    )
    delivery_url: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    delivery_status: Mapped[str] = mapped_column(
        String(30), default="pending", server_default="pending", nullable=False
    )
    delivered_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)

    def is_workspace_member(self, user_id: int) -> bool:
        """The creator and the freelancer use the workspace. A linked client uses the client page."""
        return user_id in (self.owner_id, self.freelancer_id)

    owner: Mapped["User"] = relationship("User", back_populates="projects", foreign_keys=[owner_id])
    client: Mapped[Optional["User"]] = relationship("User", foreign_keys=[client_id])
    freelancer: Mapped[Optional["User"]] = relationship("User", foreign_keys=[freelancer_id])
    development_plan: Mapped[Optional["DevelopmentPlan"]] = relationship(
        "DevelopmentPlan", back_populates="project", cascade="all, delete-orphan", uselist=False
    )
    match_requests: Mapped[List["MatchRequest"]] = relationship(
        "MatchRequest", back_populates="project", cascade="all, delete-orphan"
    )
    requests: Mapped[List["ProjectRequest"]] = relationship(
        "ProjectRequest", back_populates="project", cascade="all, delete-orphan"
    )
    requirements: Mapped[List["Requirement"]] = relationship(
        "Requirement", back_populates="project", cascade="all, delete-orphan"
    )
    evidence_items: Mapped[List["Evidence"]] = relationship(
        "Evidence", back_populates="project", cascade="all, delete-orphan"
    )
    questions: Mapped[List["Question"]] = relationship(
        "Question", back_populates="project", cascade="all, delete-orphan"
    )
    scenarios: Mapped[List["Scenario"]] = relationship(
        "Scenario", back_populates="project", cascade="all, delete-orphan"
    )
    feasibility_assessments: Mapped[List["FeasibilityAssessment"]] = relationship(
        "FeasibilityAssessment", back_populates="project", cascade="all, delete-orphan"
    )
    approved_scopes: Mapped[List["ApprovedScope"]] = relationship(
        "ApprovedScope", back_populates="project", cascade="all, delete-orphan"
    )
    scope_changes: Mapped[List["ScopeChange"]] = relationship(
        "ScopeChange", back_populates="project", cascade="all, delete-orphan"
    )
    brief_versions: Mapped[List["BriefVersion"]] = relationship(
        "BriefVersion", back_populates="project", cascade="all, delete-orphan"
    )
    client_responses: Mapped[List["ClientResponse"]] = relationship(
        "ClientResponse", back_populates="project", cascade="all, delete-orphan"
    )
    approval_records: Mapped[List["ApprovalRecord"]] = relationship(
        "ApprovalRecord", back_populates="project", cascade="all, delete-orphan"
    )
    discovery_session: Mapped[Optional["DiscoverySession"]] = relationship(
        "DiscoverySession", back_populates="project", cascade="all, delete-orphan", uselist=False
    )


class ProjectRequest(TimestampMixin, Base):
    """Raw client message, email, or project request submitted for analysis."""

    __tablename__ = "project_requests"
    __table_args__ = (Index("ix_project_requests_project_status", "project_id", "status"),)

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    project_id: Mapped[int] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    source_type: Mapped[str] = mapped_column(String(50), default="email", nullable=False)
    raw_content: Mapped[str] = mapped_column(Text, nullable=False)
    sender_name: Mapped[Optional[str]] = mapped_column(String(150), nullable=True)
    status: Mapped[str] = mapped_column(String(50), default="pending", nullable=False)

    project: Mapped["Project"] = relationship("Project", back_populates="requests")
