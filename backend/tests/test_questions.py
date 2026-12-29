"""Question management CRUD and answer update tests."""

from fastapi.testclient import TestClient


def test_questions_crud_and_answering(client: TestClient, auth_headers: dict[str, str]) -> None:
    pid = client.post(
        "/api/v1/projects",
        json={"title": "Question Suite", "client_name": "Client Q"},
        headers=auth_headers,
    ).json()["id"]

    q = client.post(
        f"/api/v1/projects/{pid}/questions",
        json={"question_text": "Do you need SSO?", "rank_order": 1},
        headers=auth_headers,
    )
    assert q.status_code == 201
    qid = q.json()["id"]

    answered = client.patch(
        f"/api/v1/projects/{pid}/questions/{qid}",
        json={"answer_text": "Yes, Google Workspace SSO.", "status": "answered"},
        headers=auth_headers,
    )
    assert answered.status_code == 200
    assert answered.json()["status"] == "answered"
