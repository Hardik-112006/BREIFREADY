"""Tests for Question creation, Brief versioning, and Approval workflow."""

from fastapi.testclient import TestClient


def test_question_brief_versioning_and_approval_workflow(
    client: TestClient, auth_headers: dict[str, str]
) -> None:
    project_id = client.post(
        "/api/v1/projects",
        json={"title": "Analytics Hub", "client_name": "DataCo"},
        headers=auth_headers,
    ).json()["id"]

    q_res = client.post(
        f"/api/v1/projects/{project_id}/questions",
        json={
            "question_text": "What is the expected daily active user count?",
            "rationale": "Needed for database sizing.",
            "rank_order": 1,
        },
        headers=auth_headers,
    )
    assert q_res.status_code == 201
    assert q_res.json()["rank_order"] == 1

    b1 = client.post(
        f"/api/v1/projects/{project_id}/briefs",
        json={
            "title": "Analytics Hub Brief",
            "content_markdown": "# Scope\n- Initial dashboard",
            "mutual_understanding_score": 78.5,
        },
        headers=auth_headers,
    )
    assert b1.status_code == 201
    assert b1.json()["version_number"] == 1

    b2 = client.post(
        f"/api/v1/projects/{project_id}/briefs",
        json={
            "title": "Analytics Hub Brief v2",
            "content_markdown": "# Scope\n- Dashboard + CSV export",
            "mutual_understanding_score": 91.0,
        },
        headers=auth_headers,
    )
    assert b2.status_code == 201
    brief_v2_id = b2.json()["id"]
    assert b2.json()["version_number"] == 2

    approval = client.post(
        f"/api/v1/projects/{project_id}/approvals",
        json={
            "brief_version_id": brief_v2_id,
            "approver_name": "DataCo VP",
            "approver_role": "client",
            "decision": "approved",
            "comments": "Looks accurate and complete.",
        },
        headers=auth_headers,
    )
    assert approval.status_code == 201
    assert approval.json()["decision"] == "approved"

    project_after = client.get(f"/api/v1/projects/{project_id}", headers=auth_headers).json()
    assert project_after["status"] == "approved"
