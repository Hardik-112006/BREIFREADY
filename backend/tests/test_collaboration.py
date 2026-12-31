"""Client and freelancer on one project: client page, approval, sharing, PDF and plan."""

from fastapi.testclient import TestClient
import pytest

from agents.planner import PlannerAgent, PlannerInput, _Plan
from app.services.gemini_service import GeminiService
from tests.test_discovery_engine import SHOP
from tests.test_discovery_flow import fill

V1 = "/api/v1"


def sign_up(client: TestClient, name: str, role: str) -> dict:
    res = client.post(f"{V1}/auth/register", json={
        "email": f"{name.lower()}@example.com", "full_name": f"{name} User", "password": "StrongPassword123!", "role": role,
    })
    return {"Authorization": f"Bearer {res.json()['access_token']}"}


@pytest.fixture()
def freelancer(client: TestClient) -> dict:
    return sign_up(client, "Farah", "freelancer")


@pytest.fixture()
def asha(client: TestClient) -> dict:
    return sign_up(client, "Asha", "client")


def card(client: TestClient, headers: dict) -> dict:
    return client.get(f"{V1}/projects", headers=headers).json()[0]


def analysed_project(client: TestClient, headers: dict) -> tuple[int, int]:
    pid = client.post(f"{V1}/projects", json={"title": "Bakery", "client_name": "Asha"}, headers=headers).json()["id"]
    client.post(f"{V1}/projects/{pid}/requests", json={"raw_content": "We need online ordering. It should be fast."}, headers=headers)
    run = client.post(f"{V1}/projects/{pid}/workflow/run", headers=headers).json()
    return pid, run["brief_id"]


def test_client_answers_and_approves_on_the_link(client: TestClient, freelancer) -> None:
    pid, bid = analysed_project(client, freelancer)
    assert card(client, freelancer)["next_step"]["text"] == "Send the follow-up questions to the client"
    token = client.post(f"{V1}/projects/{pid}/discovery/share", headers=freelancer).json()["share_token"]
    portal = f"{V1}/public/portal/{token}"
    state = client.get(portal).json()
    assert state["brief"] is None and state["followups"] == [] and state["scenarios"] == []  # nothing sent yet
    assert state["project_id"] is None and state["invite_token"] is None
    assert client.get(f"{portal}/brief/pdf").status_code == 404
    qid = client.get(f"{V1}/projects/{pid}/questions", headers=freelancer).json()[0]["id"]
    assert client.put(f"{portal}/followups/question/{qid}", json={"answer": "x"}).status_code == 404
    assert client.post(f"{portal}/brief/{bid}/decision", json={"approver_name": "Asha", "decision": "approved"}).status_code == 409

    assert client.post(f"{V1}/projects/{pid}/followups/send", headers=freelancer).json()["share_token"] == token
    assert card(client, freelancer)["next_step"]["waiting_on"] == "client"
    state = client.get(portal).json()
    scenario = state["scenarios"][0]
    client.put(f"{portal}/followups/question/{qid}", json={"answer": "Pages open in two seconds"})
    state = client.put(f"{portal}/followups/scenario/{scenario['id']}", json={"answer": scenario["options"][0]}).json()
    assert state["scenarios"][0]["answer"] == scenario["options"][0]
    assert client.put(f"{portal}/followups/other/{qid}", json={"answer": "x"}).status_code == 404

    assert client.get(f"{V1}/projects/{pid}", headers=freelancer).json()["has_new_answers"]
    # The answer survives a new analysis, and new questions wait for the freelancer again.
    bid = client.post(f"{V1}/projects/{pid}/workflow/run", headers=freelancer).json()["brief_id"]
    questions = client.get(f"{V1}/projects/{pid}/questions", headers=freelancer).json()
    assert any(q["answer_text"] == "Pages open in two seconds" for q in questions)
    assert [q["answer"] for q in client.get(portal).json()["followups"]] == ["Pages open in two seconds"]

    now = client.get(f"{V1}/projects/{pid}", headers=freelancer).json()
    assert not now["has_new_answers"] and now["next_step"]["text"] == "Send the brief to the client"
    first = client.get(f"{V1}/projects/{pid}/briefs", headers=freelancer).json()[-1]["id"]
    assert client.post(f"{V1}/brief/{first}/send", headers=freelancer).status_code == 409  # not the newest
    assert client.post(f"{V1}/brief/{bid}/send", headers=freelancer).json()["status"] == "sent"
    # What the client sees can no longer be changed, by any route.
    for method, path in (("PUT", f"/brief/{bid}"), ("PATCH", f"/projects/{pid}/briefs/{bid}")):
        res = client.request(method, V1 + path, json={"title": "Swapped", "status": "approved"}, headers=freelancer)
        assert res.status_code == 409
    assert client.patch(f"/api/briefs/{bid}", json={"title": "Swapped"}, headers=freelancer).status_code == 409

    decision = f"{portal}/brief/{bid}/decision"
    assert client.post(decision, json={"approver_name": "Asha", "decision": "changes_requested"}).status_code == 422
    assert client.post(decision, json={"approver_name": "Asha", "decision": "approved"}, headers=freelancer).status_code == 403
    state = client.post(decision, json={"approver_name": "Asha", "decision": "changes_requested", "comments": "Add pickup"}).json()
    assert state["brief"]["status"] == "changes_requested"
    assert card(client, freelancer)["next_step"]["waiting_on"] == "freelancer"
    state = client.post(decision, json={"approver_name": "Asha", "decision": "approved"}).json()
    assert [d["source"] for d in state["brief"]["decisions"]] == ["client_link", "client_link"]
    assert client.post(decision, json={"approver_name": "Asha", "decision": "rejected"}).status_code == 409
    assert client.put(f"{portal}/followups/question/{qid}", json={"answer": "x"}).status_code == 409
    assert client.get(f"{V1}/projects/{pid}/scope/approved", headers=freelancer).json()


