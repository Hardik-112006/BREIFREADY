"""BriefVersion, ClientResponse, and ApprovalRecord ORM models."""

from datetime import datetime
from typing import TYPE_CHECKING, List, Optional

from sqlalchemy import Boolean, DateTime, Float, ForeignKey, Index, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin, utc_now

if TYPE_CHECKING:
    from app.models.project import Project


class BriefVersion(TimestampMixin, Base):
    """Editable, versioned structured project brief."""

    __tablename__ = "brief_versions"
    __table_args__ = (
        Index("ix_brief_versions_project_ver", "project_id", "version_number"),
        UniqueConstraint("project_id", "version_number", name="uq_brief_versions_project_ver"),
    )

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    project_id: Mapped[int] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    version_number: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    title: Mapped[str] = mapped_column(String(250), nullable=False)
    content_markdown: Mapped[str] = mapped_column(Text, nullable=False)
    mutual_understanding_score: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    is_locked: Mapped[bool] = mapped_column(Boolean, default=False, server_default="false", nullable=False)
    status: Mapped[str] = mapped_column(String(50), default="draft", nullable=False)

    project: Mapped["Project"] = relationship("Project", back_populates="brief_versions")
    approval_records: Mapped[List["ApprovalRecord"]] = relationship(
        "ApprovalRecord", back_populates="brief_version", cascade="all, delete-orphan"
    )


class ClientResponse(TimestampMixin, Base):
    """Client review feedback and expectation alignment record."""

    __tablename__ = "client_responses"
    __table_args__ = (Index("ix_client_responses_project_status", "project_id", "status"),)

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    project_id: Mapped[int] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    question_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("questions.id", ondelete="SET NULL"),
        index=True,
        nullable=True,
    )
    responder_name: Mapped[str] = mapped_column(String(150), nullable=False)
    response_summary: Mapped[str] = mapped_column(Text, nullable=False)
    alignment_notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    understanding_rating: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    status: Mapped[str] = mapped_column(String(50), default="submitted", nullable=False)

    project: Mapped["Project"] = relationship("Project", back_populates="client_responses")


class ApprovalRecord(TimestampMixin, Base):
    """Immutable audit record of client/developer brief approval decisions."""

    __tablename__ = "approval_records"
    __table_args__ = (Index("ix_approval_records_project_status", "project_id", "status"),)

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    project_id: Mapped[int] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    brief_version_id: Mapped[int] = mapped_column(
        ForeignKey("brief_versions.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    approver_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"),
        index=True,
        nullable=True,
    )
    approver_name: Mapped[str] = mapped_column(String(150), nullable=False)
    approver_role: Mapped[str] = mapped_column(String(50), default="client", nullable=False)
    decision: Mapped[str] = mapped_column(String(50), default="approved", nullable=False)
    source: Mapped[str] = mapped_column(
        String(30), default="recorded_by_freelancer", server_default="recorded_by_freelancer", nullable=False
    )  # client_account | client_link | recorded_by_freelancer
    comments: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    approved_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, nullable=False
    )
    status: Mapped[str] = mapped_column(String(50), default="recorded", nullable=False)

    project: Mapped["Project"] = relationship("Project", back_populates="approval_records")
    brief_version: Mapped["BriefVersion"] = relationship(
        "BriefVersion", back_populates="approval_records"
    )
