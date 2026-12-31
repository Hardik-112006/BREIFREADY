"""End-to-end QA tests for approval scenarios, role isolation, ScenarioStress, and AI fallback."""

from fastapi.testclient import TestClient


def _register(client: TestClient, email: str, name: str, role: str) -> tuple[dict[str, str], int]:
    res = client.post(
        "/api/v1/auth/register",
        json={
            "email": email,
            "full_name": name,
            "password": "StrongPassword123!",
            "role": role,
        },
    )
    assert res.status_code == 201
    return {"Authorization": f"Bearer {res.json()['access_token']}"}, res.json()["user"]["id"]

def _accept(client: TestClient, headers: dict[str, str]) -> None:
    """The freelancer accepts the newest request."""
    request = client.get("/api/v1/match-requests", headers=headers).json()[0]
    assert client.post(f"/api/v1/match-requests/{request['id']}/accept", headers=headers).status_code == 200


def test_request_changes_preserves_answers_and_versions(client: TestClient) -> None:
    c_headers, _ = _register(client, "c_chg@example.com", "Clara", "client")
    f_headers, f_id = _register(client, "f_chg@example.com", "Frank", "freelancer")

    pid = client.post(
        "/api/v1/projects",
        json={"title": "Portal v1", "client_name": "Clara"},
        headers=c_headers,
    ).json()["id"]
    client.post(f"/api/v1/projects/{pid}/submit", json={"freelancer_id": f_id}, headers=c_headers)
    _accept(client, f_headers)

    # Freelancer adds question + scenario, runs ScenarioStress, sends to client
    q = client.post(
        f"/api/v1/projects/{pid}/questions",
        json={"question_text": "Need CSV export?", "rank_order": 1},
        headers=f_headers,
    ).json()
    assert client.post(f"/api/v1/projects/{pid}/scenarios/mark-tested", headers=f_headers).status_code == 200
    sent_q = client.post(f"/api/v1/projects/{pid}/followups/send", headers=f_headers)
    assert sent_q.status_code == 200
    token = sent_q.json()["share_token"]

    # Client answers MCQ -> must NOT auto-approve; submitting marks Client Responded
    ans = client.put(
        f"/api/v1/public/portal/{token}/followups/question/{q['id']}",
        json={"answer": "Yes, monthly CSV"},
        headers=c_headers,
    )
    assert ans.status_code == 200
    assert ans.json()["build_unlocked"] is False
    sub = client.post(
        f"/api/v1/public/portal/{token}/followups/submit",
        json={"comments": "Ready for review"},
        headers=c_headers,
    )
    assert sub.status_code == 200
    assert sub.json()["workflow_status"] == "Client Responded"
    assert sub.json()["build_unlocked"] is False

    # Freelancer runs ScenarioStress again after client response -> Under Review
    retest = client.post(f"/api/v1/projects/{pid}/scenarios/mark-tested", headers=f_headers)
    assert retest.status_code == 200
    assert retest.json()["workflow_status"] == "Under Review"

    # Freelancer sends Brief v1 -> Client requests changes
    b1 = client.post(
        f"/api/v1/projects/{pid}/briefs",
        json={"title": "Brief v1", "content_markdown": "# Brief v1\n- Auth", "mutual_understanding_score": 80.0},
        headers=f_headers,
    ).json()
    client.post(f"/api/v1/brief/{b1['id']}/send", headers=f_headers)

    chg = client.post(
        f"/api/v1/public/portal/{token}/brief/{b1['id']}/decision",
        json={"approver_name": "Clara", "decision": "changes_requested", "comments": "Add CSV export."},
        headers=c_headers,
    )
    assert chg.status_code == 200
    assert chg.json()["workflow_status"] == "Changes Requested"
    assert chg.json()["build_unlocked"] is False

    # Previous answer is preserved
    assert chg.json()["followups"][0]["answer"] == "Yes, monthly CSV"

    # Freelancer creates & sends Brief v2 -> Client approves
    b2 = client.post(
        f"/api/v1/projects/{pid}/briefs",
        json={"title": "Brief v2", "content_markdown": "# Brief v2\n- Auth\n- CSV", "mutual_understanding_score": 95.0},
        headers=f_headers,
    ).json()
    client.post(f"/api/v1/brief/{b2['id']}/send", headers=f_headers)
    app = client.post(
        f"/api/v1/public/portal/{token}/brief/{b2['id']}/decision",
        json={"approver_name": "Clara", "decision": "approved"},
        headers=c_headers,
    )
    assert app.status_code == 200
    assert app.json()["workflow_status"] == "Approved"
    assert app.json()["build_unlocked"] is True

    # Brief versions & approval history are preserved
    assert len(client.get(f"/api/v1/projects/{pid}/briefs", headers=f_headers).json()) == 2
    assert len(client.get(f"/api/v1/projects/{pid}/approvals", headers=f_headers).json()) == 2


