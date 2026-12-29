"""Evidence quotation validation and CRUD tests."""

from fastapi.testclient import TestClient


def test_evidence_quotation_validation_and_vague_detection(
    client: TestClient, auth_headers: dict[str, str]
) -> None:
    pid = client.post(
        "/api/v1/projects",
        json={"title": "Evidence Suite", "client_name": "Client Ev"},
        headers=auth_headers,
    ).json()["id"]

    # Linking to non-existent requirement returns 404
    missing_req = client.post(
        f"/api/evidence?project_id={pid}",
        json={"requirement_id": 99999, "quote_text": "Exact quote here."},
        headers=auth_headers,
    )
    assert missing_req.status_code == 404

    ev = client.post(
        f"/api/evidence?project_id={pid}",
        json={"quote_text": "We want a modern and fast dashboard ASAP."},
        headers=auth_headers,
    )
    assert ev.status_code == 201
    vague = ev.json()["vague_terms"]
    assert "modern" in vague
    assert "fast" in vague
    assert "asap" in vague
