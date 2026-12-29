"""Orchestrator Agent: runs the other agents in order and assembles the brief."""

from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

from agents.base import BaseAgent, Source
from agents.questions import QuestionsAgent, QuestionsInput, QuestionsOutput
from agents.reality_check import RealityCheckAgent, RealityCheckInput, RealityCheckOutput
from agents.requirement import REQUIREMENT_SETS, RequirementAgent, RequirementInput, is_declined
from agents.scenarios import ScenariosAgent, ScenariosInput, ScenariosOutput
from agents.scope_guard import ScopeGuardAgent
from agents.validation import ValidationAgent, ValidationInput, ValidationOutput


@dataclass
class OrchestratorInput:
    """Everything the agents need. Holds no database objects, so stages can run in parallel."""

    project_id: int
    raw_request: str = ""
    metadata: Dict[str, Any] = field(default_factory=dict)
    sources: List[Source] = field(default_factory=list)
    facts: Dict[str, Any] = field(default_factory=dict)
    conflicts: List[str] = field(default_factory=list)
    already_asked: List[str] = field(default_factory=list)
    client_timeline_weeks: Optional[int] = None
    approved_scope: List[str] = field(default_factory=list)


@dataclass
class OrchestratorOutput:
    """Results of a full run."""

    project_id: int
    workflow_stage: str = "analysis_completed"
    executed_agents: List[str] = field(default_factory=list)
    summary: Dict[str, Any] = field(default_factory=dict)
    status: str = "completed"
    validation: Optional[ValidationOutput] = None
    questions: Optional[QuestionsOutput] = None
    scenarios: Optional[ScenariosOutput] = None
    reality: Optional[RealityCheckOutput] = None


