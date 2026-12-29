"""ScenarioStress CRUD and client decision tests."""

from fastapi.testclient import TestClient


def test_scenarios_crud_and_decision(client: TestClient, auth_headers: dict[str, str]) -> None:
    pid = client.post(
        "/api/v1/projects",
        json={"title": "Scenario Suite", "client_name": "Client S"},
        headers=auth_headers,
    ).json()["id"]

    sc = client.post(
        f"/api/v1/projects/{pid}/scenarios",
        json={
            "title": "Offline Mode",
            "scenario_prompt": "What if user loses connectivity?",
            "available_options": '["Queue locally", "Show error"]',
            "risk_level": "medium",
        },
        headers=auth_headers,
    )
    assert sc.status_code == 201
    sid = sc.json()["id"]

    updated = client.patch(
        f"/api/v1/projects/{pid}/scenarios/{sid}",
        json={"client_decision": "Queue locally", "status": "decided"},
        headers=auth_headers,
    )
    assert updated.status_code == 200
    assert updated.json()["client_decision"] == "Queue locally"
