"""ScopeGuard Agent skeleton for tracking approved scope and scope-change impact."""

from dataclasses import dataclass, field
from typing import Any, List, Optional


@dataclass
class ScopeGuardInput:
    """Input payload for evaluating a proposed scope change against approved baseline."""

    project_id: int
    approved_scope_items: List[str] = field(default_factory=list)
    proposed_change_description: str = ""


@dataclass
class ScopeGuardOutput:
    """Output structure describing scope drift and cost/timeline impact."""

    project_id: int
    is_out_of_scope: bool = False
    impact_hours: float = 0.0
    impact_cost: float = 0.0
    impact_timeline_days: int = 0
    impact_notes: str = ""
    status: str = "placeholder"


class ScopeGuardAgent:
    """Tracks approved scope baselines and evaluates incoming scope changes."""

    def __init__(self, gemini_service: Optional[Any] = None) -> None:
        """Initialize the ScopeGuard Agent."""
        self.gemini_service = gemini_service
        self.agent_name = "ScopeGuardAgent"

    def analyze_scope_change(self, payload: ScopeGuardInput) -> ScopeGuardOutput:
        """Compare a proposed change against the approved scope baseline.

        TODO:
            - Classify change requests as in-scope clarification vs. net-new scope.
            - Estimate hours, cost, and timeline impact for change-order approval.
        """
        return ScopeGuardOutput(
            project_id=payload.project_id,
            impact_notes="ScopeGuard placeholder - impact analysis not yet implemented.",
            status="placeholder",
        )
