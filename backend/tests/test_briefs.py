"""Brief version creation and increment tests."""

from fastapi.testclient import TestClient


def test_brief_versioning_increments_cleanly(
    client: TestClient, auth_headers: dict[str, str]
) -> None:
    pid = client.post(
        "/api/v1/projects",
        json={"title": "Brief Suite", "client_name": "Client B"},
        headers=auth_headers,
    ).json()["id"]

    v1 = client.post(
        f"/api/v1/projects/{pid}/briefs",
        json={"title": "Brief v1", "content_markdown": "# Brief v1", "mutual_understanding_score": 70.0},
        headers=auth_headers,
    )
    v2 = client.post(
        f"/api/v1/projects/{pid}/briefs",
        json={"title": "Brief v2", "content_markdown": "# Brief v2", "mutual_understanding_score": 92.0},
        headers=auth_headers,
    )
    assert v1.status_code == 201 and v1.json()["version_number"] == 1
    assert v2.status_code == 201 and v2.json()["version_number"] == 2
