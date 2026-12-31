"""How the client and the freelancer work on one project: who may do what, and what happens next."""

from datetime import datetime, timezone
import json
import secrets
from typing import Any, Dict, List, Optional

from sqlalchemy import or_
from sqlalchemy.orm import Session

from app.core.exceptions import BriefReadyException, PermissionDeniedError
from app.db.base import utc_now
from app.models.brief import ApprovalRecord, BriefVersion
from app.models.discovery import DiscoverySession
from app.models.feasibility import ApprovedScope, ScopeChange
from app.models.project import Project
from app.models.requirement import Question, Requirement, Scenario
from app.models.user import User
from app.services.analysis import (
    ANALYSIS as FROM_AI,
    FOLLOWUP_LIMIT,
    first_round_done,
    followup_questions,
    record_approval,
    sync_requirement_from_answer,
)
from app.services.discovery import service as discovery
from app.services import matching
from app.services.plan import DONE, IN_PROGRESS, is_outdated, is_plan_completed, progress

CLIENT, FREELANCER = "client", "freelancer"
DRAFT, SENT, APPROVED = "draft", "sent", "approved"
# A change is requested by the client, pending while the client looks at the estimate, then decided.
REQUESTED, PENDING, REJECTED = "requested", "pending", "rejected"


def role_in(project: Project, user: Optional[User]) -> Optional[str]:
    """The user's side in this project, or None for outsiders."""
    if user is None:
        return None
    if user.id == project.client_id:
        return CLIENT
    if user.id in (project.freelancer_id, project.owner_id):
        return FREELANCER
    return None


def is_solo_client(project: Project) -> bool:
    """A client can prepare a brief alone, before any freelancer joins."""
    return project.owner_id == project.client_id and not project.freelancer_id


def require_role(project: Project, user: User, role: str, message: str) -> None:
    if role_in(project, user) != role:
        raise PermissionDeniedError(message)


# --- Projects and dashboards ---


def create_project(db: Session, user: User, data: Dict[str, Any]) -> Project:
    """Create a project on the creator's side. A client also gets their client page straight away."""
    project = Project(owner_id=user.id, workflow_status="Project Submitted", **data)
    if user.role == CLIENT:
        project.client_id, project.client_email = user.id, user.email
    else:
        project.freelancer_id = user.id
    db.add(project)
    db.commit()
    if user.role == CLIENT:
        discovery.share(db, discovery.get_session(db, project))
    return project


def is_build_unlocked(project: Project) -> bool:
    """Build stage (Development Plan & ScopeGuard) unlocks only after explicit brief approval."""
    if project.status == "rejected" or project.workflow_status == "Declined":
        return False
    return project.status == APPROVED or any(b.status == APPROVED for b in project.brief_versions)


def stage_gates(project: Project) -> Dict[str, Any]:
    """Strict 3-stage sequential workflow gates for the freelancer workspace."""
    has_requirements = bool(project.requirements)
    initial_scenario_tested = project.scenario_tested_at is not None
    q_round = project.question_round or 0
    asked = followup_questions(project)
    round1_completed = first_round_done(project)
    # With no place left for another question, answering what was asked is enough.
    limit_used = len(asked) + len(project.scenarios) >= FOLLOWUP_LIMIT and not _unanswered(project)
    round2_completed = round1_completed and (
        (q_round >= 2 and project.followups_submitted_at is not None)
        or any((q.answer_text or "").strip() for q in asked)
        or limit_used
    )
    # A project that already has a brief is past Step 1, also when it is older than this check.
    step1_verified = project.step1_verified_at is not None or bool(project.brief_versions)
    s3_done = is_build_unlocked(project)
    return {
        "stage1_done": step1_verified,
        "stage2_unlocked": step1_verified,
        "stage2_done": s3_done,
        "stage3_unlocked": s3_done,
        "stage4_unlocked": s3_done,
        "question_round": q_round,
        "step1_verified": step1_verified,
        "step1_checklist": {
            "has_requirements": has_requirements,
            "initial_scenario_tested": initial_scenario_tested,
            "round1_completed": round1_completed,
            "round2_completed": round2_completed,
            "step1_verified": step1_verified,
        },
    }


def verify_step1(db: Session, project: Project) -> Project:
    """Verify Step 1 (Requirement Analysis & 2 question rounds) and unlock Step 2."""
    gates = stage_gates(project)
    checklist = gates["step1_checklist"]
    missing = []
    if not checklist["has_requirements"]:
        missing.append("Run Requirement Analysis")
    if not checklist["initial_scenario_tested"]:
        missing.append("Run ScenarioStress")
    if not checklist["round1_completed"]:
        missing.append("Complete the main questions with the client")
    if not checklist["round2_completed"]:
        missing.append("Generate the follow-up questions and get them answered")
    if missing:
        raise BriefReadyException(
            f"Cannot complete Step 1 yet. Remaining: {'; '.join(missing)}.",
            409,
        )
    project.step1_verified_at = utc_now()
    project.workflow_status = "Under Review"
    db.commit()
    db.refresh(project)
    return project


