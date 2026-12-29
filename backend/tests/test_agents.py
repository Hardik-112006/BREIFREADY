"""Unit tests for the seven agents in rule-based mode."""

from datetime import date

from agents import (
    OrchestratorAgent,
    QuestionsAgent,
    RealityCheckAgent,
    RequirementAgent,
    ScenariosAgent,
    ScopeGuardAgent,
    ValidationAgent,
)
from agents.base import Source
from agents.orchestrator import OrchestratorInput
from agents.questions import QuestionsInput
from agents.reality_check import RealityCheckInput, weeks_until
from agents.requirement import ExtractedRequirementItem, RequirementInput
from agents.scenarios import ScenariosInput
from agents.scope_guard import ScopeGuardInput
from agents.validation import ValidationInput, find_quote


def test_requirement_agent_splits_messages_and_flags_vague_wording() -> None:
    out = RequirementAgent().extract_requirements(
        RequirementInput(1, "Hello there. We need online ordering. The site should be fast.")
    )
    assert [i.quote for i in out.confirmed] == ["We need online ordering."]
    assert [i.quote for i in out.unclear] == ["The site should be fast."]


def test_quote_matching_is_verbatim_and_word_bounded() -> None:
    sources = [Source("A", "Customers’ orders   must be tracked"), Source("B", "Yes")]
    assert find_quote("customers' orders must", sources).ref == "A"
    assert find_quote("orders must be track", sources) is None
    assert find_quote("orders", sources) is None  # one word proves nothing
    assert find_quote("Yes", sources).ref == "B"  # unless it is the whole answer
    assert find_quote("", sources) is None


def test_validation_downgrades_unsupported_requirements() -> None:
    sources = [Source("A", "We need a gallery"), Source("B", "Undecided", open_reason="Not decided.")]
    items = [
        ExtractedRequirementItem("ok", "", "confirmed", quote="need a gallery"),
        ExtractedRequirementItem("invented", "", "confirmed", quote="we need a blog"),
        ExtractedRequirementItem("open", "", "confirmed", quote="Undecided"),
    ]
    out = ValidationAgent().validate_evidence(ValidationInput(1, items=items, sources=sources))
    assert [i.category for i in out.items] == ["confirmed", "unclear", "unclear"]
    assert out.items[1].quote == ""
    assert out.downgraded == 2


def test_vague_words_and_contradictions() -> None:
    agent = ValidationAgent()
    assert agent.detect_vague_words("A fast site") == ["fast"]
    assert agent.detect_vague_words("We serve breakfast") == []
    found = agent.detect_contradictions(["Launch within 6 weeks", "We want it in 3 months"])
    assert len(found) == 1
    assert agent.detect_contradictions(["Launch within 6 weeks", "yes, within 6 weeks"]) == []


def test_questions_are_ranked_deduplicated_and_not_repeated() -> None:
    out = QuestionsAgent().generate_questions(
        QuestionsInput(
            1,
            unclear_requirements=["Languages: Two"],
            open_items=[{"topic": "Languages", "question": "Which languages?", "answer": "", "open_reason": "x"},
                        {"topic": "Users", "question": "Who?", "answer": "", "open_reason": "x"}],
            conflicts=["A versus B."], already_asked=["Who?"],
        )
    )
    assert [q.rank_order for q in out.questions] == [1, 2]
    assert out.questions[0].question_text.startswith("A versus B.")
    assert out.questions[1].question_text == "Which languages?"


def test_declined_and_later_answers_never_become_scope() -> None:
    def answer(ref, topic, text, reason=None):
        return Source(ref, text, kind="answer", topic=topic, set_id=ref[:3], open_reason=reason)

    out = RequirementAgent().extract_requirements(RequirementInput(1, "", sources=[
        answer("S08Q08", "File uploads", "No uploads"),
        answer("S04Q06", "Later-phase features", "Advanced reports / analytics"),
        answer("S11Q01", "Build budget", "A fixed amount"),
        answer("S10Q10", "Incident contact", "Not decided", "The client has not decided this yet."),
        answer("S05Q03", "Payment methods", "Debit or credit cards"),
    ]))
    assert [i.title for i in out.items] == ["Payment methods: Debit or credit cards", "Incident contact: Not decided"]


def test_missing_detail_is_asked_for_directly() -> None:
    out = QuestionsAgent().generate_questions(QuestionsInput(1, open_items=[
        {"topic": "Refund rule", "question": "What refund rule should apply?", "answer": "x",
         "open_reason": "Detail missing: State your refund policy."}]))
    assert out.questions[0].question_text == "Refund rule: State your refund policy."


def test_scenarios_follow_facts() -> None:
    agent = ScenariosAgent()
    paid = agent.generate_scenarios(ScenariosInput(1, "s", facts={"payment_required": True})).scenarios
    assert {s.edge_case_category for s in paid} == {"payments", "duplicates"}
    assert all(len(s.available_options) >= 2 for s in paid)
    assert agent.generate_scenarios(ScenariosInput(1, "s", facts={"info_only": True})).scenarios == []


def test_reality_check_is_deterministic_and_compares_budget() -> None:
    facts = {"payment_required": True}
    run = lambda **kw: RealityCheckAgent().suggest_tradeoffs(RealityCheckInput(1, facts=facts, hourly_rate=100, **kw))
    out = run()
    assert out.estimated_hours == round((60 + 32) * 1.2, 1)
    assert out.estimated_budget == 11040.0
    assert (out.budget_assessment, out.feasibility_score) == ("unknown", 50.0)
    assert sum(b["hours"] for b in out.breakdown) == out.estimated_hours
    assert run(client_budget=11040).budget_assessment == "feasible"
    assert run(client_budget=9000).budget_assessment == "tight"
    assert run(client_budget=1000).budget_assessment == "at_risk"
    assert run(client_timeline_weeks=0).timeline_assessment == "at_risk"
    assert weeks_until("2027-01-15", today=date(2027, 1, 1)) == 2
    assert weeks_until("2020-01-01") == 0


def test_scope_guard_separates_covered_from_new_work() -> None:
    agent = ScopeGuardAgent()
    scope = ["Payment methods: UPI and cards", "Booking calendar"]
    covered = agent.detect_scope_changes(ScopeGuardInput(1, scope, "Please add payment by cards"))
    assert (covered.is_out_of_scope, covered.impact_hours) == (False, 0.0)
    assert covered.matched_scope_item == scope[0]
    new = agent.detect_scope_changes(ScopeGuardInput(1, scope, "Build an Android mobile app", hourly_rate=10))
    assert new.is_out_of_scope and new.impact_cost == new.impact_hours * 10 > 0


def test_orchestrator_runs_end_to_end_without_ai() -> None:
    out = OrchestratorAgent().process_request(OrchestratorInput(1, "We need online ordering."))
    assert out.status == "completed"
    assert out.summary["source"] == "rules"
    assert out.summary["counts"]["confirmed"] == 1
