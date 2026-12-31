"""Matches a client's project with freelancers. Code scores, the client picks, the freelancer decides.

No AI is involved: the same project and profiles always give the same order, and every reason shown
comes from stored data.
"""

import re
from typing import Any, Dict, List, Optional, Set

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.exceptions import BriefReadyException, PermissionDeniedError, ResourceNotFoundError
from app.db.base import utc_now
from app.models.match import MatchRequest
from app.models.project import Project
from app.models.user import User
from app.services.analysis import project_facts

PENDING, ACCEPTED, DECLINED, CANCELLED = "pending", "accepted", "declined", "cancelled"
TOP = 3
SKILL_POINTS, BUDGET_POINTS, WORKLOAD_POINTS = 60, 20, 20

# skill -> (label, facts from the questionnaire, words to look for when it was not filled in)
SKILLS: Dict[str, tuple] = {
    "website": ("Business websites", ("info_only", "frequent_content"),
                r"portfolio|landing page|blog|gallery|company website|information website"),
    "shop": ("Online shops and stock", ("stock_tracking",),
             r"e-?commerce|online (?:store|shop|order\w*)|cart|products?|inventory|stock"),
    "payments": ("Online payments", ("payment_required", "refunds"), r"payments?|upi|checkout|refunds?|razorpay|stripe"),
    "booking": ("Bookings and appointments", ("booking_required",), r"bookings?|appointments?|reservations?|slots?"),
    "accounts": ("Logins and dashboards", ("accounts_required", "multiple_roles"),
                 r"log ?in|accounts?|dashboards?|admin|portal"),
    "messaging": ("WhatsApp, SMS and email", ("messages", "sms", "whatsapp"), r"whatsapp|sms|notifications?|reminders?"),
    "integrations": ("Integrations with other software", ("integration",), r"integrat\w+|crm|erp|third.party"),
    "files": ("File uploads and media", ("file_uploads", "large_media"), r"uploads?|videos?|documents?|attachments?"),
    "privacy": ("Sensitive data", ("sensitive_data", "minors"), r"patients?|medical|health records?|children|students?"),
    "scale": ("High traffic and uptime", ("high_traffic", "critical_uptime"), r"high traffic|thousands of users|24/7"),
}


def label(skill: str) -> str:
    return SKILLS[skill][0]


def project_needs(project: Project) -> List[str]:
    """What the project needs: from the client's answers, or from their words when there are none."""
    facts = project_facts(project)
    needs = [key for key, (_, names, _words) in SKILLS.items() if any(facts.get(n) is True for n in names)]
    if needs:
        return needs
    text = " ".join([project.title, project.summary or "", *(r.raw_content for r in project.requests)]).lower()
    # "No payment" is not a need. Drop what follows a negation, up to the end of that phrase.
    text = re.sub(r"\b(?:no|not|without|don'?t need)\b[^.,;\n]*", " ", text)
    return [key for key, (_, _names, words) in SKILLS.items() if re.search(rf"\b(?:{words})\b", text)]


def _is_finished(project: Project) -> bool:
    return bool(project.build_completed) or project.status == "rejected" or project.workflow_status == "Declined"


def _score(
    freelancer: User, needs: List[str], budget: Optional[float], work: List[Project], needs_of: Dict[int, List[str]]
) -> Dict[str, Any]:
    """Points and the reasons behind them."""
    # Approved projects count as proof, so a freelancer without a filled-in profile is not invisible.
    proven: Set[str] = {n for p in work if p.status == "approved" for n in needs_of[p.id]}
    declared = set(freelancer.skills or [])
    covered = [n for n in needs if n in declared or n in proven]
    active = sum(not _is_finished(p) for p in work)
    reasons: List[str] = []

    if needs:
        skill = SKILL_POINTS * len(covered) / len(needs)
        if covered:
            reasons.append(f"Covers {len(covered)} of {len(needs)} needs: {', '.join(label(n) for n in covered)}")
        else:
            reasons.append("None of the project's needs are on their profile yet")
        if done := [n for n in needs if n in proven]:
            reasons.append(f"Has an approved BriefReady project with: {', '.join(label(n) for n in done)}")
    else:
        skill = SKILL_POINTS / 2
        reasons.append("The project does not say enough yet to compare skills")

    if budget is None or freelancer.min_budget is None:
        money = BUDGET_POINTS / 2
        reasons.append("Budget fit is not known yet")
    elif budget >= freelancer.min_budget:
        money = BUDGET_POINTS
        reasons.append("Your budget meets their minimum")
    else:
        money = BUDGET_POINTS / 2 if budget >= 0.8 * freelancer.min_budget else 0
        reasons.append("Your budget is below their minimum")

    load = max(0, WORKLOAD_POINTS - 5 * active)
    reasons.append("No active project right now" if not active else f"{active} active project{'s' if active > 1 else ''}")
    return {"score": round(skill + money + load), "reasons": reasons, "active": active}


def rank(db: Session, project: Project, only: Optional[int] = None) -> List[Dict[str, Any]]:
    """Every freelancer who can be asked, best first."""
    said_no = {r.freelancer_id for r in project.match_requests if r.status == DECLINED}
    query = db.query(User).filter(User.is_active.is_(True), User.role != "client")
    if only is not None:
        query = query.filter(User.id == only)
    people = [u for u in query.all() if only is not None or (u.is_available and u.id not in said_no)]
    people = [u for u in people if u.id != project.client_id]
    work: Dict[int, List[Project]] = {u.id: [] for u in people}
    for row in db.query(Project).filter(Project.freelancer_id.in_(work)).all():
        work[row.freelancer_id].append(row)
    needs_of = {p.id: project_needs(p) for rows in work.values() for p in rows if p.status == "approved"}
    needs, budget = project_needs(project), project_facts(project).get("client_budget")
    found = [
        {"freelancer_id": u.id, "name": u.full_name, "organization": u.organization, "role": u.role,
         **_score(u, needs, budget, work[u.id], needs_of)}
        for u in people
    ]
    return sorted(found, key=lambda m: (-m["score"], m["active"], m["freelancer_id"]))