def require_step2_unlocked(project: Project) -> None:
    """Block Step 2 brief generation on client-freelancer projects until Step 1 is verified."""
    is_two_sided = (
        project.client_id is not None
        and project.freelancer_id is not None
        and project.client_id != project.freelancer_id
    )
    if is_two_sided and project.step1_verified_at is None and not project.brief_versions:
        raise BriefReadyException(
            "Step 2 (Brief & Approval) is locked until Step 1 (Requirement Analysis, 2 question rounds, ScenarioStress, and verification) is completed.",
            409,
        )


def compute_workflow_status(project: Project) -> str:
    """Return the human-readable workflow status along the 9-stage lifecycle."""
    briefs = _briefs(project)
    latest = briefs[-1] if briefs else None
    if project.status == "rejected" or (latest and latest.status == "rejected"):
        return "Declined"
    if project.status == APPROVED or any(b.status == APPROVED for b in briefs):
        return "Approved"
    if project.status == "changes_requested" or (latest and latest.status == "changes_requested"):
        return "Changes Requested"
    if latest and latest.status == SENT:
        return "Mutual Review"
    if project.workflow_status in (
        "Project Submitted",
        "Under Analysis",
        "Questions Pending",
        "Client Responded",
        "Under Review",
        "Changes Requested",
        "Mutual Review",
        "Approved",
        "Declined",
    ):
        return project.workflow_status
    if has_new_answers(project):
        return "Under Review"
    if project.followups_sent_at is not None:
        answered = sum(bool((ans or "").strip()) for ans, _ in _followups(project))
        return "Client Responded" if answered else "Questions Pending"
    if project.requirements:
        return "Under Analysis"
    return "Project Submitted"


def list_projects(db: Session, user: User) -> List[Dict[str, Any]]:
    """Every project the user takes part in, newest change first."""
    rows = (
        db.query(Project)
        .filter(or_(Project.owner_id == user.id, Project.client_id == user.id, Project.freelancer_id == user.id))
        .order_by(Project.updated_at.desc(), Project.id.desc())
        .all()
    )
    return [project_card(p, user) for p in rows]


def project_card(project: Project, user: User) -> Dict[str, Any]:
    """Project fields plus what the dashboards need."""
    role, session = role_in(project, user), project.discovery_session
    fields = ("id", "owner_id", "title", "client_name", "client_email", "summary", "status", "created_at", "updated_at")
    return {
        **{name: getattr(project, name) for name in fields},
        "my_role": role,
        "is_owner": project.owner_id == user.id,
        "client_linked": project.client_id is not None,
        "freelancer_id": project.freelancer_id,
        "freelancer_name": project.freelancer.full_name if project.freelancer else None,
        "client_token": session.share_token if role == CLIENT and session else None,
        **_match_fields(project, user),
        "workflow_status": compute_workflow_status(project),
        "stage_gates": stage_gates(project),
        "question_round": project.question_round or 0,
        "step1_verified": project.step1_verified_at is not None,
        "followups_sent": project.followups_sent_at is not None,
        "followups_submitted": project.followups_submitted_at is not None,
        "client_comments": project.client_comments,
        "build_unlocked": is_build_unlocked(project),
        "scenario_tested": project.scenario_tested_at is not None,
        "build_completed": bool(project.build_completed),
        "build_completed_at": project.build_completed_at,
        "delivery_url": project.delivery_url,
        "delivery_status": project.delivery_status or "pending",
        "delivered_at": project.delivered_at,
        "next_step": next_step(project),
        "steps": steps(project),
        "has_new_answers": has_new_answers(project),
        "has_brief": shared_brief(project) is not None,
        "can_request_change": can_request_change(project),
        "activity": activity(project)[:6],
    }


def _match_fields(project: Project, user: Optional[User]) -> Dict[str, Any]:
    """What the client sees about finding a freelancer."""
    open_to_match = role_in(project, user) == CLIENT and is_solo_client(project)
    waiting = matching.pending_request(project) if open_to_match else None
    return {
        "can_find_freelancer": open_to_match,
        "pending_freelancer": waiting.freelancer.full_name if waiting else None,
    }


def can_request_change(project: Project) -> bool:
    """After approval, and only when there is a freelancer who can answer."""
    return not is_solo_client(project) and any(b.status == APPROVED for b in project.brief_versions)


