"""Follow-up limit, older projects and reset links."""

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.models.brief import BriefVersion
from app.models.discovery import DiscoverySession
from app.models.project import Project
from app.models.requirement import Scenario
from app.models.user import User
from app.services import analysis, collaboration


def _project(db: Session, email: str, completed: bool) -> Project:
    owner = User(email=email, full_name="F", hashed_password="x", role="freelancer")
    db.add(owner)
    db.flush()
    project = Project(owner_id=owner.id, freelancer_id=owner.id, title="Clothing shop", client_name="C",
                      summary="Online clothing store with cart, UPI payment and delivery.")
    db.add(project)
    db.flush()
    db.add(DiscoverySession(project_id=project.id, status="completed" if completed else "in_progress"))
    db.commit()
    return project


def test_completed_questionnaire_counts_as_the_first_round(db_session: Session) -> None:
    project = _project(db_session, "limit1@briefready.dev", completed=True)
    for _ in range(3):  # repeated clicks and answers never go past the limit
        out = analysis.generate_questions(db_session, project, None)
        for question in out["items"]:
            question.answer_text, question.origin = "Yes, by email", "manual"
        db_session.commit()
        db_session.refresh(project)
        assert len(project.questions) == 3
    assert out["source"] == "limit_reached"
    checklist = collaboration.stage_gates(project)["step1_checklist"]
    assert checklist["round1_completed"] and checklist["round2_completed"]


def test_edge_cases_using_every_place_do_not_block_the_project(db_session: Session) -> None:
    project = _project(db_session, "limit2@briefready.dev", completed=True)
    db_session.add_all(Scenario(project_id=project.id, title=f"S{i}", scenario_prompt="What if?") for i in range(3))
    db_session.commit()
    assert analysis.generate_questions(db_session, project, None)["items"] == []
    assert not collaboration.stage_gates(project)["step1_checklist"]["round2_completed"]
    for scenario in project.scenarios:
        scenario.client_decision = "Keep it"
    db_session.commit()
    assert collaboration.stage_gates(project)["step1_checklist"]["round2_completed"]


def test_older_project_with_a_brief_is_not_locked(db_session: Session) -> None:
    project = _project(db_session, "limit3@briefready.dev", completed=True)
    assert not collaboration.stage_gates(project)["stage2_unlocked"]
    db_session.add(BriefVersion(project_id=project.id, version_number=1, title="Brief", content_markdown="x"))
    db_session.commit()
    db_session.refresh(project)
    assert collaboration.stage_gates(project)["stage2_unlocked"]


def test_reset_link_uses_the_live_site() -> None:
    live = Settings(_env_file=None, FRONTEND_URL="", VERCEL_PROJECT_PRODUCTION_URL="shop.example.com")
    assert live.public_site_url == "https://shop.example.com"
    assert Settings(_env_file=None, FRONTEND_URL="http://a.test/").public_site_url == "http://a.test"
