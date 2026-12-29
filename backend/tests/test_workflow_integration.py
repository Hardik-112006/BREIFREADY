"""Integration tests for seven-agent orchestrator wiring and project-level data isolation."""

from fastapi.testclient import TestClient


def _register_and_get_headers(client: TestClient, email: str) -> dict[str, str]:
    res = client.post(
        "/api/v1/auth/register",
        json={
            "email": email,
            "full_name": "Integration User",
            "password": "StrongPassword123!",
            "role": "developer",
        },
    )
    assert res.status_code == 201
    return {"Authorization": f"Bearer {res.json()['access_token']}"}


def test_orchestrator_seven_agent_placeholder_pipeline(client: TestClient) -> None:
    headers = _register_and_get_headers(client, "owner@briefready.dev")
    proj = client.post(
        "/api/v1/projects",
        json={"title": "Pipeline Project", "client_name": "Acme"},
        headers=headers,
    )
    assert proj.status_code == 201
    pid = proj.json()["id"]

    client.post(
        f"/api/v1/projects/{pid}/requests",
        json={"source_type": "email", "raw_content": "Build an analytics dashboard."},
        headers=headers,
    )

    v1_run = client.post(f"/api/v1/projects/{pid}/workflow/run", headers=headers)
    assert v1_run.status_code == 200
    v1_data = v1_run.json()
    assert v1_data["status"] == "placeholder"
    assert v1_data["summary"]["ai_implemented"] is False
    assert len(v1_data["executed_agents"]) == 6

    api_run = client.post(f"/api/workflow/run?project_id={pid}", headers=headers)
    assert api_run.status_code == 200
    assert api_run.json()["ai_implemented"] is False


def test_project_data_isolation_across_users(client: TestClient) -> None:
    owner_headers = _register_and_get_headers(client, "user_a@briefready.dev")
    other_headers = _register_and_get_headers(client, "user_b@briefready.dev")

    proj = client.post(
        "/api/v1/projects",
        json={"title": "Private Project", "client_name": "SecretCo"},
        headers=owner_headers,
    )
    pid = proj.json()["id"]

    assert client.get(f"/api/v1/projects/{pid}", headers=other_headers).status_code == 403
    assert client.get(f"/api/requirements?project_id={pid}", headers=other_headers).status_code == 403
    assert client.get(f"/api/briefs?project_id={pid}", headers=other_headers).status_code == 403
    assert client.post(f"/api/workflow/run?project_id={pid}", headers=other_headers).status_code == 403
