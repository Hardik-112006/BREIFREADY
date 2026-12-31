"""Connects the agents to the database: analysis, brief, understanding score and approval."""

from dataclasses import asdict
from datetime import date
from difflib import SequenceMatcher
import json
import re
from typing import Any, Dict, List, Optional

from sqlalchemy import func
from sqlalchemy.orm import Session

from agents.base import Source
from agents.orchestrator import OrchestratorAgent, OrchestratorInput, OrchestratorOutput
from agents.questions import QuestionsAgent, QuestionsInput
from agents.reality_check import RealityCheckAgent, RealityCheckInput, weeks_until
from agents.scenarios import ScenariosAgent, ScenariosInput
from agents.scope_guard import ScopeGuardAgent, ScopeGuardInput
from agents.validation import find_quote
from validators.request_validators import detect_vague_terms
from app.core.exceptions import BriefReadyException, ResourceNotFoundError
from app.models.brief import ApprovalRecord, BriefVersion, ClientResponse
from app.models.feasibility import ApprovedScope, FeasibilityAssessment, ScopeChange
from app.models.project import Project, ProjectRequest
from app.models.requirement import Evidence, Question, Requirement, Scenario
from app.services.discovery import engine
from app.services.discovery.facts import derive_facts, find_conflicts
from app.services.discovery.service import COMPLETED, answers_of
from app.services.gemini_service import GeminiService

ANALYSIS, MANUAL = "analysis", "manual"
FIRST_ROUND_LIMIT = 10  # main questions, only when the client did not fill in the questionnaire
FOLLOWUP_LIMIT = 3  # follow-up questions and edge cases together, for the whole project


def _rows(db: Session, model, project: Project) -> List[Any]:
    return db.query(model).filter(model.project_id == project.id).order_by(model.id).all()


def collect_sources(db: Session, project: Project) -> List[Source]:
    """Everything the client has said, as quotable sources."""
    index = engine.question_index()
    sources = [
        Source(
            ref=i["question_id"], text=i["answer"], kind="answer", question=i["question"],
            topic=i["topic"], set_id=index[i["question_id"]]["set_id"], open_reason=i["open_reason"],
        )
        for i in engine.final_set(answers_of(project.discovery_session)) if not i["gate"]
    ]
    requests = _rows(db, ProjectRequest, project)
    sources += [
        Source(ref=f"Request #{r.id}", text=r.raw_content) for r in requests
    ]
    if not requests and (project.summary or "").strip():
        sources.append(Source(ref=f"Project Brief #{project.id}", text=project.summary.strip()))
    sources += [
        Source(ref=f"Follow-up #{q.id}", text=q.answer_text, kind="followup", question=q.question_text)
        for q in _rows(db, Question, project) if (q.answer_text or "").strip()
    ]
    sources += [
        Source(ref=f"Scenario #{s.id}", text=s.client_decision, kind="scenario",
               question=s.scenario_prompt, topic=s.title)
        for s in _rows(db, Scenario, project) if (s.client_decision or "").strip()
    ]
    return sources


def _ready_sources(db: Session, project: Project) -> List[Source]:
    """Sources for analysis. The narrowed question set must be final first."""
    session = project.discovery_session
    if session and session.answers and session.status != COMPLETED:
        raise BriefReadyException("Finish the discovery questionnaire before running the analysis.", 409)
    sources = collect_sources(db, project)
    if not sources:
        raise BriefReadyException("Answer the discovery questionnaire or add a client message first.", 409)
    return sources


def project_facts(project: Project) -> Dict[str, Any]:
    """Yes/no facts from the questionnaire."""
    answers = answers_of(project.discovery_session)
    return derive_facts(answers) if answers else {}


