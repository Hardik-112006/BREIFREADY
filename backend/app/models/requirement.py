"""Requirement, Evidence, Question, and Scenario ORM models."""

from typing import TYPE_CHECKING, List, Optional

from sqlalchemy import Boolean, Float, ForeignKey, Index, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin

if TYPE_CHECKING:
    from app.models.project import Project


class Requirement(TimestampMixin, Base):
    """Extracted requirement classified as confirmed, unclear, or missing."""

    __tablename__ = "requirements"
    __table_args__ = (
        Index("ix_requirements_project_category", "project_id", "category"),
        Index("ix_requirements_project_status", "project_id", "status"),
    )

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    project_id: Mapped[int] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    title: Mapped[str] = mapped_column(String(250), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    category: Mapped[str] = mapped_column(
        String(50), default="unclear", nullable=False
    )  # confirmed | unclear | missing
    priority: Mapped[str] = mapped_column(String(30), default="medium", nullable=False)
    confidence_score: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    status: Mapped[str] = mapped_column(String(50), default="open", nullable=False)
    origin: Mapped[str] = mapped_column(
        String(20), default="manual", server_default="manual", nullable=False
    )  # manual | analysis (analysis rows are replaced when the analysis is re-run)

    project: Mapped["Project"] = relationship("Project", back_populates="requirements")
    evidence_items: Mapped[List["Evidence"]] = relationship(
        "Evidence", back_populates="requirement", cascade="all, delete-orphan"
    )
    questions: Mapped[List["Question"]] = relationship(
        "Question", back_populates="requirement", cascade="all, delete-orphan"
    )


class Evidence(TimestampMixin, Base):
    """Exact client quotation, vague-word flag, or contradiction linked to a requirement."""

    __tablename__ = "evidence"
    __table_args__ = (Index("ix_evidence_project_req", "project_id", "requirement_id"),)

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    project_id: Mapped[int] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    requirement_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("requirements.id", ondelete="SET NULL"),
        index=True,
        nullable=True,
    )
    quote_text: Mapped[str] = mapped_column(Text, nullable=False)
    source_reference: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    vague_terms: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    has_contradiction: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    validation_notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    status: Mapped[str] = mapped_column(String(50), default="pending", nullable=False)
    origin: Mapped[str] = mapped_column(
        String(20), default="manual", server_default="manual", nullable=False
    )  # manual | analysis (analysis rows are replaced when the analysis is re-run)

    project: Mapped["Project"] = relationship("Project", back_populates="evidence_items")
    requirement: Mapped[Optional["Requirement"]] = relationship(
        "Requirement", back_populates="evidence_items"
    )


class Question(TimestampMixin, Base):
    """Ranked clarification question generated for the client."""

    __tablename__ = "questions"
    __table_args__ = (Index("ix_questions_project_rank", "project_id", "rank_order"),)

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    project_id: Mapped[int] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    requirement_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("requirements.id", ondelete="SET NULL"),
        index=True,
        nullable=True,
    )
    question_text: Mapped[str] = mapped_column(Text, nullable=False)
    rationale: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    rank_order: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    bank_question_id: Mapped[Optional[str]] = mapped_column(String(30), nullable=True)
    multi_select: Mapped[bool] = mapped_column(Boolean, default=False, server_default="false", nullable=False)
    allow_other: Mapped[bool] = mapped_column(Boolean, default=True, server_default="true", nullable=False)
    is_required: Mapped[bool] = mapped_column(Boolean, default=True, server_default="true", nullable=False)
    options: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    selected_options: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    client_comment: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    batch_id: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    condition_question_id: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    condition_expected_answer: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    answer_text: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    status: Mapped[str] = mapped_column(String(50), default="unanswered", nullable=False)
    origin: Mapped[str] = mapped_column(
        String(20), default="manual", server_default="manual", nullable=False
    )  # manual | analysis (analysis rows are replaced when the analysis is re-run)

    project: Mapped["Project"] = relationship("Project", back_populates="questions")
    requirement: Mapped[Optional["Requirement"]] = relationship(
        "Requirement", back_populates="questions"
    )


class Scenario(TimestampMixin, Base):
    """Edge-case scenario stress questionnaire item."""

    __tablename__ = "scenarios"
    __table_args__ = (Index("ix_scenarios_project_status", "project_id", "status"),)

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    project_id: Mapped[int] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    scenario_prompt: Mapped[str] = mapped_column(Text, nullable=False)
    edge_case_category: Mapped[str] = mapped_column(String(100), default="general", nullable=False)
    available_options: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    client_decision: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    risk_level: Mapped[str] = mapped_column(String(30), default="medium", nullable=False)
    status: Mapped[str] = mapped_column(String(50), default="pending", nullable=False)
    origin: Mapped[str] = mapped_column(
        String(20), default="manual", server_default="manual", nullable=False
    )  # manual | analysis (analysis rows are replaced when the analysis is re-run)

    project: Mapped["Project"] = relationship("Project", back_populates="scenarios")