def activity(project: Project) -> List[Dict[str, Any]]:
    """What happened in the project that both sides may know, newest first."""
    events: List[tuple] = [(project.created_at, "Project created")]
    decided = {APPROVED: "approved the brief", "changes_requested": "asked for changes to the brief", REJECTED: "rejected the brief"}
    events += [(a.approved_at, f"{a.approver_name} {decided[a.decision]}") for a in project.approval_records if a.decision in decided]
    for change in project.scope_changes:
        if change.status == REQUESTED:
            events.append((change.created_at, f"Change requested: {change.change_title}"))
        else:
            what = {PENDING: "Estimate sent", APPROVED: "Change approved", REJECTED: "Change declined"}.get(change.status, "Change")
            events.append((change.updated_at, f"{what}: {change.change_title}"))
    for question in project.questions:
        if _is_visible(project, question):
            answered = bool((question.answer_text or "").strip())
            events.append((
                question.updated_at if answered else question.created_at,
                f"{'Answered' if answered else 'New question'}: {question.question_text}",
            ))
    for phase in progress(project):
        if phase["changed_at"] and phase["status"] in (IN_PROGRESS, DONE):
            try:
                changed_dt = datetime.fromisoformat(str(phase["changed_at"]))
            except ValueError:
                changed_dt = None
            if changed_dt:
                events.append((
                    changed_dt,
                    f"{phase['title']}: {'finished' if phase['status'] == DONE else 'work started'}",
                ))
    if project.build_completed_at:
        events.append((project.build_completed_at, "Project build marked completed"))
    if project.delivered_at and project.delivery_url:
        events.append((project.delivered_at, f"Website delivered to client: {project.delivery_url}"))
    # SQLite returns times without a zone. They are stored in UTC.
    dated = [(at if at.tzinfo else at.replace(tzinfo=timezone.utc), text) for at, text in events if at]
    return [{"at": at, "text": text} for at, text in sorted(dated, key=lambda e: e[0], reverse=True)]


def _briefs(project: Project) -> List[BriefVersion]:
    return sorted(project.brief_versions, key=lambda b: b.version_number)


def shared_brief(project: Project) -> Optional[BriefVersion]:
    """The newest version the client may see. Drafts stay with the freelancer."""
    return next((b for b in reversed(_briefs(project)) if b.status != DRAFT), None)


def _followups(project: Project) -> List[tuple]:
    """(answer, last change) of every follow-up question and edge case."""
    rows = [(q.answer_text, q.updated_at) for q in project.questions]
    return rows + [(s.client_decision, s.updated_at) for s in project.scenarios]


def _unanswered(project: Project) -> int:
    return sum(not (answer or "").strip() for answer, _ in _followups(project))


def _is_visible(project: Project, row: Any) -> bool:
    """Follow-ups stay hidden until sent, except already-answered items or post-brief manual questions."""
    if project.followups_sent_at is not None:
        return True
    if row.origin == FROM_AI:
        return False
    answered = bool((getattr(row, "answer_text", None) or getattr(row, "client_decision", None) or "").strip())
    return answered or bool(project.brief_versions)


def _open_for_client(project: Project) -> List[Any]:
    """Follow-ups the client can see and has not answered."""
    rows = [q for q in project.questions if not (q.answer_text or "").strip()]
    rows += [s for s in project.scenarios if not (s.client_decision or "").strip()]
    return [row for row in rows if _is_visible(project, row)]


def _count(number: int, thing: str) -> str:
    return f"{number} {thing}{'s' if number != 1 else ''}"


def _as_utc(dt: Optional[datetime]) -> Optional[datetime]:
    if dt is None:
        return None
    return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)


def has_new_answers(project: Project) -> bool:
    """Follow-ups were answered after the last analysis, so the brief would miss them."""
    analysed = [_as_utc(r.created_at) for r in project.requirements if r.origin == "analysis" and r.created_at]
    if not analysed:
        return False
    latest_analysis = max(analysed)
    return any(
        (answer or "").strip() and changed is not None and _as_utc(changed) > latest_analysis
        for answer, changed in _followups(project)
    )


# The one path both sides follow, in this order.
QUESTIONS, ANALYSIS, FOLLOWUPS, BRIEF, BUILD = "questions", "analysis", "followups", "brief", "build"


