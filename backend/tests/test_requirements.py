"""Requirement CRUD and classification constraint tests."""

from fastapi.testclient import TestClient


def test_requirement_classification_constraints_and_crud(
    client: TestClient, auth_headers: dict[str, str]
) -> None:
    pid = client.post(
        "/api/v1/projects",
        json={"title": "Req Suite", "client_name": "Client Req"},
        headers=auth_headers,
    ).json()["id"]

    # Invalid category rejected by Pydantic
    invalid = client.post(
        f"/api/v1/projects/{pid}/requirements",
        json={"title": "Bad Category", "category": "invalid_bucket"},
        headers=auth_headers,
    )
    assert invalid.status_code == 422

    for cat in ("confirmed", "unclear", "missing"):
        res = client.post(
            f"/api/v1/projects/{pid}/requirements",
            json={"title": f"Req {cat}", "category": cat, "priority": "high"},
            headers=auth_headers,
        )
        assert res.status_code == 201
        assert res.json()["category"] == cat

    confirmed_only = client.get(
        f"/api/v1/projects/{pid}/requirements?category=confirmed",
        headers=auth_headers,
    )
    assert confirmed_only.status_code == 200
    assert len(confirmed_only.json()) == 1
