"""RealityCheck Agent: advisory budget, timeline and feature feasibility.

The numbers come from a fixed effort table, not from the AI, so the same answers always give the same
estimate. Gemini may only add suggestions in words.
"""

from dataclasses import dataclass, field
from datetime import date
import math
from typing import Any, Dict, List, Optional

from pydantic import BaseModel

from agents.base import BaseAgent
from app.core.config import get_settings

# Starting points in hours. Adjust them to your own past projects.
EFFORT_HOURS = {
    "accounts_required": ("Accounts and sign-in", 24),
    "multiple_roles": ("Several roles and permissions", 16),
    "payment_required": ("Online payment", 32),
    "refunds": ("Cancellations and refunds", 8),
    "stock_tracking": ("Stock tracking", 12),
    "booking_required": ("Booking and availability", 36),
    "stores_records": ("Records and admin screens", 16),
    "file_uploads": ("File uploads", 12),
    "large_media": ("Video and mixed media", 12),
    "messages": ("Automated messages", 12),
    "whatsapp": ("WhatsApp setup", 10),
    "sms": ("SMS setup", 10),
    "integration": ("Connection to an existing system", 30),
    "maps_or_analytics": ("Maps, analytics or verification", 8),
    "multi_language": ("Several languages", 14),
    "several_workflows": ("Several workflows", 16),
    "configurable_workflows": ("Configurable workflows", 40),
    "drafts": ("Save and resume", 8),
    "audit_trail": ("Audit trail", 8),
    "migration": ("Moving existing content or data", 20),
    "sensitive_data": ("Extra privacy and access controls", 12),
    "high_traffic": ("Preparing for heavy traffic", 20),
    "critical_uptime": ("Monitoring and recovery", 12),
}
OVERHEAD = 0.2  # testing, reviews and project management


@dataclass
class RealityCheckInput:
    """Input payload for an advisory feasibility evaluation."""

    project_id: int
    client_budget: Optional[float] = None
    client_timeline_weeks: Optional[int] = None
    feature_count: int = 0
    facts: Dict[str, Any] = field(default_factory=dict)
    hourly_rate: Optional[float] = None


@dataclass
class RealityCheckOutput:
    """Advisory estimate and trade-offs."""

    project_id: int
    estimated_hours: float = 0.0
    estimated_budget: Optional[float] = None
    estimated_weeks: Optional[int] = None
    client_budget: Optional[float] = None
    client_timeline_weeks: Optional[int] = None
    hourly_rate: float = 0.0
    breakdown: List[Dict[str, Any]] = field(default_factory=list)
    feasibility_score: float = 0.0
    budget_assessment: str = "unknown"
    timeline_assessment: str = "unknown"
    feature_assessment: str = "feasible"
    risk_summary: str = ""
    recommendations: List[str] = field(default_factory=list)
    status: str = "completed"
    source: str = "rules"


class _Tradeoffs(BaseModel):
    recommendations: List[str]


_TASK = """Suggest up to 5 trade-offs that would make this project fit its budget and timeline better.
Each one is a single sentence that names what to change and what the client gives up.
Never suggest removing security, privacy or payment accuracy. Do not state new prices or durations."""


def _assess(available: Optional[float], needed: float) -> str:
    if available is None:
        return "unknown"
    ratio = available / needed if needed else 1.0
    return "feasible" if ratio >= 1 else "tight" if ratio >= 0.75 else "at_risk"


