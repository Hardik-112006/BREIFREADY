"""Tests for adaptive MCQ generation, requirement promotion, and brief lock persistence."""

import json
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.models.brief import BriefVersion
from app.models.discovery import DiscoverySession
from app.models.project import Project
from app.models.requirement import Evidence, Question, Requirement
from app.models.user import User
from app.services import adaptive_questions, analysis as analysis_svc


def _register(client: TestClient, email: str, role: str, name: str) -> dict[str, str]:
    res = client.post(
        "/api/v1/auth/register",
        json={"email": email, "full_name": name, "password": "Password123!", "role": role},
    )
    assert res.status_code in (200, 201), res.text
    token = res.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def test_unclear_requirement_promoted_only_on_clear_answer(db_session: Session) -> None:
    """Test A & F: vague design requirement moves to confirmed only with specific answer."""
    owner = User(email="f1@briefready.dev", full_name="Freelancer", hashed_password="x", role="freelancer")
    db_session.add(owner)
    db_session.commit()
    db_session.refresh(owner)

    project = Project(
        owner_id=owner.id,
        freelancer_id=owner.id,
        title="Brand Website",
        client_name="Acme",
        summary="I want a modern, clean and professional design.",
    )
    db_session.add(project)
    db_session.commit()
    db_session.refresh(project)

    req = Requirement(
        project_id=project.id,
        title="Visual design direction",
        description="I want a modern, clean and professional design.",
        category="unclear",
        status="open",
    )
    db_session.add(req)
    db_session.commit()
    db_session.refresh(req)

    q = Question(
        project_id=project.id,
        requirement_id=req.id,
        question_text="What visual design style and colour palette should we use?",
        rank_order=1,
        status="unanswered",
    )
    db_session.add(q)
    db_session.commit()
    db_session.refresh(q)

    # Vague answer keeps requirement unclear
    q.answer_text = "Not sure yet, maybe something nice"
    analysis_svc.sync_requirement_from_answer(db_session, project, q)
    db_session.refresh(req)
    assert req.category == "unclear"

    # Specific answer promotes requirement to confirmed and attaches evidence without duplicating
    q.answer_text = "Minimalistic design with white, black and light grey colours, consistent typography and subtle animations."
    analysis_svc.sync_requirement_from_answer(db_session, project, q)
    db_session.refresh(req)
    assert req.category == "confirmed"
    reqs = db_session.query(Requirement).filter(Requirement.project_id == project.id).all()
    assert len(reqs) == 1
    evidences = db_session.query(Evidence).filter(Evidence.requirement_id == req.id).all()
    assert any("Minimalistic design" in ev.quote_text for ev in evidences)


def test_adaptive_10_questions_and_project_relevance(db_session: Session) -> None:
    """Test D & E: adaptive generator produces <= 10 non-duplicate, project-relevant MCQs."""
    owner = User(email="f2@briefready.dev", full_name="Freelancer", hashed_password="x", role="freelancer")
    db_session.add(owner)
    db_session.commit()
    db_session.refresh(owner)

    def make_project(title: str, summary: str) -> Project:
        p = Project(owner_id=owner.id, freelancer_id=owner.id, title=title, client_name="Client", summary=summary)
        db_session.add(p)
        db_session.commit()
        db_session.refresh(p)
        return p

    ecom = make_project("Clothing E-commerce", "Online clothing store with cart, UPI payment, shipping and order tracking.")
    portfolio = make_project("Photographer Portfolio", "Simple personal photography showcase gallery with contact form.")
    hospital = make_project("Hospital Management System", "Patient records, doctor appointments, billing, and lab reports.")

    ecom_res = adaptive_questions.generate_adaptive_batch(db_session, ecom, target_count=10)
    port_res = adaptive_questions.generate_adaptive_batch(db_session, portfolio, target_count=10)
    hosp_res = adaptive_questions.generate_adaptive_batch(db_session, hospital, target_count=10)

    ecom_batch = ecom_res["items"]
    port_batch = port_res["items"]
    hosp_batch = hosp_res["items"]

    assert len(ecom_batch) == 10
    assert len({item.bank_question_id for item in ecom_batch}) == 10
    assert all(len(json.loads(item.options or "[]")) > 0 for item in ecom_batch)

    ecom_ids = {item.bank_question_id for item in ecom_batch}
    port_ids = {item.bank_question_id for item in port_batch}
    hosp_ids = {item.bank_question_id for item in hosp_batch}
    assert ecom_ids != port_ids
    assert ecom_ids != hosp_ids