def run_analysis(db: Session, project: Project, gemini: GeminiService) -> OrchestratorOutput:
    """Run all agents on the final question set and store the results."""
    sources = _ready_sources(db, project)
    facts = project_facts(project)
    kept_questions = [
        q for q in _rows(db, Question, project) if q.origin == MANUAL or (q.answer_text or "").strip()
    ]
    payload = OrchestratorInput(
        project_id=project.id,
        raw_request="\n\n".join(s.text for s in sources if s.kind == "request"),
        metadata={"summary": project.summary or project.title},
        sources=sources, facts=facts,
        conflicts=[c["message"] for c in find_conflicts(answers_of(project.discovery_session))],
        already_asked=[q.question_text for q in kept_questions],
        client_timeline_weeks=weeks_until(facts.get("deadline")),
        approved_scope=[s.scope_title for s in _rows(db, ApprovedScope, project)],
    )
    db.commit()  # do not hold a transaction open during the AI calls
    result = OrchestratorAgent({"gemini": gemini}).process_request(payload)

    _replace_requirements(db, project, result)
    questions, scenarios = _pick_followups(db, project, result.questions.questions, result.scenarios.scenarios)
    _replace_questions(db, project, questions)
    _replace_scenarios(db, project, scenarios)
    result.summary["counts"].update(questions=len(questions), scenarios=len(scenarios))
    _replace_feasibility(db, project, result.reality)
    for request in _rows(db, ProjectRequest, project):
        request.status = "analyzed"
    if project.status in ("draft", "in_review"):
        project.status = "in_review"
    project.workflow_status = "Under Analysis"
    db.commit()
    return result


def _replace_requirements(db: Session, project: Project, result: OrchestratorOutput) -> None:
    old_ids = [r.id for r in _rows(db, Requirement, project) if r.origin == ANALYSIS]
    if old_ids:
        db.query(Evidence).filter(Evidence.requirement_id.in_(old_ids), Evidence.origin == ANALYSIS).delete()
        # Keep anything a person linked to a generated requirement.
        for model in (Evidence, Question):
            db.query(model).filter(model.requirement_id.in_(old_ids)).update({"requirement_id": None})
        db.query(Requirement).filter(Requirement.id.in_(old_ids)).delete()
        db.expire_all()
    kept = {r.title.lower() for r in _rows(db, Requirement, project)}
    for item in result.validation.items:
        if item.title.lower() in kept:
            continue
        requirement = Requirement(
            project_id=project.id, title=item.title, description=item.description or None,
            category=item.category, priority=item.priority,
            confidence_score=item.confidence_score, origin=ANALYSIS,
        )
        db.add(requirement)
        db.flush()
        if item.quote:
            db.add(Evidence(
                project_id=project.id, requirement_id=requirement.id, quote_text=item.quote,
                source_reference=item.source_ref, vague_terms=", ".join(item.vague_terms) or None,
                validation_notes=item.notes, status="verified", origin=ANALYSIS,
            ))


def _kept(db: Session, model, project: Project) -> List[Any]:
    """Follow-ups that were answered or written by a person. A new analysis does not replace them."""
    return [row for row in _rows(db, model, project) if row.origin != ANALYSIS]


def _first_batch(project: Project) -> Optional[str]:
    """Batch of the main questions. A completed questionnaire takes its place."""
    batches = [q.batch_id for q in sorted(project.questions, key=lambda q: q.id) if q.batch_id]
    if not batches:
        return None
    session = project.discovery_session
    if session is not None and session.status == COMPLETED and batches.count(batches[0]) <= FOLLOWUP_LIMIT:
        return None
    return batches[0]


def followup_questions(project: Project) -> List[Question]:
    """Every question except the main ones."""
    first = _first_batch(project)
    return [q for q in project.questions if first is None or q.batch_id != first]


def first_round_done(project: Project) -> bool:
    """The client answered the main questions, in the questionnaire or in the first batch."""
    session, first = project.discovery_session, _first_batch(project)
    if session is not None and session.status == COMPLETED:
        return True
    return first is not None and (
        project.followups_submitted_at is not None
        or any(q.batch_id == first and (q.answer_text or "").strip() for q in project.questions)
    )


def _pick_followups(db: Session, project: Project, questions, scenarios) -> tuple:
    """Fill the places that are left: questions first, but keep one for an edge case."""
    asked = {q.question_text.lower() for q in _kept(db, Question, project)}
    decided = {s.title.lower() for s in _kept(db, Scenario, project)}
    questions = [q for q in questions if q.question_text.lower() not in asked]
    scenarios = [s for s in scenarios if s.title.lower() not in decided]
    kept = sum(q.origin != ANALYSIS for q in followup_questions(project))
    room = max(0, FOLLOWUP_LIMIT - kept - len(decided))
    questions = questions[:room - 1 if scenarios and room > 1 else room]
    return questions, scenarios[:room - len(questions)]


