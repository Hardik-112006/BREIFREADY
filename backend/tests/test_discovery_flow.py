"""End-to-end tests: questionnaire -> AI analysis -> brief -> approval."""

from fastapi.testclient import TestClient
import pytest

from agents.questions import _Questions
from agents.reality_check import _Tradeoffs
from agents.requirement import _Requirements
from agents.scenarios import _Scenarios
from app.main import app as fastapi_app
from app.services.gemini_service import GeminiError, GeminiService, get_gemini_service
from tests.test_discovery_engine import PORTFOLIO, SHOP

V1 = "/api/v1"


class FakeGemini(GeminiService):
    """Configured Gemini with canned answers that also records its prompts."""

    def __init__(self, fail: bool = False) -> None:
        super().__init__(api_key="test-key")
        self.fail, self.prompts = fail, {}

    def generate_json(self, prompt, schema):
        self.prompts[schema] = prompt
        if self.fail:
            raise GeminiError("Gemini request failed (error 429).")
        base = {"priority": "high", "confidence": 0.9, "description": "d"}
        data = {
            _Requirements: {"requirements": [
                {**base, "title": "Online payment", "category": "confirmed",
                 "quote": "Yes, pay online before fulfilment", "source_ref": "S05Q01"},
                {**base, "title": "Loyalty points", "category": "confirmed",
                 "quote": "We want loyalty points", "source_ref": "S05Q01"},
            ]},
            _Questions: {"questions": [{"question_text": "Which stock limit?", "rationale": "r", "impact": "high"}]},
            _Scenarios: {"scenarios": [
                {"title": "Late payment", "scenario_prompt": "What if it is late?", "edge_case_category": "Payments",
                 "options": ["Wait", "Cancel"], "risk_level": "high"},
                {"title": "Bad", "scenario_prompt": "Only one option", "edge_case_category": "x",
                 "options": ["One"], "risk_level": "low"},
            ]},
            _Tradeoffs: {"recommendations": ["Move reports to phase two."]},
        }[schema]
        return schema.model_validate(data)


@pytest.fixture()
def pid(client: TestClient, auth_headers) -> int:
    res = client.post(f"{V1}/projects", json={"title": "Bakery", "client_name": "Asha"}, headers=auth_headers)
    return res.json()["id"]


def use_gemini(fake: GeminiService) -> None:
    fastapi_app.dependency_overrides[get_gemini_service] = lambda: fake


def fill(client: TestClient, base: str, choices: dict, headers=None) -> dict:
    """Answer questions one by one through the API until none are left."""
    state = client.get(base, headers=headers).json()
    while question := state["next_question"]:
        qid = question["id"]
        body = {"options": [choices.get(qid, "a")]}
        spec = question["detail"]
        if spec and body["options"][0] in spec["options"]:
            body["detail"] = {"amount": "150000", "date": "2030-01-31", "text": "Agreed detail"}[spec["type"]]
        res = client.put(f"{base}/answers/{qid}", json=body, headers=headers)
        assert res.status_code == 200, res.text
        state = res.json()
    return state


