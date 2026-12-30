"""Planner Agent: turns an approved brief into a phased development plan.

Hours and weeks come from the same effort table as RealityCheck. Gemini may only sort the approved
requirements into phases and word the tasks; code checks that nothing was dropped or invented.
"""

from dataclasses import dataclass, field
import math
import re
from typing import Any, Dict, List, Literal

from pydantic import BaseModel

from agents.base import BaseAgent, clip
from agents.reality_check import EFFORT_HOURS, RealityCheckAgent

DESIGN, CORE, EXTRAS, LAUNCH = "design", "core", "extras", "launch"
_TITLES = {
    DESIGN: ("Design and setup", "The client has seen the main screens and agreed to them."),
    CORE: ("Main features", "The main journey works from start to finish on a test site."),
    EXTRAS: ("Payments, messages and connections", "Each connection works with test accounts, including failures."),
    LAUNCH: ("Testing and launch", "The client has tested the product and approved the launch."),
}
_EXTRAS = {
    "payment_required", "refunds", "messages", "whatsapp", "sms", "integration", "maps_or_analytics",
}
_LAUNCH = {"migration", "sensitive_data", "high_traffic", "critical_uptime", "audit_trail"}
# Used for any requirement the AI did not place. The label before ":" says what a requirement is about.
_KEYWORDS = [
    (EXTRAS, r"pay|payments?|refunds?|purchased|upi|cards?|messages?|whatsapp|sms|integrations?|"
             r"existing systems?|data exchanged|source of truth|maps|connected service"),
    (DESIGN, r"homepage|launch sections|brand|visual style|main devices|languages?|accessibility"),
    (LAUNCH, r"volume|growth|retention|under-18|sensitive|peak|downtime|data loss|recovery time|"
             r"supported browsers|audit|incident|personal data"),
]
DESIGN_SHARE = 0.3  # part of the base effort that goes into design and setup


@dataclass
class PlannerInput:
    """Approved scope and facts. No database objects."""

    project_id: int
    requirements: List[str] = field(default_factory=list)
    facts: Dict[str, Any] = field(default_factory=dict)
    feature_count: int = 0
    weekly_hours: float = 30.0


@dataclass
class PlannerOutput:
    phases: List[Dict[str, Any]] = field(default_factory=list)
    total_hours: float = 0.0
    total_weeks: int = 0
    source: str = "rules"


class _Assignment(BaseModel):
    number: int
    phase: Literal["design", "core", "extras", "launch"]
    task: str


class _Plan(BaseModel):
    assignments: List[_Assignment]


_TASK = """Plan the work for the approved requirements below. Return each requirement number exactly once.
- phase: "design" for layout, branding and setup; "core" for the main features; "extras" for payments,
  messages and connections to other services; "launch" for content, testing, data moves and go-live.
- task: one short sentence saying what the developer builds for this requirement.
Do not add requirements, hours, prices or dates."""


def _phase_for(requirement: str) -> str:
    label = requirement.split(":", 1)[0].lower()
    return next((phase for phase, words in _KEYWORDS if re.search(rf"\b(?:{words})\b", label)), CORE)


class PlannerAgent(BaseAgent):
    """Builds the freelancer's plan for an approved brief."""

    def build_plan(self, payload: PlannerInput) -> PlannerOutput:
        """Split the estimated effort into phases and place every approved requirement."""
        work = self._work(payload)
        placed = self._place(payload.requirements)
        out = PlannerOutput(source=self.source)
        done = 0.0
        for key, (title, done_when) in _TITLES.items():
            items = work[key]
            if not items and not placed[key]:
                continue
            hours = round(sum(i["hours"] for i in items), 1)
            start = math.floor(done / payload.weekly_hours) + 1
            done += hours
            out.phases.append({
                "key": key, "title": title, "hours": hours, "start_week": start,
                "end_week": max(start, math.ceil(round(done, 1) / payload.weekly_hours)),
                "work": items, "tasks": placed[key], "done_when": done_when,
            })
        out.total_hours = round(done, 1)
        out.total_weeks = max(1, math.ceil(out.total_hours / payload.weekly_hours))
        return out

    @staticmethod
    def _work(payload: PlannerInput) -> Dict[str, List[Dict[str, Any]]]:
        _, breakdown = RealityCheckAgent._hours(payload.facts, payload.feature_count)
        phase_of = {
            name: EXTRAS if key in _EXTRAS else LAUNCH if key in _LAUNCH else CORE
            for key, (name, _) in EFFORT_HOURS.items()
        }
        work: Dict[str, List[Dict[str, Any]]] = {key: [] for key in _TITLES}
        for index, row in enumerate(breakdown):
            if index == 0:  # base effort: split between design and the main build
                design = round(row["hours"] * DESIGN_SHARE, 1)
                work[DESIGN].append({"item": "Design, structure and project setup", "hours": design})
                work[CORE].append({"item": "Main pages and screens", "hours": round(row["hours"] - design, 1)})
            elif index == len(breakdown) - 1:
                work[LAUNCH].append(row)
            else:
                work[phase_of.get(row["item"], CORE)].append(row)
        return work

    def _place(self, requirements: List[str]) -> Dict[str, List[Dict[str, str]]]:
        placed: Dict[str, List[Dict[str, str]]] = {key: [] for key in _TITLES}
        if not requirements:
            return placed
        result = self.ask_gemini(
            _TASK, {"requirements": [{"number": n, "text": r} for n, r in enumerate(requirements, 1)]}, _Plan
        )
        chosen: Dict[int, _Assignment] = {}
        for item in result.assignments if result else []:
            if 1 <= item.number <= len(requirements):
                chosen.setdefault(item.number, item)
        if not chosen:
            self.source = "rules"
        for number, requirement in enumerate(requirements, 1):
            item = chosen.get(number)
            placed[item.phase if item else _phase_for(requirement)].append({
                "requirement": requirement,
                "task": clip(item.task, 300) if item and item.task.strip() else "",
            })
        return placed