def test_conditional_ask_if_branching_in_portal(client: TestClient, db_session: Session) -> None:
    """Test B & C: answering 'No' hides payment questions; answering 'Yes' reveals them."""
    freelancer_headers = _register(client, "free_branch@briefready.dev", "freelancer", "Free Branch")
    client_headers = _register(client, "cli_branch@briefready.dev", "client", "Cli Branch")

    f_user = db_session.query(User).filter(User.email == "free_branch@briefready.dev").one()
    c_user = db_session.query(User).filter(User.email == "cli_branch@briefready.dev").one()

    project = Project(
        owner_id=c_user.id,
        client_id=c_user.id,
        freelancer_id=f_user.id,
        title="Clothing Store",
        client_name="Cli Branch",
        summary="Sell clothes online with optional payments.",
    )
    db_session.add(project)
    db_session.commit()
    db_session.refresh(project)
    session = DiscoverySession(project_id=project.id, share_token="test-branch-token", status="completed")
    db_session.add(session)
    db_session.commit()
    db_session.refresh(session)

    # Bank S02Q01: Does everyone see the same site, or do users sign in? (a=Public, b=Customers sign in)
    # Bank S02Q02: ask_if {"q": "S02Q01", "in": ["b", "c", "d", "other"]} -> Who should be able to sign in?
    q_parent = Question(
        project_id=project.id,
        bank_question_id="S02Q01",
        question_text="Does everyone see the same site, or do users sign in?",
        options=json.dumps([{"key": "a", "label": "No login needed"}, {"key": "b", "label": "Customers sign in"}]),
        rank_order=1,
        status="unanswered",
    )
    q_child = Question(
        project_id=project.id,
        bank_question_id="S02Q02",
        question_text="Who should be able to sign in?",
        options=json.dumps([{"key": "a", "label": "Customers"}, {"key": "b", "label": "Staff"}]),
        multi_select=True,
        rank_order=2,
        status="unanswered",
    )
    db_session.add_all([q_parent, q_child])
    db_session.commit()
    db_session.refresh(q_parent)
    db_session.refresh(q_child)

    # Mark followups sent by freelancer
    res_send = client.post(f"/api/projects/{project.id}/followups/send", headers=freelancer_headers)
    assert res_send.status_code == 200, res_send.text

    # Before answering parent, child sign-in question is hidden
    portal_res = client.get(f"/api/public/portal/{session.share_token}", headers=client_headers)
    assert portal_res.status_code == 200
    ids = [q["id"] for q in portal_res.json()["followups"]]
    assert q_parent.id in ids and q_child.id not in ids

    # Answer "No login needed" (key a) -> child remains hidden
    ans_no = client.put(
        f"/api/public/portal/{session.share_token}/followups/question/{q_parent.id}",
        headers=client_headers,
        json={"answer": "No login needed", "selected_options": ["a"]},
    )
    assert ans_no.status_code == 200
    ids_no = [q["id"] for q in ans_no.json()["followups"]]
    assert q_child.id not in ids_no

    # Answer "Customers sign in" (key b) -> child sign-in question appears
    ans_yes = client.put(
        f"/api/public/portal/{session.share_token}/followups/question/{q_parent.id}",
        headers=client_headers,
        json={"answer": "Customers sign in", "selected_options": ["b"]},
    )
    assert ans_yes.status_code == 200
    ids_yes = [q["id"] for q in ans_yes.json()["followups"]]
    assert q_child.id in ids_yes


def test_brief_lock_persists_and_blocks_edits(client: TestClient, db_session: Session) -> None:
    """Test G: lock button persists, blocks edits with 409, and cannot unlock approved briefs."""
    freelancer_headers = _register(client, "free_lock@briefready.dev", "freelancer", "Free Lock")
    f_user = db_session.query(User).filter(User.email == "free_lock@briefready.dev").one()

    project = Project(
        owner_id=f_user.id,
        freelancer_id=f_user.id,
        title="Locked Brief Test",
        client_name="Acme",
        summary="Build a web portal.",
    )
    db_session.add(project)
    db_session.commit()
    db_session.refresh(project)

    brief = BriefVersion(
        project_id=project.id,
        version_number=1,
        title="v1",
        content_markdown="Initial brief",
        status="draft",
        is_locked=False,
    )
    db_session.add(brief)
    db_session.commit()
    db_session.refresh(brief)

    # Lock draft brief
    lock_res = client.post(f"/api/brief/{brief.id}/lock", headers=freelancer_headers)
    assert lock_res.status_code == 200
    assert lock_res.json()["is_locked"] is True

    # Editing locked brief returns 409
    edit_res = client.patch(
        f"/api/v1/projects/{project.id}/briefs/{brief.id}",
        headers=freelancer_headers,
        json={"content_markdown": "Tampered"},
    )
    assert edit_res.status_code == 409

    # Unlock draft brief works and allows editing again
    unlock_res = client.post(f"/api/brief/{brief.id}/unlock", headers=freelancer_headers)
    assert unlock_res.status_code == 200
    assert unlock_res.json()["is_locked"] is False

    edit_ok = client.patch(
        f"/api/v1/projects/{project.id}/briefs/{brief.id}",
        headers=freelancer_headers,
        json={"content_markdown": "Updated brief"},
    )
    assert edit_ok.status_code == 200

    # Approved brief cannot be unlocked
    brief.status = "approved"
    brief.is_locked = True
    db_session.commit()

    unlock_approved = client.post(f"/api/brief/{brief.id}/unlock", headers=freelancer_headers)
    assert unlock_approved.status_code == 409