def weeks_until(deadline: Optional[str], today: Optional[date] = None) -> Optional[int]:
    """Whole weeks between today and an ISO date (0 when it has passed)."""
    if not deadline:
        return None
    return max(0, (date.fromisoformat(deadline) - (today or date.today())).days // 7)


class RealityCheckAgent(BaseAgent):
    """Evaluates budget, timeline and features. Advisory only, not a quote."""

    def evaluate_budget(self, client_budget: Optional[float], feature_count: int, estimate: Optional[float] = None) -> Dict[str, Any]:
        """Compare the client's budget with the estimate."""
        needed = estimate or self._hours({}, feature_count)[0] * get_settings().DEFAULT_HOURLY_RATE
        return {
            "client_budget": client_budget,
            "feature_count": feature_count,
            "assessment": _assess(client_budget, needed),
            "advisory_only": True,
        }

    def evaluate_timeline(self, client_timeline_weeks: Optional[int], feature_count: int, estimate: Optional[int] = None) -> Dict[str, Any]:
        """Compare the client's timeline with the estimate."""
        needed = estimate or math.ceil(self._hours({}, feature_count)[0] / get_settings().WEEKLY_HOURS)
        return {
            "client_timeline_weeks": client_timeline_weeks,
            "feature_count": feature_count,
            "assessment": _assess(client_timeline_weeks, needed),
            "advisory_only": True,
        }

    def evaluate_features(self, features: List[str]) -> Dict[str, Any]:
        """Rate overall complexity by the number of larger features."""
        count = len(features)
        return {
            "feature_count": count,
            "assessment": "feasible" if count <= 5 else "tight" if count <= 10 else "at_risk",
            "advisory_only": True,
        }

    @staticmethod
    def _hours(facts: Dict[str, Any], feature_count: int):
        if facts:
            base = ("Pages, design and launch", 30) if facts.get("info_only") else ("Main journey, design and launch", 60)
            parts = [base] + [EFFORT_HOURS[k] for k in EFFORT_HOURS if facts.get(k)]
        else:
            parts = [("Design and launch", 40), ("Listed requirements", feature_count * 12)]
        subtotal = sum(h for _, h in parts)
        parts.append(("Testing and project management", round(subtotal * OVERHEAD, 1)))
        breakdown = [{"item": name, "hours": hours} for name, hours in parts if hours]
        return round(subtotal * (1 + OVERHEAD), 1), breakdown

    def suggest_tradeoffs(self, payload: RealityCheckInput) -> RealityCheckOutput:
        """Estimate effort and suggest scope, timeline or budget trade-offs."""
        settings = get_settings()
        facts = payload.facts
        rate = payload.hourly_rate or settings.DEFAULT_HOURLY_RATE
        hours, breakdown = self._hours(facts, payload.feature_count)
        budget, weeks = round(hours * rate, 2), max(1, math.ceil(hours / settings.WEEKLY_HOURS))
        out = RealityCheckOutput(
            project_id=payload.project_id, estimated_hours=hours, estimated_budget=budget,
            estimated_weeks=weeks, client_budget=payload.client_budget,
            client_timeline_weeks=payload.client_timeline_weeks, hourly_rate=rate, breakdown=breakdown,
            budget_assessment=_assess(payload.client_budget, budget),
            timeline_assessment=_assess(payload.client_timeline_weeks, weeks),
            feature_assessment=self.evaluate_features([k for k in EFFORT_HOURS if facts.get(k)])["assessment"],
        )
        ratios = [
            min(1.0, value / needed)
            for value, needed in ((payload.client_budget, budget), (payload.client_timeline_weeks, weeks))
            if value is not None
        ]
        out.feasibility_score = round(100 * sum(ratios) / len(ratios), 1) if ratios else 50.0

        risks = [f"Advisory estimate: about {hours:g} hours over {weeks} weeks, give or take 25%."]
        if payload.client_budget is None:
            risks.append("No budget amount is known, so cost fit cannot be judged.")
        elif out.budget_assessment != "feasible":
            risks.append("The budget is below the estimate.")
        if payload.client_timeline_weeks is None:
            risks.append("No target date is known, so timing cannot be judged.")
        elif out.timeline_assessment != "feasible":
            risks.append("The target date is earlier than the estimate allows.")
        for fact, text in (
            ("content_not_ready", "Launch content has no firm date."),
            ("minors", "People under 18 may share personal data, so consent needs review."),
            ("sensitive_data", "Sensitive data is handled, so access and retention need review."),
            ("integration", "The project depends on access to another system."),
        ):
            if facts.get(fact):
                risks.append(text)
        out.risk_summary = " ".join(risks)

        result = self.ask_gemini(
            _TASK,
            {
                "budget": out.budget_assessment, "timeline": out.timeline_assessment,
                "effort_breakdown": breakdown, "risks": risks,
            },
            _Tradeoffs,
        )
        advice = [r.strip() for r in result.recommendations if r.strip()][:5] if result else []
        if not advice:
            self.source = "rules"
            advice = self._rule_tradeoffs(out, facts)
        out.recommendations, out.source = advice, self.source
        return out

    @staticmethod
    def _rule_tradeoffs(out: RealityCheckOutput, facts: Dict[str, Any]) -> List[str]:
        advice = []
        if {"tight", "at_risk"} & {out.budget_assessment, out.timeline_assessment}:
            advice.append("Launch the main journey first and move the rest into a second, separately priced phase.")
            deferrable = ("configurable_workflows", "integration", "multi_language", "maps_or_analytics", "drafts", "whatsapp")
            names = [EFFORT_HOURS[k][0].lower() for k in deferrable if facts.get(k)]
            if names:
                advice.append(f"Good candidates for the second phase: {', '.join(names)}.")
        if out.budget_assessment == "unknown":
            advice.append("Agree a budget range before committing to scope.")
        if out.timeline_assessment == "at_risk":
            advice.append("Ask what happens if the date is missed, and agree which features the date depends on.")
        if facts.get("content_not_ready"):
            advice.append("Set an owner and a due date for the content before fixing the launch date.")
        return advice or ["Budget and timeline look workable. Confirm the Must and Later list before quoting."]