# --- Client side ---


def _require_open(project: Project, user: User) -> None:
    if project.client_id != user.id:
        raise PermissionDeniedError("Only the client can choose a freelancer.")
    if project.freelancer_id:
        raise BriefReadyException("A freelancer is already working on this project.", 409)


def pending_request(project: Project) -> Optional[MatchRequest]:
    return next((r for r in project.match_requests if r.status == PENDING), None)


def client_view(db: Session, project: Project, user: User) -> Dict[str, Any]:
    """The best matches and what happened to earlier requests."""
    if project.client_id != user.id:
        raise PermissionDeniedError("Only the client can choose a freelancer.")
    return {
        "project_title": project.title,
        "client_token": project.discovery_session.share_token if project.discovery_session else None,
        "needs": [label(n) for n in project_needs(project)],
        "answers_used": bool(project_facts(project)),
        "freelancer_name": project.freelancer.full_name if project.freelancer else None,
        "matches": [] if project.freelancer_id else rank(db, project)[:TOP],
        "requests": [
            {"id": r.id, "freelancer_id": r.freelancer_id, "freelancer_name": r.freelancer.full_name,
             "status": r.status, "decline_reason": r.decline_reason, "at": r.responded_at or r.created_at}
            for r in sorted(project.match_requests, key=lambda r: -r.id)
        ],
    }


def send_request(
    db: Session, project: Project, user: User, freelancer_id: int, message: Optional[str] = None
) -> MatchRequest:
    """Ask one freelancer. Nobody is linked until they accept."""
    _require_open(project, user)
    waiting = pending_request(project)
    if waiting:
        raise BriefReadyException(
            f"You already asked {waiting.freelancer.full_name}. Wait for the answer or cancel that request first.", 409
        )
    found = rank(db, project, only=freelancer_id)
    if not found:
        raise BriefReadyException("Selected freelancer account was not found.", 404)
    if not db.get(User, freelancer_id).is_available:
        raise BriefReadyException("This freelancer is not taking new projects right now.", 409)
    request = MatchRequest(
        project_id=project.id, freelancer_id=freelancer_id, status=PENDING, score=found[0]["score"],
        reasons=found[0]["reasons"], message=(message or "").strip() or None,
    )
    db.add(request)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise BriefReadyException("You already asked a freelancer. Reload the page.", 409) from None
    db.refresh(project)
    return request


def close_request(db: Session, request: MatchRequest, status: str, **values: Any) -> bool:
    """Conditional update, so an answer and a cancellation at the same moment cannot both count."""
    return bool(
        db.query(MatchRequest)
        .filter(MatchRequest.id == request.id, MatchRequest.status == PENDING)
        .update({"status": status, "responded_at": utc_now(), **values}, synchronize_session=False)
    )


def cancel_request(db: Session, project: Project, user: User, request_id: int) -> None:
    if project.client_id != user.id:
        raise PermissionDeniedError("Only the client can cancel this request.")
    request = next((r for r in project.match_requests if r.id == request_id), None)
    if request is None:
        raise ResourceNotFoundError("Match request", request_id)
    closed = close_request(db, request, CANCELLED)
    db.commit()
    if not closed:
        raise BriefReadyException("This request was already answered. Reload the page.", 409)


# --- Freelancer side ---


def inbox(db: Session, user: User) -> List[Dict[str, Any]]:
    """Open requests, with enough to decide. Contact details follow after accepting."""
    rows = (
        db.query(MatchRequest)
        .filter(MatchRequest.freelancer_id == user.id, MatchRequest.status == PENDING)
        .order_by(MatchRequest.id.desc())
        .all()
    )
    result = []
    for r in rows:
        facts = project_facts(r.project)
        result.append({
            "id": r.id, "project_title": r.project.title, "client_name": r.project.client_name,
            "summary": r.project.summary, "message": r.message, "score": r.score,
            "needs": [label(n) for n in project_needs(r.project)],
            "budget": facts.get("client_budget"), "deadline": facts.get("deadline"), "at": r.created_at,
        })
    return result


def _own_request(db: Session, user: User, request_id: int) -> MatchRequest:
    request = db.get(MatchRequest, request_id)
    if request is None or request.freelancer_id != user.id:
        raise ResourceNotFoundError("Match request", request_id)
    return request


def accept(db: Session, user: User, request_id: int) -> Project:
    """Link the freelancer. The request and the project change together or not at all."""
    request = _own_request(db, user, request_id)
    if user.role == "client":
        raise PermissionDeniedError("Sign in with a freelancer account to accept this project.")
    project = request.project
    if not close_request(db, request, ACCEPTED):
        db.rollback()
        raise BriefReadyException("This request is not open any more.", 409)
    taken = (
        db.query(Project)
        .filter(Project.id == project.id, Project.freelancer_id.is_(None))
        .update({"freelancer_id": user.id, "invite_token": None}, synchronize_session=False)
    )
    if not taken:
        db.rollback()
        raise BriefReadyException("Another freelancer already works on this project.", 409)
    db.commit()
    db.refresh(project)
    return project


def decline(db: Session, user: User, request_id: int, reason: Optional[str] = None) -> None:
    request = _own_request(db, user, request_id)
    closed = close_request(db, request, DECLINED, decline_reason=(reason or "").strip() or None)
    db.commit()
    if not closed:
        raise BriefReadyException("This request is not open any more.", 409)
