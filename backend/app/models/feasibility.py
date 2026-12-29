"""FeasibilityAssessment, ApprovedScope, and ScopeChange ORM models."""

from typing import TYPE_CHECKING, List, Optional

from sqlalchemy import Float, ForeignKey, Index, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin

if TYPE_CHECKING:
    from app.models.project import Project


class FeasibilityAssessment(TimestampMixin, Base):
    """RealityCheck feasibility evaluation for budget, timeline, and features."""

    __tablename__ = "feasibility_assessments"
    __table_args__ = (Index("ix_feasibility_project_status", "project_id", "status"),)

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    project_id: Mapped[int] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    estimated_budget: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    client_budget: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    estimated_weeks: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    client_timeline_weeks: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    feasibility_score: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    budget_assessment: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    timeline_assessment: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    feature_assessment: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    risk_summary: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    recommendations: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    status: Mapped[str] = mapped_column(String(50), default="draft", nullable=False)
    origin: Mapped[str] = mapped_column(
        String(20), default="manual", server_default="manual", nullable=False
    )  # manual | analysis (analysis rows are replaced when the analysis is re-run)

    project: Mapped["Project"] = relationship(
        "Project", back_populates="feasibility_assessments"
    )


class ApprovedScope(TimestampMixin, Base):
    """Baseline approved scope item tracked by ScopeGuard."""

    __tablename__ = "approved_scopes"
    __table_args__ = (Index("ix_approved_scopes_project_status", "project_id", "status"),)

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    project_id: Mapped[int] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    scope_title: Mapped[str] = mapped_column(String(250), nullable=False)
    scope_details: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    deliverables: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    baseline_hours: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    baseline_cost: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    status: Mapped[str] = mapped_column(String(50), default="active", nullable=False)

    project: Mapped["Project"] = relationship("Project", back_populates="approved_scopes")
    scope_changes: Mapped[List["ScopeChange"]] = relationship(
        "ScopeChange", back_populates="approved_scope"
    )


class ScopeChange(TimestampMixin, Base):
    """Requested or detected change against the approved project scope."""

    __tablename__ = "scope_changes"
    __table_args__ = (Index("ix_scope_changes_project_status", "project_id", "status"),)

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    project_id: Mapped[int] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    scope_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("approved_scopes.id", ondelete="SET NULL"),
        index=True,
        nullable=True,
    )
    change_title: Mapped[str] = mapped_column(String(250), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    impact_hours: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    impact_cost: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    impact_timeline_days: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    requested_by: Mapped[Optional[str]] = mapped_column(String(150), nullable=True)
    status: Mapped[str] = mapped_column(String(50), default="pending", nullable=False)

    project: Mapped["Project"] = relationship("Project", back_populates="scope_changes")
    approved_scope: Mapped[Optional["ApprovedScope"]] = relationship(
        "ApprovedScope", back_populates="scope_changes"
    )