def test_linked_client_account_is_the_only_one_who_can_decide(client: TestClient, freelancer, asha) -> None:
    pid, bid = analysed_project(client, freelancer)
    token = client.post(f"{V1}/brief/{bid}/send", headers=freelancer).json()["share_token"]
    portal = f"{V1}/public/portal/{token}"
    assert client.post(f"{portal}/claim").status_code == 401
    assert client.post(f"{portal}/claim", headers=freelancer).status_code == 403
    assert client.post(f"{portal}/claim", headers=asha).json()["is_client"]
    assert client.post(f"{portal}/claim", headers=sign_up(client, "Ravi", "client")).status_code == 409

    mine = card(client, asha)
    assert (mine["my_role"], mine["client_token"], mine["freelancer_name"]) == ("client", token, "Farah User")
    assert card(client, freelancer)["client_token"] is None
    assert client.get(f"{V1}/projects/{pid}/requirements", headers=asha).status_code == 403  # no workspace access

    body = {"approver_name": "Fake", "decision": "approved"}
    assert client.post(f"{portal}/brief/{bid}/decision", json=body).status_code == 403
    assert client.put(f"{V1}/public/discovery/{token}/answers/S01Q01", json={"options": ["a"]}).status_code == 403
    assert client.post(f"{V1}/brief/{bid}/approve", json=body, headers=freelancer).status_code == 403
    legacy = {"brief_version_id": bid, "approver_name": "Fake"}
    assert client.post(f"{V1}/projects/{pid}/approvals", json=legacy, headers=freelancer).status_code == 403
    assert client.post(f"/api/approvals?project_id={pid}", json=legacy, headers=freelancer).status_code == 403
    assert client.delete(f"{V1}/projects/{pid}/discovery/share", headers=freelancer).status_code == 409
    state = client.post(f"{portal}/brief/{bid}/decision", json=body, headers=asha).json()
    assert (state["brief"]["decisions"][0]["name"], state["brief"]["decisions"][0]["source"]) == ("Asha User", "client_account")


