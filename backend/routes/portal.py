"""Client page, sharing between client and freelancer, PDF and plan. Mounted under /api and /api/v1."""

from typing import Any, Dict, Optional
from urllib.parse import quote

from fastapi import APIRouter, Depends, Response, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, get_optional_user, get_owned_project
from app.core.exceptions import BriefReadyException, ResourceNotFoundError
from app.db.session import get_db
from app.models.brief import BriefVersion
from app.models.discovery import DiscoverySession
from app.models.project import Project
from app.models.user import User
from app.schemas.portal import (
    ChangeDecisionIn,
    ChangeRequestIn,
    ClientDecisionIn,
    DeliveryIn,
    FollowupAnswerIn,
    FollowupSubmitIn,
    PhaseStatusIn,
    ProjectCard,
    ProjectSubmitIn,
    TaskStatusIn,
)
from app.services import collaboration as collab
from app.services import plan as plans
from app.services.discovery import service as discovery
from app.services.gemini_service import GeminiService, get_gemini_service
from app.services.pdf import brief_pdf

router = APIRouter(tags=["Client and freelancer"])


def _pdf_response(brief: BriefVersion) -> Response:
    name = f"{brief.title} v{brief.version_number}.pdf"
    return Response(
        brief_pdf(brief), media_type="application/pdf",
        headers={"Content-Disposition": f"attachment; filename=\"brief-v{brief.version_number}.pdf\"; filename*=UTF-8''{quote(name, safe='')}"},
    )


# --- Client page: the token opens it. Changes need the linked account once there is one. ---


def shared_session(token: str, db: Session = Depends(get_db)) -> DiscoverySession:
    return discovery.get_shared_session(db, token)


@router.get("/public/portal/{token}")
def get_portal(
    session: DiscoverySession = Depends(shared_session), user: Optional[User] = Depends(get_optional_user)
) -> Dict[str, Any]:
    """Follow-up questions, the shared brief and what the client has to do next."""
    return collab.portal_state(session, user)


@router.put("/public/portal/{token}/followups/{kind}/{item_id}")
def answer_followup(
    kind: str, item_id: int, payload: FollowupAnswerIn, session: DiscoverySession = Depends(shared_session),
    db: Session = Depends(get_db), user: Optional[User] = Depends(get_optional_user),
) -> Dict[str, Any]:
    """Client answers a follow-up (`kind` = question) or an edge case (`kind` = scenario)."""
    if kind not in ("question", "scenario"):
        raise ResourceNotFoundError("Follow-up", kind)
    collab.require_client_writer(session, user)
    collab.answer_followup(
        db,
        session,
        kind,
        item_id,
        payload.answer,
        selected_options=payload.selected_options,
        comment=payload.comment,
    )
    return collab.portal_state(session, user)


@router.post("/public/portal/{token}/followups/submit")
def submit_followups(
    payload: FollowupSubmitIn,
    session: DiscoverySession = Depends(shared_session),
    db: Session = Depends(get_db),
    user: Optional[User] = Depends(get_optional_user),
) -> Dict[str, Any]:
    """Client submits follow-up answers and optional comments."""
    collab.require_client_writer(session, user)
    collab.submit_followups(db, session, user, payload.comments)
    return collab.portal_state(session, user)


@router.post("/public/portal/{token}/brief/{brief_id}/decision")
def decide_brief(
    brief_id: int, payload: ClientDecisionIn, session: DiscoverySession = Depends(shared_session),
    db: Session = Depends(get_db), user: Optional[User] = Depends(get_optional_user),
) -> Dict[str, Any]:
    """The client approves, asks for changes or rejects."""
    collab.require_client_writer(session, user)
    collab.decide_from_link(db, session, user, brief_id, payload.model_dump())
    return collab.portal_state(session, user)


@router.post("/public/portal/{token}/changes", status_code=status.HTTP_201_CREATED)
def request_change(
    payload: ChangeRequestIn, session: DiscoverySession = Depends(shared_session),
    db: Session = Depends(get_db), user: Optional[User] = Depends(get_optional_user),
) -> Dict[str, Any]:
    """The client asks for a change after the brief was approved."""
    collab.require_client_writer(session, user)
    collab.request_change(db, session, user, payload.description)
    return collab.portal_state(session, user)


