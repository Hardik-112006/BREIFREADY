"""Requirement CRUD and Evidence validation tests."""

from fastapi.testclient import TestClient


def test_requirement_crud_and_evidence_linking(
    client: TestClient, auth_headers: dict[str, str]
) -> None:
    project_id = client.post(
        "/api/v1/projects",
        json={"title": "SaaS Billing", "client_name": "FinCorp"},
        headers=auth_headers,
    ).json()["id"]

    req_res = client.post(
        f"/api/v1/projects/{project_id}/requirements",
        json={
            "title": "Support Stripe recurring subscriptions",
            "description": "Monthly and annual billing cycles.",
            "category": "confirmed",
            "priority": "high",
            "confidence_score": 0.92,
        },
        headers=auth_headers,
    )
    assert req_res.status_code == 201
    req_id = req_res.json()["id"]

    ev_res = client.post(
        f"/api/v1/projects/{project_id}/evidence",
        json={
            "requirement_id": req_id,
            "quote_text": "We must support monthly and annual Stripe subscriptions.",
            "source_reference": "Email #1",
            "vague_terms": "none",
            "has_contradiction": False,
        },
        headers=auth_headers,
    )
    assert ev_res.status_code == 201
    assert ev_res.json()["requirement_id"] == req_id

    filtered = client.get(
        f"/api/v1/projects/{project_id}/requirements?category=confirmed",
        headers=auth_headers,
    )
    assert filtered.status_code == 200
    assert len(filtered.json()) == 1

    patch_res = client.patch(
        f"/api/v1/projects/{project_id}/requirements/{req_id}",
        json={"category": "unclear"},
        headers=auth_headers,
    )
    assert patch_res.status_code == 200
    assert patch_res.json()["category"] == "unclear"
