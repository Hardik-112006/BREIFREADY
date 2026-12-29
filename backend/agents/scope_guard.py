"""ScopeGuard Agent: compares change requests with the approved scope."""

from dataclasses import dataclass, field
import math
import re
from typing import Any, Dict, List, Optional

from pydantic import BaseModel

from agents.base import BaseAgent
from app.core.config import get_settings

_STOP = set(
    "a an and are as at be by can could for from in into is it like need of on or our please should so "
    "some that the their them there this to us want we will with would you your also add new feature".split()
)
# keywords -> typical extra hours
_KEYWORDS = [
    (r"mobile app|android|ios|native app", 160), (r"payment|checkout|upi|gateway|subscription", 32),
    (r"booking|appointment|calendar|schedul", 36), (r"\bai\b|chatbot|recommend", 60),
    (r"integrat|sync|crm|erp|import|migrat", 30), (r"language|translat|hindi", 14),
    (r"report|dashboard|analytic|export", 20), (r"login|sso|account|role|permission", 24),
    (r"whatsapp|sms|email|notif", 12), (r"upload|file|photo|video|image", 12),
    (r"chat|realtime|real-time|live", 40), (r"\bpage\b|section|banner|text|colou?r", 6),
]


@dataclass
class ScopeGuardInput:
    """A proposed change and the approved baseline."""

    project_id: int
    approved_scope_items: List[str] = field(default_factory=list)
    proposed_change_description: str = ""
    hourly_rate: Optional[float] = None


@dataclass
class ScopeGuardOutput:
    """Whether the change is new work, and its impact."""

    project_id: int
    is_out_of_scope: bool = False
    matched_scope_item: Optional[str] = None
    impact_hours: float = 0.0
    impact_cost: float = 0.0
    impact_timeline_days: int = 0
    impact_notes: str = ""
    status: str = "completed"
    source: str = "rules"


class _Verdict(BaseModel):
    is_out_of_scope: bool
    matched_scope_item: str
    extra_hours: float
    notes: str


_TASK = """Decide whether the proposed change is already covered by the approved scope.
- matched_scope_item: copy the covering item exactly, or leave empty if none covers it.
- is_out_of_scope: true if any part is new work.
- extra_hours: realistic additional hours for one experienced freelancer, 0 if fully covered.
- notes: one or two sentences the freelancer can send to the client."""


def _words(text: str) -> set:
    return {re.sub(r"(ing|es|s)$", "", w) for w in re.findall(r"[a-z0-9]+", text.lower()) if w not in _STOP}


class ScopeGuardAgent(BaseAgent):
    """Tracks approved scope and estimates the impact of changes."""

    def track_approved_scope(self, project_id: int, scope_items: List[str]) -> Dict[str, Any]:
        """Return the baseline that changes are compared with."""
        return {
            "project_id": project_id, "baseline_count": len(scope_items),
            "items": scope_items, "status": "completed",
        }

    def detect_scope_changes(self, payload: ScopeGuardInput) -> ScopeGuardOutput:
        """Decide whether a change deviates from the approved scope."""
        out = ScopeGuardOutput(project_id=payload.project_id)
        change, items = payload.proposed_change_description.strip(), payload.approved_scope_items
        if not change:
            out.impact_notes = "No change was described."
            return out
        if not items:
            out.is_out_of_scope = True
            out.impact_notes = "No scope has been approved yet, so everything counts as new."
        verdict = self.ask_gemini(_TASK, {"approved_scope": items, "change": change}, _Verdict)
        if verdict is not None:
            # The AI may only call something covered when it names a real scope item.
            match = next((i for i in items if i.lower() == verdict.matched_scope_item.strip().lower()), None)
            out.matched_scope_item = match
            out.is_out_of_scope = verdict.is_out_of_scope or match is None
            hours = min(2000.0, max(0.0, verdict.extra_hours)) if out.is_out_of_scope else 0.0
            if out.is_out_of_scope and not hours:
                hours = self._keyword_hours(change)
            out.impact_notes = verdict.notes.strip() or out.impact_notes
        else:
            wanted = _words(change)
            score, match = max(
                ((len(wanted & _words(i)) / len(wanted) if wanted else 0.0, i) for i in items),
                default=(0.0, None),
            )
            covered = score >= 0.6
            out.is_out_of_scope, out.matched_scope_item = not covered, match if covered else None
            hours = 0.0 if covered else self._keyword_hours(change)
            if items:
                out.impact_notes = (
                    f'Looks covered by "{match}". Please confirm.' if covered
                    else "No approved scope item covers this. Agree cost and time in writing before starting."
                )
        out.source = self.source
        impact = self.calculate_impact(change, hours=hours, hourly_rate=payload.hourly_rate)
        out.impact_hours = impact["impact_hours"]
        out.impact_cost = impact["impact_cost"]
        out.impact_timeline_days = impact["impact_timeline_days"]
        return out

    @staticmethod
    def _keyword_hours(text: str) -> float:
        found = [h for pattern, h in _KEYWORDS if re.search(pattern, text, re.I)]
        return float(sum(found) or 12)

    def calculate_impact(
        self, change_description: str, baseline_hours: float = 0.0,
        hours: Optional[float] = None, hourly_rate: Optional[float] = None,
    ) -> Dict[str, Any]:
        """Turn hours into cost and working days."""
        settings = get_settings()
        hours = self._keyword_hours(change_description) if hours is None else hours
        return {
            "impact_hours": hours,
            "impact_cost": round(hours * (hourly_rate or settings.DEFAULT_HOURLY_RATE), 2),
            "impact_timeline_days": math.ceil(hours / (settings.WEEKLY_HOURS / 5)),
            "impact_percent": round(100 * hours / baseline_hours, 1) if baseline_hours else None,
            "status": "completed",
        }

    def process_scope_approval(self, change_id: int, decision: str) -> Dict[str, Any]:
        """Describe what a decision means for the baseline."""
        return {
            "change_id": change_id, "decision": decision,
            "extends_baseline": decision == "approved", "status": "completed",
        }
