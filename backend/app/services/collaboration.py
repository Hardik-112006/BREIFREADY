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
from app.services.analysis import ANALYSIS as FROM_AI, record_approval
from app.services.discovery import service as discovery
from app.services.plan import DONE, IN_PROGRESS, is_outdated, progress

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
    project = Project(owner_id=user.id, **data)
    if user.role == CLIENT:
        project.client_id, project.client_email = user.id, user.email
    else:
        project.freelancer_id = user.id
    db.add(project)
    db.commit()
    if user.role == CLIENT:
        discovery.share(db, discovery.get_session(db, project))
    return project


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
        "freelancer_name": project.freelancer.full_name if project.freelancer else None,
        "client_token": session.share_token if role == CLIENT and session else None,
        "next_step": next_step(project),
        "steps": steps(project),
        "has_new_answers": has_new_answers(project),
        "has_brief": shared_brief(project) is not None,
        "can_request_change": can_request_change(project),
        "activity": activity(project)[:6],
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
            events.append((
                datetime.fromisoformat(phase["changed_at"]),
                f"{phase['title']}: {'finished' if phase['status'] == DONE else 'work started'}",
            ))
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
    """AI follow-ups wait until they are sent. What a person wrote or answered is on the client page."""
    return project.followups_sent_at is not None or row.origin != FROM_AI


def _open_for_client(project: Project) -> List[Any]:
    """Follow-ups the client can see and has not answered."""
    rows = [q for q in project.questions if not (q.answer_text or "").strip()]
    rows += [s for s in project.scenarios if not (s.client_decision or "").strip()]
    return [row for row in rows if _is_visible(project, row)]


def _count(number: int, thing: str) -> str:
    return f"{number} {thing}{'s' if number != 1 else ''}"


def has_new_answers(project: Project) -> bool:
    """Follow-ups were answered after the last analysis, so the brief would miss them."""
    analysed = [r.created_at for r in project.requirements if r.origin == "analysis"]
    return bool(analysed) and any(
        (answer or "").strip() and changed > max(analysed) for answer, changed in _followups(project)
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
            return step(BUILD, CLIENT, "Share the approved brief with a freelancer")
        changes = [c.status for c in project.scope_changes]
        if PENDING in changes:
            return step(BUILD, CLIENT, f"Decide on {_count(changes.count(PENDING), 'change')}")
        approved_at = max((a.approved_at for a in latest.approval_records if a.decision == APPROVED), default=None)
        asked_later = [r for r in _open_for_client(project) if approved_at and r.created_at > approved_at]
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


def _options(scenario: Scenario) -> List[str]:
    try:
        options = json.loads(scenario.available_options or "[]")
    except ValueError:
        return []
    return [str(o) for o in options] if isinstance(options, list) else []


def portal_state(session: DiscoverySession, user: Optional[User]) -> Dict[str, Any]:
    """Everything the client may see. Internal notes, estimates and drafts are left out."""
    project = session.project
    is_client = role_in(project, user) == CLIENT
    brief = shared_brief(project)
    solo = is_solo_client(project)
    decisions = sorted(brief.approval_records, key=lambda a: a.id) if brief else []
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
        "invite_token": project.invite_token if is_client else None,
        "followups": [
            {"id": q.id, "question": q.question_text, "why": q.rationale, "answer": q.answer_text}
            for q in sorted(project.questions, key=lambda q: (q.rank_order, q.id)) if _is_visible(project, q)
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
            "decisions": [
                {"name": d.approver_name, "role": d.approver_role, "decision": d.decision,
                 "comments": d.comments, "at": d.approved_at, "source": d.source}
                for d in decisions
            ],
        } if brief else None,
        "next_step": next_step(project),
        "steps": steps(project),
        "analysed": bool(project.requirements),
    }


def answer_followup(db: Session, session: DiscoverySession, kind: str, item_id: int, text: str) -> None:
    """Save the client's answer. It is kept when the analysis runs again."""
    project = session.project
    model = Question if kind == "question" else Scenario
    row = db.query(model).filter(model.id == item_id, model.project_id == project.id).first()
    if row is None or not _is_visible(project, row):
        raise BriefReadyException("This question is not available any more. Reload the page.", 404)
    brief = shared_brief(project)
    old = row.answer_text if kind == "question" else row.client_decision
    if brief and brief.status == APPROVED and (old or "").strip():
        raise BriefReadyException("This answer is part of the approved brief. Ask for a change instead.", 409)
    value = text.strip() or None
    if kind == "question":
        row.answer_text, row.status = value, "answered" if value else "unanswered"
    else:
        row.client_decision, row.status = value, "decided" if value else "pending"
    row.origin = "manual"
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