def test_questionnaire_to_approved_brief(client: TestClient, auth_headers, pid) -> None:
    base = f"{V1}/projects/{pid}/discovery"
    assert client.post(f"{V1}/requirements/analyze", json={"project_id": pid}, headers=auth_headers).status_code == 409

    first = client.put(f"{base}/answers/S01Q01", json={"options": ["a"], "detail": "Cakes"}, headers=auth_headers).json()
    assert first["next_question"]["id"] == "S05Q01"
    assert first["next_question"]["guidance"]
    # not finished: neither completing nor analysing is allowed, nor jumping ahead
    assert client.post(f"{base}/complete", headers=auth_headers).status_code == 409
    assert client.post(f"{V1}/requirements/analyze", json={"project_id": pid}, headers=auth_headers).status_code == 409
    assert client.put(f"{base}/answers/S11Q01", json={"options": ["a"]}, headers=auth_headers).status_code == 409
    assert client.put(f"{base}/answers/S77Q01", json={"options": ["a"]}, headers=auth_headers).status_code == 404

    state = fill(client, base, SHOP, auth_headers)
    assert state["is_complete"] and state["progress"] == {"total": 10, "answered": 10, "percent": 100}
    assert client.post(f"{base}/complete", headers=auth_headers).json()["status"] == "completed"

    fake = FakeGemini()
    use_gemini(fake)
    run = client.post(f"{V1}/requirements/analyze", json={"project_id": pid}, headers=auth_headers).json()
    assert run["source"] == "gemini"
    assert run["downgraded_without_evidence"] == 1

    # the AI received exactly the narrowed set, and nothing that was ruled out
    final = client.get(f"{base}/final-set", headers=auth_headers).json()["items"]
    prompt = fake.prompts[_Requirements]
    assert all(f'"ref": "{i["question_id"]}"' in prompt for i in final)
    assert '"ref": "S06' not in prompt

    reqs = {r["title"]: r for r in client.get(f"{V1}/projects/{pid}/requirements", headers=auth_headers).json()}
    assert reqs["Online payment"]["category"] == "confirmed"
    assert reqs["Loyalty points"]["category"] == "unclear"  # invented quote
    evidence = client.get(f"{V1}/projects/{pid}/evidence", headers=auth_headers).json()
    assert [(e["requirement_id"], e["source_reference"]) for e in evidence] == [(reqs["Online payment"]["id"], "S05Q01")]
    scenarios = client.get(f"{V1}/projects/{pid}/scenarios", headers=auth_headers).json()
    assert [s["title"] for s in scenarios] == ["Late payment"]
    check = client.get(f"{V1}/projects/{pid}/feasibility", headers=auth_headers).json()[0]
    assert check["client_budget"] == 150000 and check["recommendations"] == "Move reports to phase two."

    brief = client.post(f"{V1}/brief/generate", json={"project_id": pid}, headers=auth_headers)
    assert brief.status_code == 201
    text = brief.json()["content_markdown"]
    assert '"Yes, pay online before fulfilment" (S05Q01)' in text
    assert "Loyalty points (unclear)" in text and "150000" in text
    bid = brief.json()["id"]
    assert client.get(f"{V1}/brief/{bid}", headers=auth_headers).json()["version_number"] == 1
    edit = client.put(f"{V1}/brief/{bid}", json={"title": "Cake shop", "status": "approved"}, headers=auth_headers).json()
    assert (edit["title"], edit["status"]) == ("Cake shop", "draft")  # status only changes through approval
    ok = client.post(f"{V1}/brief/{bid}/approve", json={"approver_name": "Asha"}, headers=auth_headers)
    assert ok.status_code == 201
    assert client.put(f"{V1}/brief/{bid}", json={"title": "Changed"}, headers=auth_headers).status_code == 409
    scope = client.get(f"{V1}/projects/{pid}/scope/approved", headers=auth_headers).json()
    assert [s["scope_title"] for s in scope] == ["Online payment"]