def next_step(project: Project) -> Dict[str, Optional[str]]:
    """Which step the project is on, who has to act, and what they have to do."""
    solo = is_solo_client(project)
    builder = CLIENT if solo else FREELANCER
    briefs, session = _briefs(project), project.discovery_session
    latest = briefs[-1] if briefs else None

    def step(name: str, who: Optional[str], text: str) -> Dict[str, Optional[str]]:
        return {"step": name, "waiting_on": who, "text": text}

    if latest and latest.status == APPROVED:
        if solo:
            if waiting := matching.pending_request(project):
                return step(BUILD, FREELANCER, f"{waiting.freelancer.full_name} has to answer your request")
            return step(BUILD, CLIENT, "Find a freelancer for the approved brief")
        changes = [c.status for c in project.scope_changes]
        if PENDING in changes:
            return step(BUILD, CLIENT, f"Decide on {_count(changes.count(PENDING), 'change')}")
        approved_at = max((_as_utc(a.approved_at) for a in latest.approval_records if a.decision == APPROVED and a.approved_at), default=None)
        asked_later = [r for r in _open_for_client(project) if approved_at and r.created_at and _as_utc(r.created_at) > approved_at]
        if asked_later:
            return step(BUILD, CLIENT, f"Answer {_count(len(asked_later), 'new question')}")
        if REQUESTED in changes:
            asked = _count(changes.count(REQUESTED), "change")
            return {**step(BUILD, FREELANCER, f"Estimate {asked} the client asked for"), "page": "scope"}
        if project.development_plan and is_outdated(project):
            return step(BUILD, FREELANCER, "Rebuild the development plan: the scope changed")
        if project.development_plan:
            phases = progress(project)
            working = [p["title"] for p in phases if p["status"] == IN_PROGRESS]
            if all(p["status"] == DONE for p in phases):
                return step(BUILD, None, "All the work is finished.")
            if working:
                return step(BUILD, None, f"Work in progress: {working[0]}")
            return step(BUILD, None, "Everything is agreed. Work can start.")
        return step(BUILD, FREELANCER, "Create the development plan")
    if latest and latest.status == SENT:
        return step(BRIEF, CLIENT, "Review and approve the brief")
    if latest and latest.status != DRAFT:
        return step(BRIEF, builder, "Update the brief: the client asked for changes")
    if not project.requirements:
        if (session is not None and session.status == discovery.COMPLETED) or project.requests:
            return step(ANALYSIS, builder, "Run the AI check")
        return step(QUESTIONS, CLIENT, "Answer the project questions")
    pending = _unanswered(project)
    open_now = len(_open_for_client(project))
    if open_now:
        return step(FOLLOWUPS, CLIENT, f"Answer {_count(open_now, 'follow-up question')}")
    if pending and pending == len(_followups(project)):  # nobody has answered a first round yet
        return step(FOLLOWUPS, builder, "Send the follow-up questions to the client")
    if latest is None or solo or has_new_answers(project):
        return step(BRIEF, builder, "Create the brief")
    return step(BRIEF, builder, "Send the brief to the client")


def steps(project: Project) -> List[Dict[str, Any]]:
    """The five steps with what is finished, for the progress bar on every page."""
    pending = _unanswered(project)
    seen = shared_brief(project) is not None
    first_round_done = not project.followups_sent_at and pending < len(_followups(project))
    analysed = bool(project.requirements)
    completed = project.discovery_session is not None and project.discovery_session.status == discovery.COMPLETED
    done = {
        QUESTIONS: completed or analysed,
        ANALYSIS: analysed,
        FOLLOWUPS: analysed and (not pending or seen or first_round_done),
        BRIEF: any(b.status == APPROVED for b in project.brief_versions),
        BUILD: False,
    }
    current = next_step(project)["step"]
    phases = progress(project)
    if done[BRIEF] and phases and all(p["status"] == DONE for p in phases):
        return [{"key": key, "done": True, "current": key == current} for key in done]
    return [{"key": key, "done": value and key != current, "current": key == current} for key, value in done.items()]


# --- Freelancer sends work to the client ---


def send_followups(db: Session, project: Project) -> Dict[str, Any]:
    """Show the follow-up questions and edge cases on the client page."""
    if not project.questions and not project.scenarios:
        raise BriefReadyException("There are no follow-up questions yet. Run the analysis first.", 409)
    project.followups_sent_at = utc_now()
    project.followups_submitted_at = None
    project.workflow_status = "Questions Pending"
    token = discovery.share(db, discovery.get_session(db, project))
    db.commit()
    return {"share_token": token, "unanswered": _unanswered(project)}


def send_brief(db: Session, brief: BriefVersion) -> Dict[str, Any]:
    """Lock a version and put it on the client page for a decision."""
    project = brief.project
    if brief.id != _briefs(project)[-1].id:
        raise BriefReadyException("Only the newest version can be sent.", 409)
    if brief.status != DRAFT:
        raise BriefReadyException("This version was already sent.", 409)
    brief.status = SENT
    brief.is_locked = True
    project.workflow_status = "Mutual Review"
    token = discovery.share(db, discovery.get_session(db, project))
    db.commit()
    return {"share_token": token, "brief_id": brief.id, "status": brief.status}


def publish_client_run(db: Session, project: Project, brief_id: Optional[int]) -> None:
    """A client who runs the analysis sees the results at once; nobody else has to send them.

    The first run only asks follow-up questions. The brief appears once those had their turn.
    """
    project.followups_sent_at = utc_now()
    brief = db.get(BriefVersion, brief_id) if brief_id else None
    if brief and (brief.version_number > 1 or not _unanswered(project)):
        brief.status = SENT
    db.commit()


# --- Approval ---


