"""End-to-end tests for sequential 3-stage gating and mandatory Round 2 follow-up MCQs."""

import json

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.models.requirement import Requirement
from app.models.user import User


def _register(client: TestClient, email: str, role: str, name: str) -> dict[str, str]:
    res = client.post(
        "/api/v1/auth/register",
        json={"email": email, "full_name": name, "password": "Password123!", "role": role},
    )
    assert res.status_code in (200, 201), res.text
    return {"Authorization": f"Bearer {res.json()['access_token']}"}


def _answer_all_open_followups(client: TestClient, token: str, cli_headers: dict[str, str]) -> None:
    portal = client.get(f"/api/public/portal/{token}", headers=cli_headers).json()
    for q in portal["followups"]:
        opts = q.get("options") or []
        first_opt = opts[0] if opts else "Confirmed details provided"
        ans = first_opt["label"] if isinstance(first_opt, dict) else str(first_opt)
        sel = [first_opt["key"]] if isinstance(first_opt, dict) and "key" in first_opt else None
        payload = {"answer": ans}
        if sel:
            payload["selected_options"] = sel
        r = client.put(
            f"/api/public/portal/{token}/followups/question/{q['id']}",
            headers=cli_headers,
            json=payload,
        )
        assert r.status_code == 200, r.text
    sub = client.post(
        f"/api/public/portal/{token}/followups/submit",
        headers=cli_headers,
        json={"comments": "All answered"},
    )
    assert sub.status_code == 200, sub.text


def test_sequential_stages_and_mandatory_followup_round_e2e(
    client: TestClient, db_session: Session
) -> None:
    """Clothing E-commerce E2E: Round 1 -> Round 2 (even if confirmed) -> Verify Step 1 -> Step 2 -> Approve -> Step 3."""
    cli_headers = _register(client, "cli_seq@briefready.dev", "client", "Client Seq")
    free_headers = _register(client, "free_seq@briefready.dev", "freelancer", "Free Seq")
    free_user = db_session.query(User).filter(User.email == "free_seq@briefready.dev").one()

    # Client creates and submits project
    proj_res = client.post(
        "/api/v1/projects",
        headers=cli_headers,
        json={
            "title": "Clothing Brand E-Commerce",
            "client_name": "Client Seq",
            "summary": "I want a modern e-commerce website for my clothing brand with cart, UPI, and delivery.",
        },
    )
    assert proj_res.status_code == 201, proj_res.text
    pid = proj_res.json()["id"]

    sub_res = client.post(
        f"/api/projects/{pid}/submit",
        headers=cli_headers,
        json={"freelancer_id": free_user.id},
    )
    assert sub_res.status_code == 200, sub_res.text
    token = sub_res.json()["client_token"]
    request = client.get("/api/match-requests", headers=free_headers).json()[0]
    assert client.post(f"/api/match-requests/{request['id']}/accept", headers=free_headers).status_code == 200

    # Stage 2 & Stage 3 are locked initially; direct brief generation & step1 verify are blocked with 409
    assert client.post("/api/brief/generate", headers=free_headers, json={"project_id": pid}).status_code == 409
    assert client.post(f"/api/projects/{pid}/step1/verify", headers=free_headers).status_code == 409
    assert client.post(f"/api/projects/{pid}/plan", headers=free_headers).status_code == 409

    # Freelancer runs Requirement Analysis & Initial ScenarioStress
    assert client.post("/api/requirements/analyze", headers=free_headers, json={"project_id": pid}).status_code == 200
    assert client.post("/api/scenarios/analyze", headers=free_headers, json={"project_id": pid}).status_code == 200
    assert client.post(f"/api/projects/{pid}/scenarios/mark-tested", headers=free_headers).status_code == 200

    # Round 1: Generate 10 MCQs and send to client
    r1_gen = client.post("/api/questions/generate", headers=free_headers, json={"project_id": pid})
    assert r1_gen.status_code == 200, r1_gen.text
    again = client.post("/api/questions/generate", headers=free_headers, json={"project_id": pid})
    assert again.json()["question_round"] == 1  # generating twice does not skip the first round
    r1_items = again.json()["items"]
    assert len(r1_items) == 10
    r1_bank_ids = {q["bank_question_id"] for q in r1_items if q.get("bank_question_id")}

    assert client.post(f"/api/projects/{pid}/followups/send", headers=free_headers).status_code == 200
    _answer_all_open_followups(client, token, cli_headers)

    # After Round 1 only, Step 1 cannot be verified yet (Round 2 is mandatory)
    assert client.post(f"/api/projects/{pid}/step1/verify", headers=free_headers).status_code == 409

    # Scenario B: Even if all requirements are marked confirmed, Round 2 still generates non-duplicate MCQs
    db_session.query(Requirement).filter(Requirement.project_id == pid).update({"category": "confirmed"})
    db_session.commit()

    r2_gen = client.post("/api/questions/generate", headers=free_headers, json={"project_id": pid})
    assert r2_gen.status_code == 200, r2_gen.text
    r2_items = r2_gen.json()["items"]
    assert 0 < len(r2_items) <= 3  # follow-ups stay within the project limit
    assert client.post(f"/api/projects/{pid}/step1/verify", headers=free_headers).status_code == 409  # not answered yet
    r2_bank_ids = {q["bank_question_id"] for q in r2_items if q.get("bank_question_id")}
    assert r1_bank_ids.isdisjoint(r2_bank_ids)

    assert client.post(f"/api/projects/{pid}/followups/send", headers=free_headers).status_code == 200
    _answer_all_open_followups(client, token, cli_headers)

    # Freelancer verifies Step 1 -> Step 2 unlocks, Step 3 remains locked
    verify_res = client.post(f"/api/projects/{pid}/step1/verify", headers=free_headers)
    assert verify_res.status_code == 200, verify_res.text
    gates = verify_res.json()["stage_gates"]
    assert gates["stage1_done"] is True
    assert gates["stage2_unlocked"] is True
    assert gates["stage3_unlocked"] is False

    # Step 2: Generate and send brief; Step 3 still locked before approval
    brief_res = client.post("/api/brief/generate", headers=free_headers, json={"project_id": pid})
    assert brief_res.status_code == 201, brief_res.text
    brief_id = brief_res.json()["id"]
    assert client.post(f"/api/brief/{brief_id}/send", headers=free_headers).status_code == 200
    assert client.post(f"/api/projects/{pid}/plan", headers=free_headers).status_code == 409

    # Client explicitly approves brief -> Step 3 unlocks
    dec_res = client.post(
        f"/api/public/portal/{token}/brief/{brief_id}/decision",
        headers=cli_headers,
        json={"approver_name": "Client Seq", "decision": "approved"},
    )
    assert dec_res.status_code == 200, dec_res.text
    assert dec_res.json()["build_unlocked"] is True
    assert client.post(f"/api/projects/{pid}/plan", headers=free_headers).status_code in (200, 201)