def test_client_builds_a_brief_and_shares_it_with_a_freelancer(client: TestClient, freelancer, asha) -> None:
    pid = client.post(f"{V1}/projects", json={"title": "Cakes", "client_name": "Asha"}, headers=asha).json()["id"]
    mine = card(client, asha)
    assert mine["next_step"] == {"step": "questions", "waiting_on": "client", "text": "Answer the project questions"}
    token = mine["client_token"]
    portal = f"{V1}/public/portal/{token}"
    assert client.post(f"{V1}/projects/{pid}/freelancer-invite", headers=asha).status_code == 409  # no brief yet
    fill(client, f"{V1}/public/discovery/{token}", SHOP, asha)
    client.post(f"{V1}/public/discovery/{token}/complete", headers=asha)
    assert client.get(portal, headers=asha).json()["can_run_analysis"]
    client.post(f"{V1}/projects/{pid}/workflow/run", headers=asha)
    state = client.get(portal, headers=asha).json()
    assert state["brief"] is None and state["scenarios"] and not state["can_invite"]  # follow-ups come first
    assert [s["key"] for s in state["steps"] if s["current"]] == ["followups"]
    client.post(f"{V1}/projects/{pid}/workflow/run", headers=asha)
    state = client.get(portal, headers=asha).json()
    assert state["brief"]["status"] == "sent" and state["can_invite"]
    assert client.get(f"{V1}/projects/{pid}/plan", headers=asha).status_code == 403
    assert client.get(f"{V1}/projects/{pid}/discovery/technical-notes", headers=asha).status_code == 403

    invite = client.post(f"{V1}/projects/{pid}/freelancer-invite", headers=asha).json()["invite_token"]
    assert client.get(f"{V1}/invites/{invite}").json()["project_title"] == "Cakes"
    assert client.get(portal).json()["invite_token"] is None
    assert client.post(f"{V1}/invites/{invite}/accept", headers=asha).status_code == 403
    assert client.get(f"{V1}/projects/{pid}/briefs", headers=freelancer).status_code == 403
    assert client.post(f"{V1}/invites/{invite}/accept", headers=freelancer).json() == {"project_id": pid}
    late = sign_up(client, "Late", "developer")
    assert client.post(f"{V1}/invites/{invite}/accept", headers=late).status_code == 404

    received = card(client, freelancer)
    assert received["my_role"] == "freelancer" and not received["is_owner"]
    assert client.get(f"{V1}/projects/{pid}/briefs", headers=freelancer).status_code == 200
    assert client.delete(f"{V1}/projects/{pid}", headers=freelancer).status_code == 403
    assert client.delete(f"/api/projects/{pid}", headers=freelancer).status_code == 403

    assert client.post(f"{V1}/projects/{pid}/plan", headers=freelancer).status_code == 409  # not approved yet
    bid = client.get(portal, headers=asha).json()["brief"]["id"]
    client.post(f"{portal}/brief/{bid}/decision", json={"approver_name": "Asha", "decision": "approved"}, headers=asha)
    plan = client.post(f"{V1}/projects/{pid}/plan", headers=freelancer).json()
    assert plan["plan"]["total_hours"] > 60 and not plan["plan"]["outdated"]
    scope = client.get(f"{V1}/projects/{pid}/scope/approved", headers=freelancer).json()
    assert sum(len(p["tasks"]) for p in plan["plan"]["phases"]) == len(scope)
    check = client.get(f"{V1}/projects/{pid}/feasibility", headers=freelancer).json()[0]
    assert plan["plan"]["total_weeks"] == check["estimated_weeks"]
    assert client.post(f"{V1}/projects/{pid}/plan", headers=freelancer).status_code == 200  # rebuild replaces it
    assert card(client, freelancer)["next_step"]["waiting_on"] is None
    assert [s["done"] for s in card(client, freelancer)["steps"]] == [True, True, True, True, False]

    assert client.delete(f"{V1}/projects/{pid}/freelancer", headers=freelancer).status_code == 204
    assert client.get(f"{V1}/projects", headers=freelancer).json() == []
    assert client.get(f"{V1}/projects/{pid}/briefs", headers=freelancer).status_code == 403


