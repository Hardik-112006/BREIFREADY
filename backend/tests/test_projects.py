"""Project creation and ProjectRequest CRUD tests."""

from fastapi.testclient import TestClient


def test_create_list_and_request_project(client: TestClient, auth_headers: dict[str, str]) -> None:
    create_res = client.post(
        "/api/v1/projects",
        json={
            "title": "E-Commerce Portal Redesign",
            "client_name": "Acme Retail",
            "client_email": "pm@acmeretail.com",
            "summary": "Modernize checkout and inventory sync.",
        },
        headers=auth_headers,
    )
    assert create_res.status_code == 201
    project = create_res.json()
    project_id = project["id"]
    assert project["title"] == "E-Commerce Portal Redesign"
    assert project["status"] == "draft"

    list_res = client.get("/api/v1/projects", headers=auth_headers)
    assert list_res.status_code == 200
    assert len(list_res.json()) == 1

    req_res = client.post(
        f"/api/v1/projects/{project_id}/requests",
        json={
            "source_type": "email",
            "raw_content": "We need a fast checkout with Stripe and Apple Pay by next month.",
            "sender_name": "Acme PM",
        },
        headers=auth_headers,
    )
    assert req_res.status_code == 201
    assert req_res.json()["project_id"] == project_id
