"""Approval status change and client response tests."""

from fastapi.testclient import TestClient


def test_approval_updates_brief_and_project_status(
    client: TestClient, auth_headers: dict[str, str]
) -> None:
    pid = client.post(
        "/api/v1/projects",
        json={"title": "Approval Suite", "client_name": "Client A"},
        headers=auth_headers,
    ).json()["id"]

    brief_id = client.post(
        f"/api/v1/projects/{pid}/briefs",
        json={"title": "Final Brief", "content_markdown": "# Final", "mutual_understanding_score": 95.0},
        headers=auth_headers,
    ).json()["id"]

    changes_req = client.post(
        f"/api/v1/projects/{pid}/approvals",
        json={
            "brief_version_id": brief_id,
            "approver_name": "Client A",
            "approver_role": "client",
            "decision": "changes_requested",
        },
        headers=auth_headers,
    )
    assert changes_req.status_code == 201

    approved = client.post(
        f"/api/v1/projects/{pid}/approvals",
        json={
            "brief_version_id": brief_id,
            "approver_name": "Client A",
            "approver_role": "client",
            "decision": "approved",
        },
        headers=auth_headers,
    )
    assert approved.status_code == 201
    assert client.get(f"/api/v1/projects/{pid}", headers=auth_headers).json()["status"] == "approved"