def decide(db: Session, project: Project, user: User, data: Dict[str, Any]) -> ApprovalRecord:
    """Record a decision from a signed-in user and be honest about who made it."""
    if role_in(project, user) == CLIENT:
        data = {**data, "approver_name": user.full_name, "approver_role": CLIENT}
        source = "client_account"
    else:
        if data.get("approver_role") == CLIENT and project.client_id:
            raise PermissionDeniedError("This client has an account, so only they can record their decision.")
        source = "recorded_by_freelancer"
    return record_approval(db, project, {**data, "approver_id": user.id, "source": source})


# --- Client page (private link) ---


def require_client_writer(session: DiscoverySession, user: Optional[User]) -> None:
    """Once a client account is linked, the link alone is not enough to change or approve anything."""
    client_id = session.project.client_id
    if client_id and (user is None or user.id != client_id):
        raise PermissionDeniedError("Sign in with the client account linked to this project to continue.")


def _json_list(raw: Optional[str]) -> List[str]:
    try:
        items = json.loads(raw or "[]")
    except ValueError:
        return []
    return [str(o) for o in items] if isinstance(items, list) else []


def _json_options(raw: Optional[str]) -> List[Any]:
    try:
        items = json.loads(raw or "[]")
    except ValueError:
        return []
    return items if isinstance(items, list) else []


def _options(scenario: Scenario) -> List[str]:
    return _json_list(scenario.available_options)


def _referenced_bank_ids(cond: Any) -> set[str]:
    if not isinstance(cond, dict):
        return set()
    if "q" in cond:
        return {str(cond["q"])}
    ids: set[str] = set()
    for key in ("all", "any"):
        for sub in cond.get(key) or []:
            ids.update(_referenced_bank_ids(sub))
    if "not" in cond:
        ids.update(_referenced_bank_ids(cond["not"]))
    return ids


def _bank_states(questions: List[Question]) -> tuple[Dict[str, set[str]], set[str]]:
    from app.services.discovery import engine as discovery_engine

    bank_idx = discovery_engine.question_index()
    states: Dict[str, set[str]] = {}
    present_ids: set[str] = set()
    for q in questions:
        if not q.bank_question_id:
            continue
        qid = str(q.bank_question_id)
        present_ids.add(qid)
        sel = _json_list(q.selected_options)
        if sel:
            states[qid] = set(sel)
            continue
        if q.answer_text:
            ans_lower = q.answer_text.strip().lower()
            matched_keys: set[str] = set()
            bank_q = bank_idx.get(qid) or {}
            for opt in bank_q.get("options") or []:
                if isinstance(opt, dict):
                    key = str(opt.get("key", ""))
                    label = str(opt.get("label", "")).strip().lower()
                    if key.lower() == ans_lower or (label and label in ans_lower):
                        matched_keys.add(key)
            if matched_keys:
                states[qid] = matched_keys
    return states, present_ids


def _condition_met(
    question: Question,
    answers_by_id: Dict[int, Optional[str]],
    bank_states: Optional[Dict[str, set[str]]] = None,
    present_bank_ids: Optional[set[str]] = None,
    bank_idx: Optional[Dict[str, Dict[str, Any]]] = None,
) -> bool:
    if question.condition_question_id:
        parent_ans = (answers_by_id.get(question.condition_question_id) or "").strip().lower()
        expected = (question.condition_expected_answer or "").strip().lower()
        if not expected:
            if not parent_ans:
                return False
        elif not (parent_ans == expected or expected in parent_ans):
            return False

    if question.bank_question_id and bank_idx and bank_states is not None and present_bank_ids is not None:
        bank_q = bank_idx.get(str(question.bank_question_id))
        if bank_q and bank_q.get("ask_if"):
            ref_ids = _referenced_bank_ids(bank_q["ask_if"])
            if ref_ids and ref_ids.issubset(present_bank_ids):
                from app.services.discovery import engine as discovery_engine

                if not discovery_engine.evaluate(bank_q["ask_if"], bank_states):
                    return False
    return True