def test_decline_keeps_build_locked_and_blocks_unauthorized_roles(client: TestClient) -> None:
    c_headers, _ = _register(client, "c_dec@example.com", "Dana", "client")
    f_headers, f_id = _register(client, "f_dec@example.com", "Fred", "freelancer")

    pid = client.post(
        "/api/v1/projects",
        json={"title": "Declined App", "client_name": "Dana"},
        headers=c_headers,
    ).json()["id"]
    client.post(f"/api/v1/projects/{pid}/submit", json={"freelancer_id": f_id}, headers=c_headers)
    _accept(client, f_headers)

    b1 = client.post(
        f"/api/v1/projects/{pid}/briefs",
        json={"title": "Brief v1", "content_markdown": "# Scope\n- Landing", "mutual_understanding_score": 60.0},
        headers=f_headers,
    ).json()
    token = client.post(f"/api/v1/brief/{b1['id']}/send", headers=f_headers).json()["share_token"]

    # Freelancer cannot approve/decline on client portal
    assert (
        client.post(
            f"/api/v1/public/portal/{token}/brief/{b1['id']}/decision",
            json={"approver_name": "Fred", "decision": "approved"},
            headers=f_headers,
        ).status_code
        == 403
    )

    # Client cannot call freelancer-only routes
    assert client.get(f"/api/v1/projects/{pid}/plan", headers=c_headers).status_code == 403
    assert client.post(f"/api/v1/projects/{pid}/followups/send", headers=c_headers).status_code == 403
    assert client.post(f"/api/v1/brief/{b1['id']}/send", headers=c_headers).status_code == 403

    # Client declines
    dec = client.post(
        f"/api/v1/public/portal/{token}/brief/{b1['id']}/decision",
        json={"approver_name": "Dana", "decision": "rejected", "comments": "Budget mismatch"},
        headers=c_headers,
    )
    assert dec.status_code == 200
    assert dec.json()["workflow_status"] == "Declined"
    assert dec.json()["build_unlocked"] is False

    # Build & ScopeGuard stay locked (409)
    assert client.post(f"/api/v1/projects/{pid}/plan", headers=f_headers).status_code == 409
    assert (
        client.post(
            f"/api/v1/projects/{pid}/scope/approved",
            json={"scope_title": "Bypass"},
            headers=f_headers,
        ).status_code
        == 409
    )


def test_questions_hidden_until_sent_and_conditional_invalidation(client: TestClient) -> None:
    c_headers, _ = _register(client, "c_cond@example.com", "Cara", "client")
    f_headers, f_id = _register(client, "f_cond@example.com", "Finn", "freelancer")

    proj = client.post(
        "/api/v1/projects",
        json={"title": "Conditional App", "client_name": "Cara"},
        headers=c_headers,
    ).json()
    pid = proj["id"]
    sub = client.post(f"/api/v1/projects/{pid}/submit", json={"freelancer_id": f_id}, headers=c_headers).json()
    _accept(client, f_headers)
    token = sub["client_token"]

    # Before freelancer sends questions, client sees NO follow-up questions
    portal_before = client.get(f"/api/v1/public/portal/{token}", headers=c_headers).json()
    assert portal_before["followups_sent"] is False
    assert portal_before["followups"] == []

    # Freelancer adds parent MCQ + conditional child question
    q1 = client.post(
        f"/api/v1/projects/{pid}/questions",
        json={"question_text": "Need online payments?", "options": '["Yes", "No"]', "rank_order": 1},
        headers=f_headers,
    ).json()
    q2 = client.post(
        f"/api/v1/projects/{pid}/questions",
        json={
            "question_text": "Which payment gateway?",
            "options": '["Stripe", "PayPal"]',
            "condition_question_id": q1["id"],
            "condition_expected_answer": "Yes",
            "rank_order": 2,
        },
        headers=f_headers,
    ).json()

    # Still hidden before Send
    assert client.get(f"/api/v1/public/portal/{token}", headers=c_headers).json()["followups"] == []

    # Freelancer sends questions
    client.post(f"/api/v1/projects/{pid}/followups/send", headers=f_headers)
    portal_sent = client.get(f"/api/v1/public/portal/{token}", headers=c_headers).json()
    assert portal_sent["followups_sent"] is True
    assert len(portal_sent["followups"]) == 1  # q2 hidden until q1 == Yes

    # Client answers q1 = Yes -> q2 appears
    p_yes = client.put(
        f"/api/v1/public/portal/{token}/followups/question/{q1['id']}",
        json={"answer": "Yes"},
        headers=c_headers,
    ).json()
    assert [q["id"] for q in p_yes["followups"]] == [q1["id"], q2["id"]]

    # Client answers q2 = Stripe
    client.put(
        f"/api/v1/public/portal/{token}/followups/question/{q2['id']}",
        json={"answer": "Stripe"},
        headers=c_headers,
    )

    # Client changes q1 = No -> q2 disappears and its stale answer is cleared
    p_no = client.put(
        f"/api/v1/public/portal/{token}/followups/question/{q1['id']}",
        json={"answer": "No"},
        headers=c_headers,
    ).json()
    assert [q["id"] for q in p_no["followups"]] == [q1["id"]]

    # Verify q2 answer was cleared in DB
    all_q = client.get(f"/api/v1/projects/{pid}/questions", headers=f_headers).json()
    q2_db = next(item for item in all_q if item["id"] == q2["id"])
    assert q2_db["answer_text"] is None

    # Client submits answers -> form locks and status becomes Client Responded
    submitted = client.post(
        f"/api/v1/public/portal/{token}/followups/submit",
        json={"comments": "No payments needed for MVP."},
        headers=c_headers,
    )
    assert submitted.status_code == 200
    assert submitted.json()["followups_submitted"] is True
    assert submitted.json()["workflow_status"] == "Client Responded"
    assert submitted.json()["build_unlocked"] is False
    assert (
        client.put(
            f"/api/v1/public/portal/{token}/followups/question/{q1['id']}",
            json={"answer": "Yes"},
            headers=c_headers,
        ).status_code
        == 409
    )
