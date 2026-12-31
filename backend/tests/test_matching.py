"""Matching: profile, ranking, request, accept, decline and who may do what."""

from fastapi.testclient import TestClient
import pytest
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models.match import MatchRequest
from app.models.project import Project
from app.services.matching import project_needs
from tests.test_collaboration import sign_up
from tests.test_discovery_engine import SHOP
from tests.test_discovery_flow import fill

V1 = "/api/v1"


def person(client: TestClient, name: str, **profile) -> tuple[dict, int]:
    headers = sign_up(client, name, "freelancer")
    res = client.patch(f"{V1}/auth/me", json=profile, headers=headers)
    assert res.status_code == 200, res.text
    return headers, res.json()["id"]


def new_project(client: TestClient, headers: dict, summary: str = "Online shop with UPI payment and WhatsApp updates") -> int:
    return client.post(
        f"{V1}/projects", json={"title": "Kapda", "client_name": "Asha", "summary": summary}, headers=headers
    ).json()["id"]


@pytest.fixture()
def asha(client: TestClient) -> dict:
    return sign_up(client, "Asha", "client")


def test_best_three_are_ranked_with_reasons(client: TestClient, asha) -> None:
    _, expert = person(client, "Expert", skills=["shop", "payments", "messaging"])
    _, partial = person(client, "Partial", skills=["payments"])
    person(client, "Blank")
    person(client, "Other", skills=["booking"])
    _, busy = person(client, "Away", skills=["shop", "payments", "messaging"], is_available=False)
    pid = new_project(client, asha)
    res = client.get(f"{V1}/projects/{pid}/matches", headers=asha)
    data = res.json()
    assert data["needs"] == ["Online shops and stock", "Online payments", "WhatsApp, SMS and email"]
    assert [m["freelancer_id"] for m in data["matches"]][:2] == [expert, partial] and len(data["matches"]) == 3
    assert data["matches"][0]["score"] == 90  # all skills 60, unknown budget 10, no active project 20
    assert data["matches"][0]["reasons"][0].startswith("Covers 3 of 3 needs")
    assert "@" not in res.text and busy not in [m["freelancer_id"] for m in data["matches"]]
    assert client.post(f"{V1}/projects/{pid}/match-requests", json={"freelancer_id": busy}, headers=asha).status_code == 409


def test_accept_links_both_sides(client: TestClient, asha) -> None:
    headers, fid = person(client, "Farah", skills=["shop"])
    other, _ = person(client, "Omar")
    pid = new_project(client, asha)
    url = f"{V1}/projects/{pid}/match-requests"
    assert client.post(url, json={"freelancer_id": fid, "message": "Please help"}, headers=asha).status_code == 201
    assert client.get(f"{V1}/projects", headers=asha).json()[0]["pending_freelancer"] == "Farah User"

    request = client.get(f"{V1}/match-requests", headers=headers)
    assert request.json()[0]["message"] == "Please help" and "@" not in request.text
    rid = request.json()[0]["id"]
    # Before accepting, the freelancer cannot open the project. Nobody else can answer the request.
    assert client.get(f"{V1}/projects/{pid}", headers=headers).status_code == 403
    assert client.get(f"{V1}/match-requests", headers=other).json() == []
    for action in ("accept", "decline"):
        assert client.post(f"{V1}/match-requests/{rid}/{action}", json={}, headers=other).status_code == 404

    assert client.post(f"{V1}/match-requests/{rid}/accept", headers=headers).json() == {"project_id": pid}
    assert client.post(f"{V1}/match-requests/{rid}/accept", headers=headers).status_code == 409
    assert client.get(f"{V1}/projects", headers=asha).json()[0]["freelancer_name"] == "Farah User"
    assert client.get(f"{V1}/projects", headers=headers).json()[0]["my_role"] == "freelancer"
    assert client.post(url, json={"freelancer_id": fid}, headers=asha).status_code == 409


def test_decline_moves_on_to_the_next_match(client: TestClient, asha) -> None:
    first, first_id = person(client, "First", skills=["shop", "payments", "messaging"])
    _, second_id = person(client, "Second", skills=["payments"])
    pid = new_project(client, asha)
    url = f"{V1}/projects/{pid}/match-requests"
    client.post(url, json={"freelancer_id": first_id}, headers=asha)
    assert client.post(url, json={"freelancer_id": second_id}, headers=asha).status_code == 409  # one at a time
    rid = client.get(f"{V1}/match-requests", headers=first).json()[0]["id"]
    assert client.post(f"{V1}/match-requests/{rid}/decline", json={"reason": "Fully booked"}, headers=first).status_code == 204
    data = client.get(f"{V1}/projects/{pid}/matches", headers=asha).json()
    assert [m["freelancer_id"] for m in data["matches"]] == [second_id]
    assert data["requests"][0]["status"] == "declined" and data["requests"][0]["decline_reason"] == "Fully booked"

    sent = client.post(url, json={"freelancer_id": second_id}, headers=asha).json()["requests"][0]
    assert client.delete(f"{url}/{sent['id']}", headers=asha).json()["requests"][0]["status"] == "cancelled"
    assert client.delete(f"{url}/{sent['id']}", headers=asha).status_code == 409