def portal_state(session: DiscoverySession, user: Optional[User]) -> Dict[str, Any]:
    """Everything the client may see. Internal notes, estimates and drafts are left out."""
    from app.services.discovery import engine as discovery_engine

    project = session.project
    is_client = role_in(project, user) == CLIENT
    brief = shared_brief(project)
    solo = is_solo_client(project)
    decisions = sorted(brief.approval_records, key=lambda a: a.id) if brief else []
    answers_by_id = {item.id: item.answer_text for item in project.questions}
    bank_states, present_bank_ids = _bank_states(project.questions)
    bank_idx = discovery_engine.question_index()
    return {
        "project_id": project.id if is_client else None,
        "project_title": project.title,
        "client_name": project.client_name,
        "summary": project.summary,
        "freelancer_name": project.freelancer.full_name if project.freelancer else None,
        "questionnaire_status": session.status,
        "is_client": is_client,
        "client_linked": project.client_id is not None,
        "can_edit": is_client or project.client_id is None,
        "can_run_analysis": is_client and solo and session.status == discovery.COMPLETED
        and not (brief and brief.status == APPROVED),
        "can_invite": is_client and solo and brief is not None,
        # A client without a freelancer answers the questions first. They also decide the match.
        "can_answer_questions": is_client and solo and session.status != discovery.COMPLETED,
        **_match_fields(project, user),
        "invite_token": project.invite_token if is_client else None,
        "followups": [
            {
                "id": q.id,
                "bank_question_id": q.bank_question_id,
                "question": q.question_text,
                "why": q.rationale,
                "options": _json_options(q.options),
                "multi_select": bool(q.multi_select),
                "allow_other": bool(q.allow_other),
                "is_required": bool(q.is_required),
                "selected_options": _json_list(q.selected_options),
                "client_comment": q.client_comment,
                "condition_question_id": q.condition_question_id,
                "condition_expected_answer": q.condition_expected_answer,
                "answer": q.answer_text,
            }
            for q in sorted(project.questions, key=lambda q: (q.rank_order, q.id))
            if _is_visible(project, q)
            and _condition_met(q, answers_by_id, bank_states, present_bank_ids, bank_idx)
        ],
        "scenarios": [
            {"id": s.id, "title": s.title, "question": s.scenario_prompt, "options": _options(s),
             "answer": s.client_decision}
            for s in sorted(project.scenarios, key=lambda s: s.id) if _is_visible(project, s)
        ],
        "can_request_change": can_request_change(project),
        "progress": progress(project) if can_request_change(project) else [],
        "scope": [s.scope_title for s in sorted(project.approved_scopes, key=lambda s: s.id) if s.status == "active"],
        "activity": activity(project)[:10],
        "changes": [
            {"id": c.id, "title": c.change_title, "description": c.description, "status": c.status,
             "impact_hours": c.impact_hours, "impact_cost": c.impact_cost,
             "impact_timeline_days": c.impact_timeline_days, "requested_by": c.requested_by, "at": c.created_at}
            for c in sorted(project.scope_changes, key=lambda c: -c.id)
        ],
        "brief": {
            "id": brief.id, "version_number": brief.version_number, "title": brief.title,
            "content_markdown": brief.content_markdown, "status": brief.status,
            "is_locked": bool(brief.is_locked),
            "decisions": [
                {"name": d.approver_name, "role": d.approver_role, "decision": d.decision,
                 "comments": d.comments, "at": d.approved_at, "source": d.source}
                for d in decisions
            ],
        } if brief else None,
        "next_step": next_step(project),
        "steps": steps(project),
        "analysed": bool(project.requirements),
        "workflow_status": compute_workflow_status(project),
        "stage_gates": stage_gates(project),
        "question_round": project.question_round or 0,
        "step1_verified": project.step1_verified_at is not None,
        "followups_sent": project.followups_sent_at is not None,
        "followups_submitted": project.followups_submitted_at is not None,
        "client_comments": project.client_comments,
        "build_unlocked": is_build_unlocked(project),
        "build_completed": bool(project.build_completed),
        "build_completed_at": project.build_completed_at,
        "delivery_url": project.delivery_url,
        "delivery_status": project.delivery_status or "pending",
        "delivered_at": project.delivered_at,
    }


def answer_followup(
    db: Session,
    session: DiscoverySession,
    kind: str,
    item_id: int,
    text: str,
    selected_options: Optional[List[str]] = None,
    comment: Optional[str] = None,
) -> None:
    """Save the client's answer. It is kept when the analysis runs again."""
    from app.services.discovery import engine as discovery_engine

    project = session.project
    model = Question if kind == "question" else Scenario
    row = db.query(model).filter(model.id == item_id, model.project_id == project.id).first()
    if row is None or not _is_visible(project, row):
        raise BriefReadyException("This question is not available any more. Reload the page.", 404)
    brief = shared_brief(project)
    old = row.answer_text if kind == "question" else row.client_decision
    if brief and brief.status == APPROVED and (old or "").strip():
        raise BriefReadyException("This answer is part of the approved brief. Ask for a change instead.", 409)
    if project.followups_submitted_at is not None:
        raise BriefReadyException("Your responses were already submitted and are waiting for review.", 409)
    value = text.strip() or None
    if kind == "question":
        if row.is_required and not value and not (selected_options or []):
            raise BriefReadyException("This question is required. Please choose or enter an answer.", 422)
        row.answer_text, row.status = value, "answered" if (value or selected_options) else "unanswered"
        if selected_options is not None:
            row.selected_options = json.dumps([str(x) for x in selected_options])
        if comment is not None:
            row.client_comment = comment.strip() or None
        if value or selected_options:
            sync_requirement_from_answer(db, project, row)
        # Invalidate answers for child conditional questions that are no longer applicable
        answers_by_id = {q.id: q.answer_text for q in project.questions}
        answers_by_id[row.id] = value
        bank_states, present_bank_ids = _bank_states(project.questions)
        bank_idx = discovery_engine.question_index()
        for child in project.questions:
            if child.id == row.id:
                continue
            if not _condition_met(child, answers_by_id, bank_states, present_bank_ids, bank_idx):
                child.answer_text = None
                child.selected_options = None
                child.client_comment = None
                child.status = "unanswered"
    else:
        row.client_decision, row.status = value, "decided" if value else "pending"
    row.origin = "manual"
    db.commit()


