"""Skeleton interface tests for all seven BriefReady agent modules."""

from agents import (
    OrchestratorAgent,
    QuestionsAgent,
    RealityCheckAgent,
    RequirementAgent,
    ScenariosAgent,
    ScopeGuardAgent,
    ValidationAgent,
)
from agents.orchestrator import OrchestratorInput
from agents.questions import QuestionsInput
from agents.reality_check import RealityCheckInput
from agents.requirement import RequirementInput
from agents.scenarios import ScenariosInput
from agents.scope_guard import ScopeGuardInput
from agents.validation import ValidationInput


def test_seven_agent_skeleton_interfaces() -> None:
    orchestrator = OrchestratorAgent()
    assert orchestrator.process_request(OrchestratorInput(1, "req")).status == "placeholder"
    assert orchestrator.coordinate_agents(1, "req")["status"] == "placeholder"
    assert orchestrator.assemble_brief(1, {})["status"] == "placeholder"

    req_agent = RequirementAgent()
    assert req_agent.extract_requirements(RequirementInput(1, "req")).status == "placeholder"
    assert set(req_agent.classify_requirements([]).keys()) == {"confirmed", "unclear", "missing"}
    assert req_agent.structure_requirements(1, [])["status"] == "placeholder"

    val_agent = ValidationAgent()
    assert val_agent.validate_evidence(ValidationInput(1, "req")).status == "placeholder"
    assert val_agent.detect_vague_words("fast") == []
    assert val_agent.detect_contradictions([]) == []
    assert val_agent.calculate_requirement_score(2, 4) == 50.0

    q_agent = QuestionsAgent()
    assert q_agent.generate_questions(QuestionsInput(1)).status == "placeholder"
    assert q_agent.rank_questions([]) == []
    assert q_agent.process_client_answers(1, {})["status"] == "placeholder"

    sc_agent = ScenariosAgent()
    assert sc_agent.identify_edge_cases("summary", []) == []
    assert sc_agent.generate_scenarios(ScenariosInput(1, "summary")).status == "placeholder"
    assert sc_agent.process_scenario_answers(1, {})["status"] == "placeholder"

    rc_agent = RealityCheckAgent()
    assert rc_agent.evaluate_budget(1000.0, 3)["advisory_only"] is True
    assert rc_agent.evaluate_timeline(4, 3)["advisory_only"] is True
    assert rc_agent.evaluate_features(["auth"])["advisory_only"] is True
    assert rc_agent.suggest_tradeoffs(RealityCheckInput(1)).status == "placeholder"

    sg_agent = ScopeGuardAgent()
    assert sg_agent.track_approved_scope(1, [])["status"] == "placeholder"
    assert sg_agent.detect_scope_changes(ScopeGuardInput(1)).status == "placeholder"
    assert sg_agent.calculate_impact("extra")["status"] == "placeholder"
    assert sg_agent.process_scope_approval(1, "approved")["status"] == "placeholder"
