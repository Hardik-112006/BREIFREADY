"""DevelopmentPlan ORM model."""

from typing import TYPE_CHECKING

from sqlalchemy import JSON, Float, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin

if TYPE_CHECKING:
    from app.models.project import Project


class DevelopmentPlan(TimestampMixin, Base):
    """The freelancer's work plan for the approved brief. One per project, replaced when rebuilt."""

    __tablename__ = "development_plans"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    project_id: Mapped[int] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), unique=True, index=True, nullable=False
    )
    brief_version_id: Mapped[int] = mapped_column(
        ForeignKey("brief_versions.id", ondelete="CASCADE"), nullable=False
    )
    phases: Mapped[list] = mapped_column(JSON, nullable=False)
    total_hours: Mapped[float] = mapped_column(Float, nullable=False)
    total_weeks: Mapped[int] = mapped_column(Integer, nullable=False)
    source: Mapped[str] = mapped_column(String(20), default="rules", nullable=False)  # gemini | rules

    project: Mapped["Project"] = relationship("Project", back_populates="development_plan")