def submit_followups(
    db: Session, session: DiscoverySession, user: Optional[User], comments: Optional[str] = None
) -> None:
    """Client submits all follow-up answers; hides form and awaits freelancer review."""
    project = session.project
    _require_client_side(project, user)
    if project.followups_sent_at is None:
        raise BriefReadyException("No follow-up questions have been sent yet.", 409)
    if project.followups_submitted_at is not None:
        raise BriefReadyException("Responses were already submitted.", 409)
    if comments is not None and comments.strip():
        project.client_comments = comments.strip()
    project.followups_submitted_at = utc_now()
    project.workflow_status = "Client Responded"
    db.commit()


def decide_from_link(
    db: Session, session: DiscoverySession, user: Optional[User], brief_id: int, data: Dict[str, Any]
) -> None:
    """The client's own decision on exactly the version they were shown."""
    project, brief = session.project, shared_brief(session.project)
    if brief is None or brief.id != brief_id:
        raise BriefReadyException("A newer version of the brief is available. Reload the page.", 409)
    if user is not None and role_in(project, user) == CLIENT:
        decide(db, project, user, {"brief_version_id": brief_id, **data})
        return
    if role_in(project, user) == FREELANCER:
        raise PermissionDeniedError("You are the freelancer on this project. The client has to decide.")
    record_approval(db, project, {
        "brief_version_id": brief_id, **data, "approver_role": CLIENT, "source": "client_link",
    })


# --- Changes after approval: the client asks, the freelancer estimates, the client decides ---


def _require_client_side(project: Project, user: Optional[User]) -> None:
    if role_in(project, user) == FREELANCER:
        raise PermissionDeniedError("You are the freelancer on this project. The client has to do this.")


def request_change(db: Session, session: DiscoverySession, user: Optional[User], text: str) -> None:
    """The client asks for something that is not in the approved brief."""
    project = session.project
    _require_client_side(project, user)
    if not can_request_change(project):
        raise BriefReadyException("Changes can be requested once a brief is approved and a freelancer has joined.", 409)
    text = text.strip()
    name = user.full_name if role_in(project, user) == CLIENT else project.client_name
    db.add(ScopeChange(
        project_id=project.id, change_title=" ".join(text.split())[:250], description=text,
        requested_by=name[:150], status=REQUESTED,
    ))
    db.commit()


def _close_change(db: Session, project: Project, change: ScopeChange, status: str) -> None:
    """Store the decision. An approved change becomes part of the scope."""
    change.status = status
    if status == APPROVED:
        scope = ApprovedScope(
            project_id=project.id, scope_title=change.change_title, scope_details=change.description,
            baseline_hours=change.impact_hours, baseline_cost=change.impact_cost,
        )
        db.add(scope)


def decide_change(
    db: Session, session: DiscoverySession, user: Optional[User], change_id: int, data: Dict[str, Any]
) -> None:
    """The client accepts or declines exactly the estimate they were shown."""
    project = session.project
    _require_client_side(project, user)
    change = next((c for c in project.scope_changes if c.id == change_id), None)
    if change is None or change.status != PENDING:
        raise BriefReadyException("This change is not waiting for a decision any more. Reload the page.", 409)
    shown = ("impact_hours", "impact_cost", "impact_timeline_days")
    if any(getattr(change, name) != data[name] for name in shown):
        raise BriefReadyException("The estimate was updated. Reload the page and check it again.", 409)
    _close_change(db, project, change, data["decision"])
    db.commit()


def update_change(db: Session, project: Project, change: ScopeChange, data: Dict[str, Any]) -> None:
    """The freelancer estimates a change, or records a decision for a client without an account."""
    if change.status in (APPROVED, REJECTED):
        raise BriefReadyException("This change was already decided.", 409)
    status = data.pop("status", None)
    if status == APPROVED and project.client_id:
        raise PermissionDeniedError("This client has an account, so only they can approve the change.")
    for field, value in data.items():
        setattr(change, field, value)
    if status:
        _close_change(db, project, change, status)
    db.commit()
    db.refresh(change)


def claim_as_client(db: Session, session: DiscoverySession, user: User) -> None:
    """Link a client account to a project that a freelancer created."""
    project = session.project
    if user.role != CLIENT:
        raise PermissionDeniedError("Only a client account can be linked here.")
    if project.client_id == user.id:
        return
    if project.client_id:
        raise BriefReadyException("Another client account is already linked to this project.", 409)
    if project.owner_id == user.id:
        raise PermissionDeniedError("You created this project as the freelancer.")
    project.client_id = user.id
    db.commit()