@router.post("/public/portal/{token}/changes/{change_id}/decision")
def decide_change(
    change_id: int, payload: ChangeDecisionIn, session: DiscoverySession = Depends(shared_session),
    db: Session = Depends(get_db), user: Optional[User] = Depends(get_optional_user),
) -> Dict[str, Any]:
    """The client accepts or declines the freelancer's estimate for a change."""
    collab.require_client_writer(session, user)
    collab.decide_change(db, session, user, change_id, payload.model_dump())
    return collab.portal_state(session, user)


@router.get("/public/portal/{token}/brief/pdf")
def client_brief_pdf(session: DiscoverySession = Depends(shared_session)) -> Response:
    """The shared brief as a PDF."""
    brief = collab.shared_brief(session.project)
    if brief is None:
        raise BriefReadyException("No brief has been shared yet.", 404)
    return _pdf_response(brief)


@router.post("/public/portal/{token}/claim")
def claim(
    session: DiscoverySession = Depends(shared_session), db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> Dict[str, Any]:
    """Link the signed-in client account, so the project appears on their dashboard."""
    collab.claim_as_client(db, session, user)
    return collab.portal_state(session, user)


# --- Client shares a brief with a freelancer ---


@router.post("/projects/{project_id}/freelancer-invite")
def create_invite(
    project: Project = Depends(get_owned_project), db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> Dict[str, str]:
    """Single-use link that a freelancer opens to accept the project."""
    return {"invite_token": collab.create_invite(db, project, user)}


@router.post("/projects/{project_id}/step1/verify")
def verify_step1(
    project: Project = Depends(get_owned_project),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> Dict[str, Any]:
    """Freelancer verifies Step 1 (Requirement Analysis & 2 question rounds) to unlock Step 2."""
    collab.require_role(project, user, collab.FREELANCER, "Only the freelancer can verify Step 1.")
    updated = collab.verify_step1(db, project)
    return collab.project_card(updated, user)


@router.delete("/projects/{project_id}/freelancer-invite", status_code=status.HTTP_204_NO_CONTENT)
def cancel_invite(
    project: Project = Depends(get_owned_project), db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> None:
    """Turn the link off before anyone accepts it."""
    collab.cancel_invite(db, project, user)


@router.delete("/projects/{project_id}/freelancer", status_code=status.HTTP_204_NO_CONTENT)
def remove_freelancer(
    project: Project = Depends(get_owned_project), db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> None:
    """The client removes the freelancer, or the freelancer leaves."""
    collab.remove_freelancer(db, project, user)


@router.get("/invites/{token}")
def preview_invite(token: str, db: Session = Depends(get_db)) -> Dict[str, Any]:
    """*Public.* What the freelancer sees before accepting."""
    project = collab.get_invite(db, token)
    return {"project_title": project.title, "client_name": project.client_name, "summary": project.summary}


@router.post("/invites/{token}/accept")
def accept_invite(
    token: str, db: Session = Depends(get_db), user: User = Depends(get_current_user)
) -> Dict[str, int]:
    """Join the project as its freelancer."""
    return {"project_id": collab.accept_invite(db, token, user).id}


# --- Freelancer workspace ---


def _freelancer_project(
    project: Project = Depends(get_owned_project), user: User = Depends(get_current_user)
) -> Project:
    collab.require_role(project, user, collab.FREELANCER, "This action is only for the freelancer.")
    return project


@router.post("/projects/{project_id}/followups/send")
def send_followups(project: Project = Depends(_freelancer_project), db: Session = Depends(get_db)) -> Dict[str, Any]:
    """Put the follow-up questions and edge cases on the client page."""
    return collab.send_followups(db, project)


def workspace_brief(
    brief_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)
) -> BriefVersion:
    brief = db.get(BriefVersion, brief_id)
    if brief is None:
        raise ResourceNotFoundError("BriefVersion", brief_id)
    get_owned_project(brief.project_id, db, user)
    return brief


@router.post("/brief/{brief_id}/send")
def send_brief(
    brief: BriefVersion = Depends(workspace_brief),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> Dict[str, Any]:
    """Lock this version and ask the client to decide."""
    collab.require_role(brief.project, user, collab.FREELANCER, "Only the freelancer can send the brief.")
    return collab.send_brief(db, brief)


@router.post("/brief/{brief_id}/lock")
def lock_brief(
    brief: BriefVersion = Depends(workspace_brief),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> Dict[str, Any]:
    """Lock a brief version against further edits."""
    collab.require_role(brief.project, user, collab.FREELANCER, "Only the freelancer can lock a brief.")
    brief.is_locked = True
    db.commit()
    return {"brief_id": brief.id, "is_locked": True, "status": brief.status}


@router.post("/brief/{brief_id}/unlock")
def unlock_brief(
    brief: BriefVersion = Depends(workspace_brief),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> Dict[str, Any]:
    """Unlock a draft brief version. Approved or sent briefs cannot be unlocked."""
    collab.require_role(brief.project, user, collab.FREELANCER, "Only the freelancer can unlock a brief.")
    if brief.status in ("approved", "sent"):
        raise BriefReadyException("Sent or approved briefs cannot be unlocked.", 409)
    brief.is_locked = False
    db.commit()
    return {"brief_id": brief.id, "is_locked": False, "status": brief.status}


@router.get("/brief/{brief_id}/pdf")
def workspace_brief_pdf(brief: BriefVersion = Depends(workspace_brief)) -> Response:
    """Any version as a PDF."""
    return _pdf_response(brief)


@router.get("/projects/{project_id}/plan")
def get_plan(project: Project = Depends(_freelancer_project)) -> Dict[str, Any]:
    """The stored development plan."""
    return plans.plan_view(project)


@router.post("/projects/{project_id}/plan")
def build_plan(
    project: Project = Depends(_freelancer_project), db: Session = Depends(get_db),
    gemini: GeminiService = Depends(get_gemini_service),
) -> Dict[str, Any]:
    """Build the plan from the approved scope. 409 until the client approves."""
    return plans.build_plan(db, project, gemini)


@router.patch("/projects/{project_id}/plan/phases/{key}")
def set_phase_status(
    key: str, payload: PhaseStatusIn, project: Project = Depends(_freelancer_project), db: Session = Depends(get_db),
) -> Dict[str, Any]:
    """Report progress on a phase. The client sees it on their page."""
    plans.set_phase_status(db, project, key, payload.status)
    return plans.plan_view(project)


@router.patch("/projects/{project_id}/plan/phases/{key}/tasks/{task_index}")
def set_task_status(
    key: str,
    task_index: int,
    payload: TaskStatusIn,
    project: Project = Depends(_freelancer_project),
    db: Session = Depends(get_db),
) -> Dict[str, Any]:
    """Toggle an individual task's completion status inside a Build Plan phase."""
    plans.set_task_status(db, project, key, task_index, payload.done)
    return plans.plan_view(project)


@router.post("/projects/{project_id}/submit", response_model=ProjectCard)
def submit_project(
    payload: ProjectSubmitIn,
    project: Project = Depends(get_owned_project),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> ProjectCard:
    """Client submits a project (optionally directly to a selected freelancer)."""
    return ProjectCard.model_validate(
        collab.submit_project(db, project, user, payload.freelancer_id)
    )


@router.post("/projects/{project_id}/scenarios/mark-tested", response_model=ProjectCard)
def mark_scenario_tested(
    project: Project = Depends(_freelancer_project),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> ProjectCard:
    """Record ScenarioStress execution for Stage 02."""
    return ProjectCard.model_validate(collab.mark_scenario_tested(db, project, user))


@router.post("/projects/{project_id}/build/complete", response_model=ProjectCard)
def complete_build(
    project: Project = Depends(_freelancer_project),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> ProjectCard:
    """Freelancer marks the build completed, revealing the client delivery box."""
    return ProjectCard.model_validate(collab.mark_build_completed(db, project, user))


@router.post("/projects/{project_id}/delivery", response_model=ProjectCard)
def deliver_project(
    payload: DeliveryIn,
    project: Project = Depends(_freelancer_project),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> ProjectCard:
    """Freelancer sends the finished website URL to the client."""
    return ProjectCard.model_validate(
        collab.send_delivery(db, project, user, str(payload.website_url))
    )
