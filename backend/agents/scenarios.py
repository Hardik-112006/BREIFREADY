"""ScenarioStress Agent: edge cases as client-friendly multiple-choice questions."""

from dataclasses import dataclass, field
from typing import Any, Dict, List, Literal

from pydantic import BaseModel

from agents.base import BaseAgent, clip, dedupe

MAX_SCENARIOS = 3
_RISK = {"critical": 0, "high": 1, "medium": 2, "low": 3}


@dataclass
class ScenariosInput:
    """Input payload for generating edge-case scenarios."""

    project_id: int
    project_summary: str
    confirmed_requirements: List[str] = field(default_factory=list)
    facts: Dict[str, Any] = field(default_factory=dict)


@dataclass
class ScenarioItem:
    """An edge case with multiple-choice options."""

    title: str
    scenario_prompt: str
    edge_case_category: str = "general"
    available_options: List[str] = field(default_factory=list)
    risk_level: str = "medium"


@dataclass
class ScenariosOutput:
    """Edge-case scenarios."""

    project_id: int
    scenarios: List[ScenarioItem] = field(default_factory=list)
    status: str = "completed"
    source: str = "rules"


class _Scenario(BaseModel):
    title: str
    scenario_prompt: str
    edge_case_category: str
    options: List[str]
    risk_level: Literal["low", "medium", "high", "critical"]


class _Scenarios(BaseModel):
    scenarios: List[_Scenario]


# fact -> (title, prompt, category, risk, options)
_RULES = {
    "payment_required": (
        "Payment taken, confirmation late",
        "A customer's money is taken, but the confirmation reaches us 10 minutes later. What should they see meanwhile?",
        "payments", "high",
        ["Show the order as 'payment being verified'", "Hold the order until staff check it", "Ask the customer to contact us"],
    ),
    "refunds": (
        "Refund after work has started",
        "A customer asks for a refund when the order is already half finished. What should happen?",
        "payments", "medium",
        ["Refund in full", "Refund only the unfinished part", "Staff decide each case", "No refund at that point"],
    ),
    "stock_tracking": (
        "Last item sold twice",
        "Two customers pay for the last item at the same moment. What should happen to the second order?",
        "stock", "high",
        ["Refund automatically and apologise", "Offer a similar item", "Accept it as a back-order", "Staff contact the customer"],
    ),
    "booking_required": (
        "Staff member suddenly unavailable",
        "A booking is confirmed, but the person or room becomes unavailable that day. What should happen?",
        "bookings", "high",
        ["Move the booking to another person or room", "Ask the customer to pick a new time", "Cancel and refund", "Staff call the customer"],
    ),
    "accounts_required": (
        "Customer loses access to their email or phone",
        "A user can no longer open the email or phone used to sign in. How do they get back in?",
        "access", "medium",
        ["Staff verify them and update the details", "They create a new account", "They prove identity with a document"],
    ),
    "multiple_roles": (
        "Staff member leaves",
        "A staff member leaves while requests are still assigned to them. What should happen to those requests?",
        "access", "medium",
        ["Move them to a named person", "Return them to a shared list", "The owner reassigns each one"],
    ),
    "file_uploads": (
        "Wrong or oversized file",
        "Someone uploads a very large file or the wrong type. What should happen?",
        "files", "medium",
        ["Refuse it and explain the limit", "Accept it and let staff check", "Let them submit now and send the file later"],
    ),
    "messages": (
        "Message is not delivered",
        "An important message to a customer fails, for example because of a wrong number. What should happen?",
        "messaging", "medium",
        ["Try again, then alert staff", "Show the update in the product only", "Try another channel", "Nothing further"],
    ),
    "integration": (
        "Connected service is down",
        "The other system we connect to is unavailable for an hour. What should users be able to do?",
        "integrations", "high",
        ["Continue, and sync later", "Continue with a warning", "Wait until it is back"],
    ),
    "sensitive_data": (
        "Request to delete personal data",
        "A person asks you to delete everything you hold about them. What should happen?",
        "privacy", "high",
        ["Delete it after checking identity", "Remove their name but keep the record", "The owner reviews each request"],
    ),
    "high_traffic": (
        "Sudden rush of visitors",
        "Far more people arrive than expected. What matters most?",
        "performance", "high",
        ["The main task keeps working, extras may switch off", "Show a short waiting page", "Everything keeps working, even at higher cost"],
    ),
}
_DEFAULT = (
    "Same request sent twice",
    "Someone presses the submit button twice and two identical requests arrive. What should happen?",
    "duplicates", "low",
    ["Keep only the first one", "Keep both and mark the second as a possible duplicate", "Staff decide"],
)

_TASK = f"""Find edge cases this client has probably not thought about, based on the project below.
Return only the {MAX_SCENARIOS} that would do the most harm if nobody decides. Do not repeat something the requirements already settle.
- scenario_prompt: a concrete "what should happen if" situation in everyday words.
- options: 2 to 4 realistic business choices, with no technical terms.
- edge_case_category: one lower-case word. risk_level: the harm if nobody decides."""


class ScenariosAgent(BaseAgent):
    """Finds edge cases and turns them into multiple-choice questions."""

    def identify_edge_cases(self, project_summary: str, requirements: List[str], facts: Dict[str, Any] | None = None) -> List[str]:
        """Titles of rule-based edge cases that apply to this project."""
        _ = (project_summary, requirements)
        return [s.title for s in self._from_rules(facts or {})]

    def generate_scenarios(self, payload: ScenariosInput) -> ScenariosOutput:
        """Generate multiple-choice scenarios."""
        result = self.ask_gemini(
            _TASK,
            {
                "summary": payload.project_summary,
                "requirements": payload.confirmed_requirements,
                "facts": {k: v for k, v in payload.facts.items() if v},
            },
            _Scenarios,
        )
        items: List[ScenarioItem] = []
        for s in result.scenarios if result else []:
            options = dedupe([clip(o, 200) for o in s.options if o.strip()], str.lower)[:5]
            if len(options) >= 2 and len(s.scenario_prompt.strip()) >= 5 and len(s.title.strip()) >= 2:
                items.append(
                    ScenarioItem(
                        clip(s.title, 200), s.scenario_prompt.strip(),
                        clip(s.edge_case_category.lower() or "general", 100), options, s.risk_level,
                    )
                )
        if not items:
            self.source = "rules"
            items = self._from_rules(payload.facts)
        return ScenariosOutput(
            project_id=payload.project_id,
            scenarios=sorted(
                dedupe(items, lambda i: i.title.lower()), key=lambda i: _RISK.get(i.risk_level, 2)
            )[:MAX_SCENARIOS],
            source=self.source,
        )

    @staticmethod
    def _from_rules(facts: Dict[str, Any]) -> List[ScenarioItem]:
        picked = [rule for fact, rule in _RULES.items() if facts.get(fact)]
        if not facts.get("info_only"):
            picked.append(_DEFAULT)
        return [ScenarioItem(t, p, c, list(o), r) for t, p, c, r, o in picked]

    def process_scenario_answers(
        self, project_id: int, selected_answers: Dict[int, str]
    ) -> Dict[str, Any]:
        """Return decisions that can become requirements in the next analysis."""
        decided = {k: v for k, v in selected_answers.items() if v and v.strip()}
        return {
            "project_id": project_id,
            "converted_count": len(decided),
            "decisions": decided,
            "status": "completed",
        }