def test_rules_are_used_and_reported_when_gemini_fails(client: TestClient, auth_headers, pid) -> None:
    base = f"{V1}/projects/{pid}/discovery"
    fill(client, base, {**SHOP, "S05Q09": "d", "S09Q01": "not_sure"}, auth_headers)
    client.post(f"{base}/complete", headers=auth_headers)
    use_gemini(FakeGemini(fail=True))
    run = client.post(f"/api/workflow/run?project_id={pid}", headers=auth_headers).json()
    assert run["summary"]["source"] == "rules"
    assert "429" in run["summary"]["ai_errors"]["RequirementAgent"]
    assert run["brief_id"]
    reqs = client.get(f"/api/requirements?project_id={pid}", headers=auth_headers).json()
    assert next(r for r in reqs if r["title"] == "Automated messages")["category"] == "missing"
    questions = [q["question_text"] for q in client.get(f"/api/questions?project_id={pid}", headers=auth_headers).json()]
    assert "Should the product send messages to users after an action?" in questions
    brief = client.get(f"/api/brief/{run['brief_id']}", headers=auth_headers).json()["content_markdown"]
    confirmed = brief.split("## Confirmed requirements")[1].split("\n## ")[0]
    assert "Payment methods: UPI / QR / UPI Intent** (S05Q03)" in confirmed
    assert "No staff-side order management" not in confirmed
    assert "No staff-side order management" in brief.split("## Not needed")[1].split("\n## ")[0]
    # every confirmed requirement passes the independent evidence check
    check = client.post("/api/requirements/validate", json={"project_id": pid}, headers=auth_headers).json()
    assert check["issues"] == []


def test_rerun_keeps_human_work(client: TestClient, auth_headers, pid) -> None:
    client.post(f"{V1}/projects/{pid}/requests", json={"raw_content": "We need online ordering."}, headers=auth_headers)
    run = lambda: client.post(f"{V1}/requirements/analyze", json={"project_id": pid}, headers=auth_headers)
    listing = lambda name: client.get(f"{V1}/projects/{pid}/{name}", headers=auth_headers).json()
    assert run().status_code == 200
    req, scenario = listing("requirements")[0], listing("scenarios")[0]
    client.patch(f"{V1}/projects/{pid}/requirements/{req['id']}", json={"priority": "critical"}, headers=auth_headers)
    client.patch(f"{V1}/projects/{pid}/scenarios/{scenario['id']}", json={"client_decision": "Keep only the first one"}, headers=auth_headers)
    assert run().status_code == 200
    assert run().status_code == 200
    again = listing("requirements")
    assert [r["priority"] for r in again if r["title"] == req["title"]] == ["critical"]
    assert len([r for r in again if "Same request" in r["title"]]) == 1  # the decision became a requirement
    assert [s["client_decision"] for s in listing("scenarios")] == ["Keep only the first one"]
    assert any(e["requirement_id"] == req["id"] for e in listing("evidence"))
    assert len(listing("feasibility")) == 1


def test_client_link_flow_and_limits(client: TestClient, auth_headers, pid) -> None:
    base = f"{V1}/projects/{pid}/discovery"
    token = client.post(f"{base}/share", headers=auth_headers).json()["share_token"]
    assert client.post(f"{base}/share", headers=auth_headers).json()["share_token"] == token
    public = f"{V1}/public/discovery/{token}"
    state = client.get(public).json()
    assert state["project_title"] == "Bakery"
    assert not {"share_token", "conflicts", "open_items", "project_id"} & set(state)
    assert "guidance" not in state["next_question"]

    state = fill(client, public, PORTFOLIO)
    assert "guidance" not in state["answered"][0]
    assert client.post(f"{public}/complete").json()["status"] == "completed"
    assert client.put(f"{public}/answers/S01Q01", json={"options": ["b"]}).status_code == 409

    # the freelancer can still correct an answer, which re-opens the questionnaire
    edited = client.put(f"{base}/answers/S04Q01", json={"options": ["c"]}, headers=auth_headers).json()
    assert edited["status"] == "in_progress" and not edited["is_complete"]
    assert edited["next_question"]["id"].startswith("S05")

    assert client.delete(f"{base}/share", headers=auth_headers).status_code == 204
    assert client.get(public).status_code == 404
    assert client.get(f"{V1}/public/discovery/None").status_code == 404


