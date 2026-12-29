"""RealityCheck feasibility assessment CRUD tests."""

from fastapi.testclient import TestClient


def test_feasibility_assessment_crud(client: TestClient, auth_headers: dict[str, str]) -> None:
    pid = client.post(
        "/api/v1/projects",
        json={"title": "Feasibility Suite", "client_name": "Client F"},
        headers=auth_headers,
    ).json()["id"]

    res = client.post(
        f"/api/v1/projects/{pid}/feasibility",
        json={
            "client_budget": 8000.0,
            "estimated_budget": 12000.0,
            "client_timeline_weeks": 4,
            "estimated_weeks": 6,
            "feasibility_score": 65.0,
            "budget_assessment": "tight",
            "timeline_assessment": "risky",
            "feature_assessment": "feasible",
        },
        headers=auth_headers,
    )
    assert res.status_code == 201
    assert res.json()["budget_assessment"] == "tight"
    assert len(client.get(f"/api/v1/projects/{pid}/feasibility", headers=auth_headers).json()) == 1