def test_client_never_gets_more_than_three_followups(client: TestClient, freelancer) -> None:
    pid = client.post(f"{V1}/projects", json={"title": "Shop", "client_name": "Asha"}, headers=freelancer).json()["id"]
    base = f"{V1}/projects/{pid}"
    fill(client, f"{base}/discovery", {**SHOP, "S02Q03": "b", "S09Q01": "not_sure", "S05Q07": "not_sure"}, freelancer)
    client.post(f"{base}/discovery/complete", headers=freelancer)

    def followups() -> tuple[list, list]:
        return tuple(client.get(f"{base}/{name}", headers=freelancer).json() for name in ("questions", "scenarios"))

    client.post(f"{base}/workflow/run", headers=freelancer)
    questions, scenarios = followups()
    assert (len(questions), len(scenarios)) == (2, 1) and scenarios[0]["risk_level"] == "high"

    token = client.post(f"{base}/followups/send", headers=freelancer).json()["share_token"]
    portal = f"{V1}/public/portal/{token}"
    client.put(f"{portal}/followups/question/{questions[0]['id']}", json={"answer": "Yes, by email"})
    client.put(f"{portal}/followups/scenario/{scenarios[0]['id']}", json={"answer": "Keep it"})
    for path in (f"{base}/workflow/run", f"{base}/workflow/run"):
        client.post(path, headers=freelancer)
        assert sum(map(len, followups())) == 3  # answered ones count, so no second round of three
    for path in ("/questions/generate", "/scenarios/analyze"):
        client.post(f"{V1}{path}", json={"project_id": pid}, headers=freelancer)
        qs, scs = followups()
        assert len(qs) <= 11 and len(scs) <= 2  # adaptive batch targets 10 MCQs plus kept items


def test_added_question_reaches_the_client_even_after_approval(client: TestClient, freelancer) -> None:
    pid, bid = analysed_project(client, freelancer)
    base = f"{V1}/projects/{pid}"
    token = client.post(f"{V1}/brief/{bid}/send", headers=freelancer).json()["share_token"]
    portal = f"{V1}/public/portal/{token}"
    assert client.get(portal).json()["followups"] == []  # AI questions wait until they are sent
    client.post(f"{portal}/brief/{bid}/decision", json={"approver_name": "Asha", "decision": "approved"})
    assert card(client, freelancer)["next_step"]["text"] == "Create the development plan"
    qid = client.post(f"{base}/questions", json={"question_text": "Which courier do you use?"}, headers=freelancer).json()["id"]
    state = client.get(portal).json()
    assert [q["question"] for q in state["followups"]] == ["Which courier do you use?"]
    assert state["next_step"]["text"] == "Answer 1 new question" and state["next_step"]["waiting_on"] == "client"
    answer = f"{portal}/followups/question/{qid}"
    assert client.put(answer, json={"answer": "Local courier"}).json()["next_step"]["waiting_on"] == "freelancer"
    assert client.put(answer, json={"answer": "Other"}).status_code == 409