class OrchestratorAgent(BaseAgent):
    """Coordinates the BriefReady agents."""

    def process_request(self, payload: OrchestratorInput) -> OrchestratorOutput:
        """Extract, validate, then create questions, scenarios and estimates side by side."""
        sources = payload.sources or (
            [Source(ref="Request", text=payload.raw_request)] if payload.raw_request.strip() else []
        )
        requirement = RequirementAgent(self.config)
        extracted = requirement.extract_requirements(
            RequirementInput(payload.project_id, payload.raw_request, sources=sources)
        )
        validation = ValidationAgent(self.config)
        checked = validation.validate_evidence(
            ValidationInput(payload.project_id, items=extracted.items, sources=sources)
        )
        titles = {
            c: [i.title for i in checked.items if i.category == c]
            for c in ("confirmed", "unclear", "missing")
        }

        questions, scenarios, reality = (
            QuestionsAgent(self.config), ScenariosAgent(self.config), RealityCheckAgent(self.config)
        )
        with ThreadPoolExecutor(max_workers=3) as pool:
            q_job = pool.submit(
                questions.generate_questions,
                QuestionsInput(
                    project_id=payload.project_id,
                    unclear_requirements=titles["unclear"],
                    missing_requirements=titles["missing"],
                    open_items=[
                        {"topic": s.topic, "question": s.question, "answer": s.text, "open_reason": s.open_reason}
                        for s in sources if s.open_reason
                    ],
                    conflicts=[*payload.conflicts, *(c["message"] for c in checked.contradictions)],
                    already_asked=payload.already_asked,
                ),
            )
            s_job = pool.submit(
                scenarios.generate_scenarios,
                ScenariosInput(
                    payload.project_id, str(payload.metadata.get("summary") or payload.raw_request[:2000]),
                    titles["confirmed"], payload.facts,
                ),
            )
            r_job = pool.submit(
                reality.suggest_tradeoffs,
                RealityCheckInput(
                    payload.project_id, payload.facts.get("client_budget"), payload.client_timeline_weeks,
                    len(checked.items), payload.facts,
                ),
            )
            q_out, s_out, r_out = q_job.result(), s_job.result(), r_job.result()

        scope = ScopeGuardAgent(self.config).track_approved_scope(payload.project_id, payload.approved_scope)
        workers = [requirement, questions, scenarios, reality]
        used_ai = [a.agent_name for a in workers if a.source == "gemini"]
        errors = {a.agent_name: a.error for a in workers if a.error}
        return OrchestratorOutput(
            project_id=payload.project_id,
            executed_agents=[
                "RequirementAgent", "ValidationAgent", "QuestionsAgent", "ScenariosAgent",
                "RealityCheckAgent", "ScopeGuardAgent",
            ],
            summary={
                "source": "gemini" if len(used_ai) == len(workers) else "mixed" if used_ai else "rules",
                "ai_agents": used_ai,
                "ai_errors": errors,
                "counts": {
                    **{k: len(v) for k, v in titles.items()},
                    "questions": len(q_out.questions), "scenarios": len(s_out.scenarios),
                    "approved_scope": scope["baseline_count"],
                },
                "downgraded_without_evidence": checked.downgraded,
                "contradictions": [*payload.conflicts, *(c["message"] for c in checked.contradictions)],
                "completeness_score": checked.completeness_score,
            },
            validation=checked, questions=q_out, scenarios=s_out, reality=r_out,
        )

    def run_workflow(self, payload: OrchestratorInput) -> OrchestratorOutput:
        """Alias for process_request()."""
        return self.process_request(payload)

    def assemble_brief(self, project_id: int, artifacts: Dict[str, Any]) -> Dict[str, Any]:
        """Write the brief from checked data only. No AI text is generated here."""
        answers: Dict[str, Dict[str, Any]] = {i["question_id"]: i for i in artifacts.get("answers", [])}
        lines: List[str] = [f"# {artifacts['title']}", "", f"**Client:** {artifacts['client_name']}  "]
        lines += [f"**Prepared:** {artifacts['date']}", ""]

        def flat(text: Any) -> str:
            return " ".join(str(text).split())

        def from_answers(heading: str, ids: List[str]) -> None:
            rows = [f"- **{answers[i]['topic']}:** {flat(answers[i]['answer'])}" for i in ids if i in answers]
            if rows:
                lines.extend([f"## {heading}", *rows, ""])

        def bullets(heading: str, rows: List[str], empty: str = "") -> None:
            if rows or empty:
                lines.extend([f"## {heading}", *([f"- {r}" for r in rows] or [empty]), ""])

        if artifacts.get("summary"):
            lines += ["## Summary", flat(artifacts["summary"]), ""]
        from_answers("Goal and success", ["S01Q01", "S01Q02", "S01Q05", "S01Q06", "S01Q07", "S01Q09", "S01Q10"])
        from_answers("Users and access", ["S02Q01", "S02Q02", "S02Q03", "S02Q07", "S02Q08"])
        from_answers("Main journeys", ["S03Q01", "S03Q04", "S03Q10"])
        from_answers("Launch scope: must have", ["S04Q01", "S04Q02", "S04Q05", "S04Q10"])
        from_answers("Later phases (not in this scope)", ["S04Q06", "S12Q10"])

        reqs = artifacts.get("requirements", [])
        def confirmed_line(req: Dict[str, Any]) -> str:
            title, quote = flat(req["title"]), flat(req.get("quote") or "")
            if not quote:
                return f"**{title}**"
            if quote.lower() in title.lower():
                return f"**{title}** ({req['source']})"
            return f"**{title}**\n  > \"{quote}\" ({req['source']})"

        bullets(
            "Confirmed requirements",
            [confirmed_line(r) for r in reqs if r["category"] == "confirmed"],
            "No requirement is confirmed yet.",
        )
        bullets("Edge-case decisions", [f"**{flat(s['title'])}:** {flat(s['decision'])}" for s in artifacts.get("scenarios", [])])
        bullets(
            "Open items to settle before sign-off",
            [f"{flat(r['title'])} ({r['category']})" for r in reqs if r["category"] != "confirmed"]
            + [f"Unanswered: {flat(q)}" for q in artifacts.get("open_questions", [])],
            "None.",
        )
        from_answers("Out of scope", ["S11Q07"])
        bullets(
            "Not needed, as confirmed by the client",
            [
                f"**{a['topic']}:** {flat(a['answer'])}" for a in answers.values()
                if a["set_id"] in REQUIREMENT_SETS and not a["gate"] and is_declined(a["answer"], a["open_reason"])
            ],
        )
        from_answers("Budget and timeline", ["S11Q01", "S11Q02", "S11Q03", "S11Q04", "S11Q08"])
        reality = artifacts.get("reality")
        if reality:
            lines += ["## Feasibility (advisory, not a quote)", flat(reality["risk_summary"] or ""), ""]
            if reality.get("recommendations"):
                lines += [*[f"- {flat(r)}" for r in reality["recommendations"].splitlines() if r.strip()], ""]
        from_answers("Approval and changes", ["S11Q05", "S11Q06", "S11Q09", "S11Q10"])
        from_answers("Content, ownership and maintenance", [f"S12Q{n:02d}" for n in range(1, 10)])
        lines += ["## Sign-off", "Work starts only after this brief is approved. Later changes need a written estimate and approval."]
        return {
            "project_id": project_id,
            "title": artifacts["title"],
            "content_markdown": "\n".join(lines).strip() + "\n",
            "status": "completed",
        }
