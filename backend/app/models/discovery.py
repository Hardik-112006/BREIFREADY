"""DiscoverySession and DiscoveryAnswer ORM models."""

from datetime import datetime
from typing import TYPE_CHECKING, List, Optional

from sqlalchemy import JSON, DateTime, ForeignKey, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin

if TYPE_CHECKING:
    from app.models.project import Project


class DiscoverySession(TimestampMixin, Base):
    """One conditional questionnaire per project."""

    __tablename__ = "discovery_sessions"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    project_id: Mapped[int] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), unique=True, index=True, nullable=False
    )
    status: Mapped[str] = mapped_column(
        String(50), default="in_progress", nullable=False
    )  # in_progress | completed
    share_token: Mapped[Optional[str]] = mapped_column(
        String(64), unique=True, index=True, nullable=True
    )
    completed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)

    project: Mapped["Project"] = relationship("Project", back_populates="discovery_session")
    answers: Mapped[List["DiscoveryAnswer"]] = relationship(
        "DiscoveryAnswer", back_populates="session", cascade="all, delete-orphan"
    )


class DiscoveryAnswer(TimestampMixin, Base):
    """Structured answer stored against a stable question ID such as S05Q03."""

    __tablename__ = "discovery_answers"
    __table_args__ = (
        UniqueConstraint("session_id", "question_id", name="uq_discovery_answers_session_question"),
    )

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    session_id: Mapped[int] = mapped_column(
        ForeignKey("discovery_sessions.id", ondelete="CASCADE"), index=True, nullable=False
    )
    question_id: Mapped[str] = mapped_column(String(10), nullable=False)
    options: Mapped[list] = mapped_column(JSON, nullable=False)
    detail: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    answered_by: Mapped[str] = mapped_column(
        String(30), default="freelancer", nullable=False
    )  # freelancer | client

    session: Mapped["DiscoverySession"] = relationship("DiscoverySession", back_populates="answers")