def test_only_the_client_chooses(client: TestClient, asha) -> None:
    headers, fid = person(client, "Farah")
    stranger = sign_up(client, "Stranger", "client")
    pid = new_project(client, asha)
    assert client.get(f"{V1}/projects/{pid}/matches", headers=stranger).status_code == 403
    assert client.post(f"{V1}/projects/{pid}/match-requests", json={"freelancer_id": fid}, headers=headers).status_code == 403
    own = client.post(f"{V1}/projects", json={"title": "Mine", "client_name": "Xavi"}, headers=headers).json()["id"]
    assert client.get(f"{V1}/projects/{own}/matches", headers=headers).status_code == 403
    assert client.post(f"{V1}/projects/{own}/submit", json={"freelancer_id": fid}, headers=headers).status_code == 403
    client_id = client.get(f"{V1}/auth/me", headers=stranger).json()["id"]
    assert client.post(f"{V1}/projects/{pid}/match-requests", json={"freelancer_id": client_id}, headers=asha).status_code == 404


def test_answers_decide_needs_and_budget(client: TestClient, asha, db_session: Session) -> None:
    _, cheap = person(client, "Cheap", min_budget=100000)
    _, costly = person(client, "Costly", min_budget=500000)
    pid = new_project(client, asha, summary="My idea")
    token = client.get(f"{V1}/projects", headers=asha).json()[0]["client_token"]
    portal = f"{V1}/public/portal/{token}"
    assert client.get(portal, headers=asha).json()["can_answer_questions"]
    # A few answers that say nothing about skills do not hide the description.
    early = new_project(client, asha, summary="Online booking for a salon")
    base = f"{V1}/projects/{early}/discovery"
    first = client.get(base, headers=asha).json()["next_question"]["id"]
    client.put(f"{base}/answers/{first}", json={"options": ["b"]}, headers=asha)
    assert "booking" in project_needs(db_session.get(Project, early))
    fill(client, f"{V1}/projects/{pid}/discovery", {**SHOP, "S11Q01": "a"}, asha)
    assert "payments" in project_needs(db_session.get(Project, pid))
    assert client.post(f"{V1}/projects/{pid}/discovery/complete", headers=asha).status_code == 200
    assert not client.get(portal, headers=asha).json()["can_answer_questions"]
    data = client.get(f"{V1}/projects/{pid}/matches", headers=asha).json()
    reasons = {m["freelancer_id"]: m["reasons"] for m in data["matches"]}
    assert data["answers_used"]
    assert "Your budget meets their minimum" in reasons[cheap]
    assert "Your budget is below their minimum" in reasons[costly]


def test_an_invite_link_ends_an_open_request(client: TestClient, asha, db_session: Session) -> None:
    waiting, waiting_id = person(client, "Waiting")
    quick, _ = person(client, "Quick")
    pid = new_project(client, asha)
    client.post(f"{V1}/projects/{pid}/match-requests", json={"freelancer_id": waiting_id}, headers=asha)
    rid = client.get(f"{V1}/match-requests", headers=waiting).json()[0]["id"]
    db_session.get(Project, pid).invite_token = "invite-token"
    db_session.commit()
    assert client.post(f"{V1}/invites/invite-token/accept", headers=quick).status_code == 200
    assert client.get(f"{V1}/match-requests", headers=waiting).json() == []
    assert client.post(f"{V1}/match-requests/{rid}/accept", headers=waiting).status_code == 409


def test_database_allows_one_open_request(client: TestClient, asha, db_session: Session) -> None:
    _, one = person(client, "One")
    _, two = person(client, "Two")
    pid = new_project(client, asha)
    db_session.add_all(MatchRequest(project_id=pid, freelancer_id=f, status="pending", reasons=[]) for f in (one, two))
    with pytest.raises(IntegrityError):
        db_session.commit()
    db_session.rollback()


def test_words_after_no_are_not_needs() -> None:
    project = Project(title="Photo site", client_name="A", summary="A portfolio with a gallery, no online payment. Booking later")
    assert project_needs(project) == ["website", "booking"]


def test_unknown_skill_is_refused(client: TestClient) -> None:
    headers = sign_up(client, "Farah", "freelancer")
    assert client.patch(f"{V1}/auth/me", json={"skills": ["magic"]}, headers=headers).status_code == 422
    assert len(client.get(f"{V1}/match/skills").json()) == 10