def test_scope_change_understanding_and_tool_endpoints(client: TestClient, auth_headers, pid) -> None:
    post = lambda path, **body: client.post(f"/api{path}", json={"project_id": pid, **body}, headers=auth_headers)
    assert post("/understanding-score").json()["score"] == 0.0
    assert post("/reality-check").status_code == 409
    client.post(f"/api/requests?project_id={pid}", json={"raw_content": "We need online ordering. It should be fast."}, headers=auth_headers)
    assert post("/requirements/analyze").status_code == 200
    score = post("/understanding-score").json()
    assert 0 < score["score"] < 100
    assert score["comparison"][0]["status"] == "unclear"
    assert post("/questions/generate").json()["items"]
    assert post("/scenarios/analyze").json()["items"]
    check = post("/reality-check", client_budget=100, client_timeline_weeks=1, hourly_rate=50).json()
    assert check["budget_assessment"] == "at_risk" and check["advisory_only"] is True
    change = post("/scope/analyze", change_description="Add a mobile app", save=True).json()
    assert change["is_out_of_scope"] and change["change_id"]
    rid = client.get(f"/api/requirements?project_id={pid}", headers=auth_headers).json()[0]["id"]
    assert client.get(f"/api/requirements/{rid}", headers=auth_headers).json()["id"] == rid


def test_documented_api_list_is_registered() -> None:
    paths = fastapi_app.openapi()["paths"]
    for method, path in [
        ("post", "/api/auth/register"), ("post", "/api/auth/login"), ("post", "/api/projects"),
        ("get", "/api/projects"), ("post", "/api/requirements/analyze"),
        ("get", "/api/requirements/{requirement_id}"), ("post", "/api/requirements/validate"),
        ("post", "/api/questions/generate"), ("post", "/api/scenarios/analyze"), ("post", "/api/reality-check"),
        ("post", "/api/scope/analyze"), ("post", "/api/understanding-score"), ("post", "/api/brief/generate"),
        ("put", "/api/brief/{brief_id}"), ("post", "/api/brief/{brief_id}/approve"), ("get", "/api/brief/{brief_id}"),
    ]:
        assert method in paths[path], path


def test_other_users_and_anonymous_are_blocked(client: TestClient, auth_headers, pid) -> None:
    client.post(f"{V1}/projects/{pid}/requests", json={"raw_content": "We need online ordering."}, headers=auth_headers)
    client.post(f"{V1}/workflow/run?project_id={pid}", headers=auth_headers)
    bid = client.get(f"{V1}/projects/{pid}/briefs", headers=auth_headers).json()[0]["id"]
    rid = client.get(f"{V1}/projects/{pid}/requirements", headers=auth_headers).json()[0]["id"]
    token = client.post(
        f"{V1}/auth/register",
        json={"email": "b@briefready.dev", "full_name": "User B", "password": "StrongPassword123!", "role": "developer"},
    ).json()["access_token"]
    other = {"Authorization": f"Bearer {token}"}
    calls = [("GET", f"/projects/{pid}/discovery{s}", None) for s in ("", "/final-set", "/technical-notes")]
    calls += [("POST", f"/projects/{pid}/discovery/share", None), ("DELETE", f"/projects/{pid}/discovery/share", None),
              ("POST", f"/projects/{pid}/discovery/complete", None),
              ("PUT", f"/projects/{pid}/discovery/answers/S01Q01", {"options": ["a"]}),
              ("GET", f"/brief/{bid}", None), ("PUT", f"/brief/{bid}", {"title": "Hacked"}),
              ("POST", f"/brief/{bid}/approve", {"approver_name": "Evil"}), ("GET", f"/requirements/{rid}", None)]
    calls += [("POST", p, {"project_id": pid, "change_description": "abc"}) for p in (
        "/requirements/analyze", "/requirements/validate", "/questions/generate", "/scenarios/analyze",
        "/reality-check", "/scope/analyze", "/understanding-score", "/brief/generate")]
    for method, path, body in calls:
        assert client.request(method, V1 + path, json=body, headers=other).status_code == 403, path
        assert client.request(method, V1 + path, json=body).status_code == 401, path