def test_client_requests_a_change_and_decides_on_the_estimate(client: TestClient, freelancer, asha) -> None:
    pid, bid = analysed_project(client, freelancer)
    base = f"{V1}/projects/{pid}"
    token = client.post(f"{V1}/brief/{bid}/send", headers=freelancer).json()["share_token"]
    portal = f"{V1}/public/portal/{token}"
    ask = {"description": "Add a gift card page"}
    assert client.post(f"{portal}/changes", json=ask).status_code == 409  # nothing is approved yet
    client.post(f"{portal}/claim", headers=asha)
    client.post(f"{portal}/brief/{bid}/decision", json={"approver_name": "Asha", "decision": "approved"}, headers=asha)
    client.post(f"{base}/plan", headers=freelancer)
    assert client.post(f"{portal}/changes", json=ask).status_code == 403
    assert client.post(f"{portal}/changes", json=ask, headers=freelancer).status_code == 403
    assert client.post(f"{portal}/changes", json={"description": "    "}, headers=asha).status_code == 422
    state = client.post(f"{portal}/changes", json=ask, headers=asha).json()
    change = state["changes"][0]
    assert (change["status"], change["requested_by"]) == ("requested", "Asha User")
    step = card(client, freelancer)["next_step"]
    assert (step["text"], step["page"]) == ("Estimate 1 change the client asked for", "scope")

    edit, decide = f"{base}/scope/changes/{change['id']}", f"{portal}/changes/{change['id']}/decision"
    impact = {"impact_hours": 10, "impact_cost": 5000, "impact_timeline_days": 3}
    yes = {"decision": "approved", **impact}
    assert client.post(decide, json=yes, headers=asha).status_code == 409  # no estimate yet
    assert client.patch(edit, json={**impact, "status": "pending"}, headers=freelancer).status_code == 200
    for path in (edit, f"/api/scope/changes/{change['id']}"):
        assert client.patch(path, json={"status": "approved"}, headers=freelancer).status_code == 403
    assert card(client, asha)["next_step"]["text"] == "Decide on 1 change"
    assert client.post(decide, json={**yes, "impact_cost": 1}, headers=asha).status_code == 409  # not what was shown
    assert client.post(decide, json=yes, headers=asha).json()["changes"][0]["status"] == "approved"
    assert client.post(decide, json=yes, headers=asha).status_code == 409
    assert client.patch(edit, json={"impact_cost": 9}, headers=freelancer).status_code == 409
    scope = client.get(f"{base}/scope/approved", headers=freelancer).json()
    assert scope[-1]["scope_title"] == "Add a gift card page"
    assert client.get(f"{base}/plan", headers=freelancer).json()["plan"]["outdated"]
    assert card(client, freelancer)["next_step"]["text"].startswith("Rebuild the development plan")
    assert not client.post(f"{base}/plan", headers=freelancer).json()["plan"]["outdated"]


def test_client_sees_progress_but_not_hours(client: TestClient, freelancer, asha) -> None:
    pid, bid = analysed_project(client, freelancer)
    base = f"{V1}/projects/{pid}"
    token = client.post(f"{V1}/brief/{bid}/send", headers=freelancer).json()["share_token"]
    portal = f"{V1}/public/portal/{token}"
    client.post(f"{portal}/claim", headers=asha)
    assert client.get(portal).json()["progress"] == [] and not card(client, asha)["can_request_change"]
    client.post(f"{portal}/brief/{bid}/decision", json={"approver_name": "Asha", "decision": "approved"}, headers=asha)
    phases = client.post(f"{base}/plan", headers=freelancer).json()["plan"]["phases"]
    assert {p["status"] for p in phases} == {"todo"}

    url = f"{base}/plan/phases/{phases[0]['key']}"
    assert client.patch(url, json={"status": "done"}, headers=asha).status_code == 403
    assert client.patch(url, json={"status": "almost"}, headers=freelancer).status_code == 422
    assert client.patch(f"{base}/plan/phases/none", json={"status": "done"}, headers=freelancer).status_code == 404
    client.patch(url, json={"status": "in_progress"}, headers=freelancer)
    state = client.get(portal).json()
    assert set(state["progress"][0]) == {"key", "title", "done_when", "status", "changed_at"}  # no hours or weeks
    assert state["next_step"]["text"] == f"Work in progress: {phases[0]['title']}"
    texts = [e["text"] for e in card(client, asha)["activity"]]
    assert texts[0] == f"{phases[0]['title']}: work started" and "Asha User approved the brief" in texts

    for phase in phases:
        client.patch(f"{base}/plan/phases/{phase['key']}", json={"status": "done"}, headers=freelancer)
    done = card(client, asha)
    assert done["next_step"]["text"] == "All the work is finished." and all(s["done"] for s in done["steps"])
    # New scope keeps the progress, but opens the part that got more work.
    client.post(f"{base}/scope/approved", json={"scope_title": "Wishlist for shoppers"}, headers=freelancer)
    assert card(client, freelancer)["next_step"]["text"].startswith("Rebuild")
    rebuilt = client.post(f"{base}/plan", headers=freelancer).json()["plan"]
    assert not rebuilt["outdated"] and sorted({p["status"] for p in rebuilt["phases"]}) == ["done", "in_progress"]


