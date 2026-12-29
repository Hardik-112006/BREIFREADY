"""Tests for /api/* resource routers, middleware headers, and Gemini service interface."""

from fastapi.testclient import TestClient
from pydantic import BaseModel
import pytest

from services.gemini_service import GeminiError, GeminiService


def test_api_routers_end_to_end_crud(client: TestClient) -> None:
    reg = client.post(
        "/api/auth/register",
        json={
            "email": "apiuser@briefready.dev",
            "full_name": "API Tester",
            "password": "StrongPassword123!",
            "role": "developer",
        },
    )
    assert reg.status_code == 201
    assert "X-Request-ID" in reg.headers
    assert "X-Process-Time-Ms" in reg.headers
    headers = {"Authorization": f"Bearer {reg.json()['access_token']}"}

    me = client.get("/api/users/me", headers=headers)
    assert me.status_code == 200
    assert me.json()["email"] == "apiuser@briefready.dev"

    proj = client.post(
        "/api/projects",
        json={"title": "CRM Sync", "client_name": "Beta Inc"},
        headers=headers,
    )
    assert proj.status_code == 201
    pid = proj.json()["id"]

    req = client.post(
        f"/api/requests?project_id={pid}",
        json={"source_type": "email", "raw_content": "Need a fast CRM sync ASAP."},
        headers=headers,
    )
    assert req.status_code == 201

    requirement = client.post(
        f"/api/requirements?project_id={pid}",
        json={"title": "Two-way CRM sync", "category": "confirmed"},
        headers=headers,
    )
    assert requirement.status_code == 201
    rid = requirement.json()["id"]

    evidence = client.post(
        f"/api/evidence?project_id={pid}",
        json={"requirement_id": rid, "quote_text": "Need a fast CRM sync ASAP."},
        headers=headers,
    )
    assert evidence.status_code == 201
    assert "fast" in evidence.json()["vague_terms"]

    question = client.post(
        f"/api/questions?project_id={pid}",
        json={"question_text": "Which CRM provider is primary?", "rank_order": 1},
        headers=headers,
    )
    assert question.status_code == 201

    scenario = client.post(
        f"/api/scenarios?project_id={pid}",
        json={
            "title": "Sync Conflict",
            "scenario_prompt": "What happens if both CRMs update the same contact?",
            "risk_level": "high",
        },
        headers=headers,
    )
    assert scenario.status_code == 201

    feasibility = client.post(
        f"/api/feasibility?project_id={pid}",
        json={"client_budget": 10000, "estimated_budget": 12000, "feasibility_score": 82.0},
        headers=headers,
    )
    assert feasibility.status_code == 201

    scope_item = client.post(
        f"/api/scope/approved?project_id={pid}",
        json={"scope_title": "Contacts Sync MVP"},
        headers=headers,
    )
    assert scope_item.status_code == 201

    brief = client.post(
        f"/api/briefs?project_id={pid}",
        json={
            "title": "CRM Sync Brief",
            "content_markdown": "# CRM Sync\n- Contacts MVP",
            "mutual_understanding_score": 90.0,
        },
        headers=headers,
    )
    assert brief.status_code == 201
    bid = brief.json()["id"]

    approval = client.post(
        f"/api/approvals?project_id={pid}",
        json={
            "brief_version_id": bid,
            "approver_name": "Beta PM",
            "approver_role": "client",
            "decision": "approved",
        },
        headers=headers,
    )
    assert approval.status_code == 201
    assert approval.json()["decision"] == "approved"


def test_gemini_service_without_key_reports_and_refuses() -> None:
    service = GeminiService(api_key="")
    assert service.status_report()["configured"] is False
    with pytest.raises(GeminiError):
        service.generate_json("hello", BaseModel)
