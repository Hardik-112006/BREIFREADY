"""Project request submission, listing, deletion, and validation tests."""

from fastapi.testclient import TestClient


def test_project_requests_crud_and_validation(
    client: TestClient, auth_headers: dict[str, str]
) -> None:
    pid = client.post(
        "/api/v1/projects",
        json={"title": "Request Suite", "client_name": "Client R"},
        headers=auth_headers,
    ).json()["id"]

    # Missing required raw_content -> 422
    bad = client.post(
        f"/api/v1/projects/{pid}/requests",
        json={"source_type": "email"},
        headers=auth_headers,
    )
    assert bad.status_code == 422

    created = client.post(
        f"/api/v1/projects/{pid}/requests",
        json={"source_type": "email", "raw_content": "Please build a client portal."},
        headers=auth_headers,
    )
    assert created.status_code == 201
    req_id = created.json()["id"]

    listed = client.get(f"/api/v1/projects/{pid}/requests", headers=auth_headers)
    assert listed.status_code == 200
    assert len(listed.json()) == 1

    deleted = client.delete(f"/api/v1/projects/{pid}/requests/{req_id}", headers=auth_headers)
    assert deleted.status_code == 204