def test_nobody_can_list_other_users(client: TestClient, freelancer, asha) -> None:
    assert client.get("/api/users", headers=freelancer).status_code == 404
    assert client.get("/api/users/me", headers=freelancer).json()["email"] == "farah@example.com"


def test_brief_pdf_handles_hindi_and_rupees(client: TestClient, freelancer) -> None:
    pid, _ = analysed_project(client, freelancer)
    text = "# दुकान\n\n## Budget\n- **Budget:** ₹1,50,000 से कम\n  > \"हमें ऑनलाइन ऑर्डर चाहिए\" 😀\n" + "- Long line of scope text. " * 200
    bid = client.post(f"{V1}/projects/{pid}/briefs", json={"title": "दुकान / \"Shop\"", "content_markdown": text, "status": "approved"}, headers=freelancer).json()
    assert bid["status"] == "draft"  # approval cannot be set by hand
    res = client.get(f"{V1}/brief/{bid['id']}/pdf", headers=freelancer)
    assert res.status_code == 200 and res.content.startswith(b"%PDF")
    assert res.headers["content-type"] == "application/pdf"
    assert client.get(f"{V1}/brief/{bid['id']}/pdf").status_code == 401
    assert client.get(f"{V1}/brief/{bid['id']}/pdf", headers=sign_up(client, "Eve", "developer")).status_code == 403


def test_planner_keeps_every_requirement_when_ai_drops_or_invents() -> None:
    class Fake(GeminiService):
        def __init__(self) -> None:
            super().__init__(api_key="test-key")

        def generate_json(self, prompt, schema):
            return _Plan.model_validate({"assignments": [
                {"number": 1, "phase": "extras", "task": "Connect the payment service."},
                {"number": 1, "phase": "launch", "task": "Repeated"}, {"number": 9, "phase": "core", "task": "Invented"},
            ]})

    out = PlannerAgent({"gemini": Fake()}).build_plan(PlannerInput(1, ["Pay online", "Order cakes"], {"payment_required": True}))
    tasks = {p["key"]: [t["requirement"] for t in p["tasks"]] for p in out.phases}
    assert tasks == {"design": [], "core": ["Order cakes"], "extras": ["Pay online"], "launch": []}
    assert out.source == "gemini" and out.total_hours == 110.4


def test_planner_sorts_requirements_without_ai() -> None:
    requirements = [
        "Payment failure: Let the customer retry", "Visual style: Clean and minimal", "Audit trail: Yes",
        "Account creation: Users register themselves", "After submission: Send a message",
    ]
    out = PlannerAgent({"gemini": GeminiService(api_key="")}).build_plan(PlannerInput(1, requirements))
    tasks = {p["key"]: [t["requirement"] for t in p["tasks"]] for p in out.phases}
    assert out.source == "rules"
    assert tasks == {
        "design": [requirements[1]], "core": requirements[3:], "extras": [requirements[0]], "launch": [requirements[2]],
    }