# --- Client shares a brief with a freelancer ---


def create_invite(db: Session, project: Project, user: User) -> str:
    """Create (or return) the single-use link for a freelancer."""
    require_role(project, user, CLIENT, "Only the client can share this brief with a freelancer.")
    if project.freelancer_id:
        raise BriefReadyException("A freelancer is already working on this project.", 409)
    if shared_brief(project) is None:
        raise BriefReadyException("Create the brief before you share it.", 409)
    if not project.invite_token:
        project.invite_token = secrets.token_urlsafe(32)
        db.commit()
    return project.invite_token


def cancel_invite(db: Session, project: Project, user: User) -> None:
    require_role(project, user, CLIENT, "Only the client can turn off this link.")
    project.invite_token = None
    db.commit()


def get_invite(db: Session, token: str) -> Project:
    project = db.query(Project).filter(Project.invite_token == token).first()
    if project is None or project.freelancer_id:
        raise BriefReadyException("This invitation was already used or turned off. Ask the client for a new one.", 404)
    return project


def accept_invite(db: Session, token: str, user: User) -> Project:
    """The freelancer joins. The link stops working, so nobody else can use it."""
    project = get_invite(db, token)
    if user.role == CLIENT:
        raise PermissionDeniedError("Sign in with a freelancer account to accept this brief.")
    if project.client_id == user.id:
        raise PermissionDeniedError("You are the client on this project.")
    # Conditional update: if two freelancers accept together, only the first one gets the project.
    taken = (
        db.query(Project)
        .filter(Project.id == project.id, Project.freelancer_id.is_(None), Project.invite_token == token)
        .update({"freelancer_id": user.id, "invite_token": None}, synchronize_session=False)
    )
    waiting = matching.pending_request(project)
    if taken and waiting:  # an open request to someone else ends here
        matching.close_request(db, waiting, matching.CANCELLED)
    db.commit()
    db.refresh(project)
    if not taken:
        raise BriefReadyException("Another freelancer accepted this brief first.", 409)
    return project


def remove_freelancer(db: Session, project: Project, user: User) -> None:
    """End the link between a client's project and a freelancer."""
    if project.owner_id == project.freelancer_id or project.freelancer_id is None:
        raise BriefReadyException("There is no invited freelancer on this project.", 409)
    if user.id not in (project.client_id, project.freelancer_id):
        raise PermissionDeniedError("You do not have access to this project.")
    project.freelancer_id = None
    db.commit()


def submit_project(
    db: Session, project: Project, user: User, freelancer_id: Optional[int] = None
) -> Dict[str, Any]:
    """Client submits a project and can ask a freelancer, who still has to accept."""
    if role_in(project, user) != CLIENT and project.owner_id != user.id:
        raise PermissionDeniedError("Only the client can submit this project.")
    if freelancer_id is not None:
        matching.send_request(db, project, user, freelancer_id)
    project.workflow_status = "Project Submitted"
    db.commit()
    db.refresh(project)
    return project_card(project, user)


def mark_scenario_tested(db: Session, project: Project, user: User) -> Dict[str, Any]:
    """Record that the freelancer ran ScenarioStress on the project."""
    require_role(project, user, FREELANCER, "Only the freelancer can run ScenarioStress.")
    project.scenario_tested_at = utc_now()
    if project.followups_sent_at is not None and any((ans or "").strip() for ans, _ in _followups(project)):
        project.workflow_status = "Under Review"
    db.commit()
    db.refresh(project)
    return project_card(project, user)


def mark_build_completed(db: Session, project: Project, user: User) -> Dict[str, Any]:
    """Freelancer marks the approved project build as completed, unlocking client delivery."""
    require_role(project, user, FREELANCER, "Only the freelancer can mark the build completed.")
    if not is_build_unlocked(project):
        raise BriefReadyException("The client must approve the final brief before build completion.", 409)
    if not is_plan_completed(project):
        raise BriefReadyException(
            "Complete every Build Plan task and milestone before marking the build as completed.",
            409,
        )
    project.build_completed = True
    project.build_completed_at = utc_now()
    project.build_completed_by_id = user.id
    db.commit()
    db.refresh(project)
    return project_card(project, user)


def send_delivery(db: Session, project: Project, user: User, website_url: str) -> Dict[str, Any]:
    """Persist the live website delivery URL and mark delivery as sent to the client."""
    require_role(project, user, FREELANCER, "Only the freelancer can deliver the completed project.")
    if not is_build_unlocked(project) or not project.build_completed:
        raise BriefReadyException("Mark the build as completed before sending the delivery URL.", 409)
    project.delivery_url = website_url
    project.delivery_status = "sent"
    project.delivered_at = utc_now()
    db.commit()
    db.refresh(project)
    return project_card(project, user)
