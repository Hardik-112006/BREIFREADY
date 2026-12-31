"""Tests for end-to-end client/freelancer flows, Stage 04 lock, and build delivery."""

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
    data = res.json()
    return {"Authorization": f"Bearer {data['access_token']}"}, data["user"]["id"]


def test_client_submission_approval_lock_and_delivery_flow(client: TestClient) -> None:
    client_headers, _ = _register(client, "client_flow@example.com", "Clara Client", "client")
    freelancer_headers, freelancer_id = _register(
        client, "freelancer_flow@example.com", "Frank Freelancer", "freelancer"
    )

    # 1. Client lists freelancers and creates + submits a project
    freelancers = client.get("/api/v1/auth/freelancers", headers=client_headers)
    assert freelancers.status_code == 200
    assert any(f["id"] == freelancer_id for f in freelancers.json())
    for path in ("/api/v1/auth/freelancers", "/api/users/freelancers"):
        assert "@" not in client.get(path, headers=client_headers).text  # emails stay private

    proj = client.post(
        "/api/v1/projects",
        json={"title": "Bakery Storefront", "client_name": "Clara Client", "summary": "Online orders"},
        headers=client_headers,
    ).json()
    pid = proj["id"]

    submitted = client.post(
        f"/api/v1/projects/{pid}/submit",
        json={"freelancer_id": freelancer_id},
        headers=client_headers,
    )
    assert submitted.status_code == 200
    assert submitted.json()["workflow_status"] == "Project Submitted"
    assert submitted.json()["build_unlocked"] is False

    # Nothing is shared until the freelancer accepts the request
    assert client.get("/api/v1/projects", headers=freelancer_headers).json() == []
    request = client.get("/api/v1/match-requests", headers=freelancer_headers).json()[0]
    accepted = client.post(f"/api/v1/match-requests/{request['id']}/accept", headers=freelancer_headers)
    assert accepted.json() == {"project_id": pid}

    # Freelancer sees the project in their list (Received Briefs)
    f_projects = client.get("/api/v1/projects", headers=freelancer_headers).json()
    assert any(p["id"] == pid and not p["is_owner"] for p in f_projects)

    # 2. Build stage is locked before brief approval
    assert client.post(f"/api/v1/projects/{pid}/build/complete", headers=freelancer_headers).status_code == 409

    # 3. Freelancer creates brief & sends for approval
    brief = client.post(
        f"/api/v1/projects/{pid}/briefs",
        json={
            "title": "Bakery Brief",
            "content_markdown": "# Bakery Storefront\n- Online menu",
            "mutual_understanding_score": 90.0,
        },
        headers=freelancer_headers,
    ).json()
    sent = client.post(f"/api/v1/brief/{brief['id']}/send", headers=freelancer_headers)
    assert sent.status_code == 200
    token = sent.json()["share_token"]

    # Client cannot call freelancer-only build completion
    assert client.post(f"/api/v1/projects/{pid}/build/complete", headers=client_headers).status_code == 403

    # 4. Client approves the brief -> unlocks Build stage
    decide = client.post(
        f"/api/v1/public/portal/{token}/brief/{brief['id']}/decision",
        json={"approver_name": "Clara Client", "decision": "approved"},
        headers=client_headers,
    )
    assert decide.status_code == 200
    assert decide.json()["workflow_status"] == "Approved"
    assert decide.json()["build_unlocked"] is True

    # 5. Delivery and build completion are blocked until Build Plan tasks are completed
    assert (
        client.post(
            f"/api/v1/projects/{pid}/delivery",
            json={"website_url": "https://bakery.example.com"},
            headers=freelancer_headers,
        ).status_code
        == 409
    )
    assert client.post(f"/api/v1/projects/{pid}/build/complete", headers=freelancer_headers).status_code == 409

    # Create Build Plan -> still blocked while tasks are pending
    plan_res = client.post(f"/api/v1/projects/{pid}/plan", headers=freelancer_headers)
    assert plan_res.status_code == 200, plan_res.text
    assert client.post(f"/api/v1/projects/{pid}/build/complete", headers=freelancer_headers).status_code == 409

    # Complete every task/phase in the Build Plan
    for phase in plan_res.json()["plan"]["phases"]:
        items = phase.get("tasks") or phase.get("work") or []
        if items:
            for idx in range(len(items)):
                t_res = client.patch(
                    f"/api/v1/projects/{pid}/plan/phases/{phase['key']}/tasks/{idx}",
                    json={"done": True},
                    headers=freelancer_headers,
                )
                assert t_res.status_code == 200
        else:
            p_res = client.patch(
                f"/api/v1/projects/{pid}/plan/phases/{phase['key']}",
                json={"status": "done"},
                headers=freelancer_headers,
            )
            assert p_res.status_code == 200

    completed = client.post(f"/api/v1/projects/{pid}/build/complete", headers=freelancer_headers)
    assert completed.status_code == 200
    assert completed.json()["build_completed"] is True

    # Invalid URL rejected with 422
    assert (
        client.post(
            f"/api/v1/projects/{pid}/delivery",
            json={"website_url": "not-a-valid-url"},
            headers=freelancer_headers,
        ).status_code
        == 422
    )

    delivered = client.post(
        f"/api/v1/projects/{pid}/delivery",
        json={"website_url": "https://bakery.example.com"},
        headers=freelancer_headers,
    )
    assert delivered.status_code == 200
    assert delivered.json()["delivery_status"] == "sent"
    assert delivered.json()["delivery_url"] == "https://bakery.example.com/"

    # Client sees the delivered link on their portal
    portal = client.get(f"/api/v1/public/portal/{token}", headers=client_headers).json()
    assert portal["delivery_status"] == "sent"
    assert portal["delivery_url"] == "https://bakery.example.com/"