def _replace_questions(db: Session, project: Project, items) -> List[Question]:
    db.query(Question).filter(
        Question.project_id == project.id, Question.origin == ANALYSIS
    ).delete()
    kept = {q.question_text.lower() for q in _rows(db, Question, project)}
    rows = [
        Question(
            project_id=project.id, question_text=i.question_text, rationale=i.rationale,
            rank_order=i.rank_order, origin=ANALYSIS,
        )
        for i in items if i.question_text.lower() not in kept
    ]
    db.add_all(rows)
    project.followups_sent_at = None  # new questions are checked by a person before the client sees them
    db.flush()
    return rows


def _replace_scenarios(db: Session, project: Project, items) -> List[Scenario]:
    db.query(Scenario).filter(
        Scenario.project_id == project.id, Scenario.origin == ANALYSIS
    ).delete()
    kept = {s.title.lower() for s in _rows(db, Scenario, project)}
    rows = [
        Scenario(
            project_id=project.id, title=i.title, scenario_prompt=i.scenario_prompt,
            edge_case_category=i.edge_case_category, available_options=json.dumps(i.available_options),
            risk_level=i.risk_level, origin=ANALYSIS,
        )
        for i in items if i.title.lower() not in kept
    ]
    db.add_all(rows)
    db.flush()
    return rows


def _replace_feasibility(db: Session, project: Project, out) -> FeasibilityAssessment:
    db.query(FeasibilityAssessment).filter(
        FeasibilityAssessment.project_id == project.id, FeasibilityAssessment.origin == ANALYSIS
    ).delete()
    row = FeasibilityAssessment(
        project_id=project.id, estimated_budget=out.estimated_budget, client_budget=out.client_budget,
        estimated_weeks=out.estimated_weeks, client_timeline_weeks=out.client_timeline_weeks,
        feasibility_score=out.feasibility_score, budget_assessment=out.budget_assessment,
        timeline_assessment=out.timeline_assessment, feature_assessment=out.feature_assessment,
        risk_summary=out.risk_summary, recommendations="\n".join(out.recommendations),
        status="advisory", origin=ANALYSIS,
    )
    db.add(row)
    db.flush()
    return row


def validate_requirements(db: Session, project: Project, apply: bool = False) -> Dict[str, Any]:
    """Check that each confirmed requirement still has a verbatim client quote."""
    sources = collect_sources(db, project)
    evidence: Dict[int, List[Evidence]] = {}
    for row in _rows(db, Evidence, project):
        evidence.setdefault(row.requirement_id, []).append(row)
    requirements = _rows(db, Requirement, project)
    issues = []
    for req in requirements:
        if req.category != "confirmed":
            continue
        if not any(find_quote(e.quote_text, sources) for e in evidence.get(req.id, [])):
            issues.append({
                "requirement_id": req.id, "title": req.title,
                "problem": "No linked quote was found in the client's words.",
            })
            if apply:
                req.category = "unclear"
    if apply:
        db.commit()
    confirmed = sum(r.category == "confirmed" for r in requirements)
    good = confirmed if apply else confirmed - len(issues)
    return {
        "project_id": project.id, "checked": len(requirements), "issues": issues, "applied": apply,
        "completeness_score": round(100 * good / len(requirements), 1) if requirements else 0.0,
    }


def generate_questions(db: Session, project: Project, gemini: GeminiService) -> Dict[str, Any]:
    """Up to 10 main questions first, then only the follow-ups that still fit the project limit."""
    from app.services.adaptive_questions import generate_adaptive_batch

    if not first_round_done(project):
        return generate_adaptive_batch(db, project, gemini, target_count=FIRST_ROUND_LIMIT)
    kept = sum(q.origin != ANALYSIS for q in followup_questions(project))
    room = FOLLOWUP_LIMIT - kept - len(project.scenarios)
    if room <= 0:
        return {"source": "limit_reached", "question_round": project.question_round, "count": 0, "items": []}
    return generate_adaptive_batch(db, project, gemini, target_count=room)


