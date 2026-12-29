"""Database model consistency, route registration, and relationship tests."""

from sqlalchemy.orm import Session

from app.main import app as fastapi_app
from app.models import (
    ApprovalRecord,
    ApprovedScope,
    BriefVersion,
    ClientResponse,
    Evidence,
    FeasibilityAssessment,
    Project,
    ProjectRequest,
    Question,
    Requirement,
    Scenario,
    ScopeChange,
    User,
)
from database.seed import seed_database


def test_all_13_tables_and_routes_registered(db_session: Session) -> None:
    seed_database(db_session)
    assert db_session.query(User).count() == 1
    assert db_session.query(Project).count() == 1
    assert db_session.query(ProjectRequest).count() == 1
    assert db_session.query(Requirement).count() == 3
    assert db_session.query(Evidence).count() == 2
    assert db_session.query(Question).count() == 1
    assert db_session.query(Scenario).count() == 1
    assert db_session.query(FeasibilityAssessment).count() == 1
    assert db_session.query(ApprovedScope).count() == 1
    assert db_session.query(ScopeChange).count() == 1
    assert db_session.query(BriefVersion).count() == 1
    assert db_session.query(ClientResponse).count() == 1
    assert db_session.query(ApprovalRecord).count() == 1

    paths = set(fastapi_app.openapi()["paths"].keys())
    for expected in (
        "/health",
        "/api/auth/register",
        "/api/users/me",
        "/api/projects",
        "/api/requests",
        "/api/requirements",
        "/api/evidence",
        "/api/questions",
        "/api/scenarios",
        "/api/feasibility",
        "/api/scope/approved",
        "/api/briefs",
        "/api/approvals",
        "/api/workflow/run",
    ):
        assert expected in paths
