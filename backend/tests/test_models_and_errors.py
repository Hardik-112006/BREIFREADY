"""Tests for API error handling and SQLAlchemy database relationships."""

from fastapi.testclient import TestClient
import pytest
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.security import hash_password
from app.models.brief import BriefVersion
from app.models.project import Project
from app.models.requirement import Evidence, Requirement
from app.models.user import User
from database.seed import seed_database


def test_api_error_handling_not_found_and_validation(
    client: TestClient, auth_headers: dict[str, str]
) -> None:
    not_found = client.get("/api/v1/projects/99999", headers=auth_headers)
    assert not_found.status_code == 404
    assert "not found" in not_found.json()["detail"].lower()

    invalid_payload = client.post(
        "/api/v1/projects",
        json={"title": "A", "client_name": "B"},
        headers=auth_headers,
    )
    assert invalid_payload.status_code == 422


def test_database_relationships_and_cascade_delete(db_session: Session) -> None:
    user = User(
        email="rel@briefready.dev",
        full_name="Relation Tester",
        hashed_password=hash_password("Secret123!"),
    )
    db_session.add(user)
    db_session.flush()

    project = Project(owner_id=user.id, title="Rel Project", client_name="Client X")
    db_session.add(project)
    db_session.flush()

    req = Requirement(project_id=project.id, title="OAuth2 Login", category="confirmed")
    db_session.add(req)
    db_session.flush()

    ev = Evidence(project_id=project.id, requirement_id=req.id, quote_text="Use OAuth2 login")
    db_session.add(ev)
    db_session.commit()

    db_session.refresh(project)
    assert len(project.requirements) == 1
    assert len(project.evidence_items) == 1
    assert project.requirements[0].evidence_items[0].quote_text == "Use OAuth2 login"

    db_session.delete(project)
    db_session.commit()
    assert db_session.query(Requirement).count() == 0
    assert db_session.query(Evidence).count() == 0


def test_seed_database_idempotent_and_unique_brief_version(db_session: Session) -> None:
    seed_database(db_session)
    seed_database(db_session)
    assert db_session.query(User).count() == 1
    assert db_session.query(Project).count() == 1
    assert db_session.query(Requirement).count() == 3
    assert db_session.query(BriefVersion).count() == 1

    project = db_session.query(Project).first()
    duplicate_brief = BriefVersion(
        project_id=project.id,
        version_number=1,
        title="Duplicate v1",
        content_markdown="# Dup",
    )
    db_session.add(duplicate_brief)
    with pytest.raises(IntegrityError):
        db_session.commit()
    db_session.rollback()