def generate_scenarios(db: Session, project: Project, gemini: GeminiService) -> Dict[str, Any]:
    """Regenerate only the edge-case scenarios."""
    _ready_sources(db, project)
    agent = ScenariosAgent({"gemini": gemini})
    payload = ScenariosInput(
        project.id, project.summary or project.title,
        [r.title for r in _rows(db, Requirement, project) if r.category == "confirmed"], project_facts(project),
    )
    db.commit()
    out = agent.generate_scenarios(payload)
    kept_scenarios = len(_kept(db, Scenario, project))
    # One place always stays free for a follow-up question.
    room = max(0, FOLLOWUP_LIMIT - kept_scenarios - max(1, len(followup_questions(project))))
    rows = _replace_scenarios(db, project, out.scenarios[:room])
    db.commit()
    return {"source": out.source, "ai_error": agent.error, "items": rows}


def reality_check(
    db: Session, project: Project, gemini: GeminiService, client_budget: Optional[float],
    client_timeline_weeks: Optional[int], hourly_rate: Optional[float],
) -> Dict[str, Any]:
    """Estimate effort and compare it with the client's budget and date."""
    facts = project_facts(project)
    count = len(_rows(db, Requirement, project))
    if not facts and not count:
        raise BriefReadyException("Answer the questionnaire or add requirements before checking feasibility.", 409)
    payload = RealityCheckInput(
        project.id,
        client_budget if client_budget is not None else facts.get("client_budget"),
        client_timeline_weeks if client_timeline_weeks is not None else weeks_until(facts.get("deadline")),
        count, facts, hourly_rate,
    )
    db.commit()
    agent = RealityCheckAgent({"gemini": gemini})
    out = agent.suggest_tradeoffs(payload)
    row = _replace_feasibility(db, project, out)
    db.commit()
    return {**asdict(out), "id": row.id, "advisory_only": True, "ai_error": agent.error}


def analyze_scope_change(
    db: Session, project: Project, gemini: GeminiService, title: Optional[str], description: str,
    requested_by: Optional[str], hourly_rate: Optional[float], save: bool,
) -> Dict[str, Any]:
    """Compare a change with the approved scope and optionally log it."""
    approved = _rows(db, ApprovedScope, project)
    agent = ScopeGuardAgent({"gemini": gemini})
    payload = ScopeGuardInput(project.id, [s.scope_title for s in approved], description, hourly_rate)
    db.commit()
    out = agent.detect_scope_changes(payload)
    change = None
    if save:
        change = ScopeChange(
            project_id=project.id,
            scope_id=next((s.id for s in approved if s.scope_title == out.matched_scope_item), None),
            change_title=(title or description)[:250], description=description,
            impact_hours=out.impact_hours, impact_cost=out.impact_cost,
            impact_timeline_days=out.impact_timeline_days, requested_by=requested_by,
        )
        db.add(change)
        db.commit()
    return {**asdict(out), "change_id": change.id if change else None, "ai_error": agent.error}


def understanding(db: Session, project: Project) -> Dict[str, Any]:
    """Score how much is agreed, and compare the client's words with the developer's reading."""
    reqs = _rows(db, Requirement, project)
    quotes = {e.requirement_id: e.quote_text for e in _rows(db, Evidence, project)}
    questions, scenarios = _rows(db, Question, project), _rows(db, Scenario, project)
    ratings = [r.understanding_rating for r in _rows(db, ClientResponse, project) if r.understanding_rating is not None]
    parts = []

    def add(name: str, weight: int, done: float, total: float) -> None:
        if total:
            parts.append({"name": name, "weight": weight, "percent": round(100 * done / total, 1)})

    add("Confirmed requirements", 50, sum(r.category == "confirmed" for r in reqs), len(reqs))
    add("Follow-up questions answered", 20, sum(bool((q.answer_text or "").strip()) for q in questions), len(questions))
    add("Edge cases decided", 15, sum(bool((s.client_decision or "").strip()) for s in scenarios), len(scenarios))
    if ratings:
        add("Latest client rating", 15, ratings[-1], 100)
    weight = sum(p["weight"] for p in parts)
    score = round(sum(p["percent"] * p["weight"] for p in parts) / weight, 1) if reqs else 0.0
    order = {"missing": 0, "unclear": 1, "confirmed": 2}
    return {
        "project_id": project.id, "score": score, "breakdown": parts,
        "comparison": [
            {
                "requirement_id": r.id, "topic": r.title, "status": r.category,
                "client_expectation": quotes.get(r.id) or "Not stated by the client",
                "developer_understanding": r.description or r.title,
            }
            for r in sorted(reqs, key=lambda r: order.get(r.category, 1))
        ],
    }


