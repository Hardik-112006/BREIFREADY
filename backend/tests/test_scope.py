"""ScopeGuard approved scope and scope-change CRUD tests."""

from fastapi.testclient import TestClient


def test_scope_baseline_and_change_tracking(
    client: TestClient, auth_headers: dict[str, str]
) -> None:
    pid = client.post(
        "/api/v1/projects",
        json={"title": "Scope Suite", "client_name": "Client Sc"},
        headers=auth_headers,
    ).json()["id"]

    # Stage 04 ScopeGuard is locked until the brief is approved
    locked = client.post(
        f"/api/v1/projects/{pid}/scope/approved",
        json={"scope_title": "Core Auth & Dashboard", "baseline_hours": 100.0},
        headers=auth_headers,
    )
    assert locked.status_code == 409

    brief_id = client.post(
        f"/api/v1/projects/{pid}/briefs",
        json={"title": "Brief v1", "content_markdown": "# Scope\n- Core Auth", "mutual_understanding_score": 90.0},
        headers=auth_headers,
    ).json()["id"]
    client.post(
        f"/api/v1/projects/{pid}/approvals",
        json={
            "brief_version_id": brief_id,
            "approver_name": "Client Sc",
            "approver_role": "client",
            "decision": "approved",
        },
        headers=auth_headers,
    )

    baseline = client.post(
        f"/api/v1/projects/{pid}/scope/approved",
        json={"scope_title": "Core Auth & Dashboard", "baseline_hours": 100.0},
        headers=auth_headers,
    )
    assert baseline.status_code == 201
    scope_id = baseline.json()["id"]

    change = client.post(
        f"/api/v1/projects/{pid}/scope/changes",
        json={
            "scope_id": scope_id,
            "change_title": "Add SSO",
            "impact_hours": 16.0,
            "impact_cost": 1600.0,
            "impact_timeline_days": 3,
        },
        headers=auth_headers,
    )
    assert change.status_code == 201
    cid = change.json()["id"]

    approved = client.patch(
        f"/api/v1/projects/{pid}/scope/changes/{cid}",
        json={"status": "approved"},
        headers=auth_headers,
    )
    assert approved.status_code == 200
    assert approved.json()["status"] == "approved"