def generate_brief(db: Session, project: Project, title: Optional[str] = None) -> BriefVersion:
    """Assemble a new brief version from checked requirements and client decisions."""
    reqs = _rows(db, Requirement, project)
    if not reqs:
        raise BriefReadyException("Run the analysis before generating a brief.", 409)
    evidence = {e.requirement_id: e for e in _rows(db, Evidence, project)}
    feasibility = _rows(db, FeasibilityAssessment, project)
    title = title or f"{project.title} - Project Brief"[:250]
    brief = OrchestratorAgent().assemble_brief(project.id, {
        "title": title, "client_name": project.client_name, "summary": project.summary,
        "date": date.today().isoformat(),
        "answers": engine.final_set(answers_of(project.discovery_session)),
        "requirements": [
            {
                "title": r.title, "category": r.category,
                "quote": evidence[r.id].quote_text if r.id in evidence else None,
                "source": (evidence[r.id].source_reference or "client") if r.id in evidence else None,
            }
            for r in reqs
        ],
        "scenarios": [
            {"title": s.title, "decision": s.client_decision}
            for s in _rows(db, Scenario, project) if (s.client_decision or "").strip()
        ],
        "open_questions": [
            q.question_text for q in _rows(db, Question, project) if not (q.answer_text or "").strip()
        ],
        "reality": {
            "risk_summary": feasibility[-1].risk_summary, "recommendations": feasibility[-1].recommendations,
        } if feasibility else None,
    })
    latest = db.query(func.max(BriefVersion.version_number)).filter(BriefVersion.project_id == project.id).scalar()
    row = BriefVersion(
        project_id=project.id, version_number=(latest or 0) + 1, title=title,
        content_markdown=brief["content_markdown"],
        mutual_understanding_score=understanding(db, project)["score"],
    )
    db.add(row)
    db.commit()
    return row


def update_brief(db: Session, brief: BriefVersion, data: Dict[str, Any]) -> BriefVersion:
    """Edit a draft. Once locked or sent to the client, edits are blocked."""
    if brief.is_locked:
        raise BriefReadyException("This brief version is locked and cannot be edited.", 409)
    if brief.status != "draft":
        raise BriefReadyException("This version was already sent to the client. Save a new version instead.", 409)
    for name, value in data.items():
        if name != "status" and value is not None:  # status only changes by sending or deciding
            setattr(brief, name, value)
    db.commit()
    db.refresh(brief)
    return brief


_UNDECIDED_ANS = re.compile(
    r"^(not sure|not decided|undecided|tbd|idk|maybe|don'?t know|no idea|n/a)\b",
    re.I,
)


def _is_clear_clarification(answer: str) -> tuple[bool, List[str]]:
    """Return (is_clear, vague_terms). Vague or undecided answers stay Unclear."""
    text = (answer or "").strip()
    if len(text) < 2 or _UNDECIDED_ANS.match(text):
        return False, []
    vague = detect_vague_terms(text)
    if vague:
        return False, vague
    # Single-word generic answers without concrete detail stay unclear unless they are explicit choices
    if len(text.split()) == 1 and text.lower() in {"yes", "no", "ok", "good", "nice"}:
        return False, []
    return True, []


def sync_requirement_from_answer(
    db: Session, project: Project, question: Question
) -> Optional[Requirement]:
    """Update or promote the linked requirement when a client answers a clarification question."""
    answer = (question.answer_text or "").strip()
    if not answer:
        return None

    is_clear, vague = _is_clear_clarification(answer)
    req: Optional[Requirement] = None
    if question.requirement_id:
        req = (
            db.query(Requirement)
            .filter(Requirement.id == question.requirement_id, Requirement.project_id == project.id)
            .first()
        )
    if req is None:
        # Fuzzy-match against existing unclear or missing requirements
        q_text = f"{question.question_text} {question.rationale or ''}".lower()
        q_tokens = set(re.findall(r"[a-z0-9]{3,}", q_text))
        best_score, best_req = 0.0, None
        for candidate in _rows(db, Requirement, project):
            if candidate.category not in ("unclear", "missing"):
                continue
            c_text = f"{candidate.title} {candidate.description or ''}".lower()
            c_tokens = set(re.findall(r"[a-z0-9]{3,}", c_text))
            overlap = len(q_tokens & c_tokens) / max(1, min(len(q_tokens), len(c_tokens)))
            seq = SequenceMatcher(None, q_text[:120], c_text[:120]).ratio()
            score = max(overlap, seq)
            if score > best_score:
                best_score, best_req = score, candidate
        if best_req is not None and best_score >= 0.35:
            req = best_req
            question.requirement_id = req.id

    if req is None:
        if not is_clear:
            return None
        req = Requirement(
            project_id=project.id,
            title=question.question_text[:200],
            description=answer,
            category="confirmed",
            priority="medium",
            confidence_score=0.85,
            status="confirmed",
            origin="manual",
        )
        db.add(req)
        db.flush()
        question.requirement_id = req.id
    else:
        if is_clear and req.category in ("unclear", "missing"):
            req.category = "confirmed"
            req.status = "confirmed"
            req.confidence_score = max(req.confidence_score or 0.0, 0.9)
        elif not is_clear and req.category == "missing":
            req.category = "unclear"

    src_ref = f"Question #{question.id} Answer"
    existing_ev = (
        db.query(Evidence)
        .filter(
            Evidence.project_id == project.id,
            Evidence.requirement_id == req.id,
            Evidence.source_reference == src_ref,
        )
        .first()
    )
    if existing_ev:
        existing_ev.quote_text = answer
        existing_ev.vague_terms = ", ".join(vague) or None
        existing_ev.validation_notes = (
            "Client clarification verified." if is_clear else "Answer remains vague or undecided."
        )
        existing_ev.status = "verified" if is_clear else "pending"
    else:
        db.add(
            Evidence(
                project_id=project.id,
                requirement_id=req.id,
                quote_text=answer,
                source_reference=src_ref,
                vague_terms=", ".join(vague) or None,
                validation_notes=(
                    "Client clarification verified."
                    if is_clear
                    else "Answer remains vague or undecided."
                ),
                status="verified" if is_clear else "pending",
                origin="manual",
            )
        )
    db.flush()
    return req


def record_approval(db: Session, project: Project, data: Dict[str, Any]) -> ApprovalRecord:
    """Store a decision. Approval also locks confirmed requirements as the scope baseline."""
    brief = db.query(BriefVersion).filter(
        BriefVersion.id == data["brief_version_id"], BriefVersion.project_id == project.id
    ).first()
    if brief is None:
        raise ResourceNotFoundError("BriefVersion", data["brief_version_id"])
    if brief.status == "approved":
        raise BriefReadyException("This version is already approved.", 409)
    record = ApprovalRecord(project_id=project.id, **data)
    brief.status = data["decision"]
    if data["decision"] == "approved":
        brief.is_locked = True
        project.status = "approved"
        project.workflow_status = "Approved"
        locked = {s.scope_title.lower() for s in _rows(db, ApprovedScope, project)}
        for req in _rows(db, Requirement, project):
            if req.category == "confirmed" and req.title.lower() not in locked:
                locked.add(req.title.lower())
                db.add(ApprovedScope(project_id=project.id, scope_title=req.title, scope_details=req.description))
    elif data["decision"] == "changes_requested":
        project.status = "changes_requested"
        project.workflow_status = "Changes Requested"
    elif data["decision"] == "rejected":
        project.status = "rejected"
        project.workflow_status = "Declined"
    db.add(record)
    db.commit()
    db.refresh(record)
    return record
