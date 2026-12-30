"""Tests for the conditional question bank and branching engine."""

import random

import pytest

from app.services.discovery import engine
from app.services.discovery.engine import Answer, AnswerError, validate_answer, walk
from app.services.discovery.route import CLOSING, QUESTION_LIMIT, ROUTE
from app.services.discovery.facts import derive_facts, find_conflicts, technical_notes

INDEX = engine.question_index()


def _refs(cond):
    if cond is None:
        return
    if "q" in cond:
        yield cond["q"], cond.get("in") or cond.get("not_in")
    for child in [*cond.get("all", []), *cond.get("any", []), *([cond["not"]] if "not" in cond else [])]:
        yield from _refs(child)


def answer_all(choices: dict, default: str = "a") -> dict:
    """Walk to the end, using ``choices`` where given."""
    answers: dict = {}
    while (qid := walk(answers).next_id) is not None:
        key = choices.get(qid, default)
        detail = "text" if key == "other" else None
        answers[qid] = Answer((key,), detail)
    assert walk(answers).is_complete
    return answers


PORTFOLIO = {"S01Q01": "c", "S04Q01": "a", "S11Q03": "d", "S12Q03": "d"}
SHOP = {"S01Q01": "a", "S05Q01": "a"}


def test_bank_has_the_120_questions_plus_screening_questions() -> None:
    assert sum(not q["gate"] for q in INDEX.values()) == 120
    assert [q for q in INDEX if INDEX[q]["gate"]] == ["S06Q00", "S08Q00", "S09Q00"]


def test_conditions_only_use_earlier_questions_and_real_options() -> None:
    order = list(INDEX)
    for qset in engine.load_bank()["sets"]:
        for question in qset["questions"]:
            conds = [question["ask_if"]] + ([] if question["gate"] else [qset["entry_if"]])
            for cond in conds:
                for ref, keys in _refs(cond):
                    assert order.index(ref) < order.index(question["id"]), question["id"]
                    allowed = {o["key"] for o in INDEX[ref]["options"]} | {"other", "not_sure"}
                    assert set(keys) <= allowed


def test_first_option_decides_the_next_question() -> None:
    following = {key: walk({"S01Q01": Answer((key,), "x")}).next_id for key in "abcd"}
    assert following == {"a": "S05Q01", "b": "S06Q00", "c": "S04Q01", "d": "S01Q02"}


def test_each_kind_of_project_gets_its_own_questions() -> None:
    portfolio, shop, salon = answer_all(PORTFOLIO), answer_all(SHOP), answer_all({"S01Q01": "b"})
    assert {"S07Q02", "S12Q01"} <= set(portfolio) and not {"S05Q01", "S06Q00", "S02Q03"} & set(portfolio)
    assert {"S05Q02", "S05Q09", "S05Q07"} <= set(shop) and "S06Q00" not in shop
    assert {"S06Q01", "S06Q03", "S05Q01"} <= set(salon) and not {"S05Q02", "S05Q09"} & set(salon)
    assert "S06Q05" in answer_all({"S01Q01": "b", "S06Q01": "b"})  # a class has places, a person has times


def test_not_sure_does_not_open_conditional_branches() -> None:
    path = answer_all({**SHOP, "S05Q01": "not_sure"})
    assert not {"S05Q02", "S05Q03", "S05Q07"} & set(path) and "S04Q01" in path


def test_changing_an_early_answer_ignores_stale_answers() -> None:
    answers = answer_all(SHOP)
    before = walk(answers).active
    answers["S05Q01"] = Answer(("d",))
    path = walk(answers)
    assert path.active == ["S01Q01", "S05Q01"] and path.next_id == "S04Q01"
    assert "S05Q02" not in [i["question_id"] for i in engine.final_set(answers)]
    answers["S05Q01"] = Answer(("a",))
    assert walk(answers).active == before  # nothing was lost


def test_every_path_is_ten_questions_and_ends_with_budget_and_deadline() -> None:
    rng = random.Random(7)
    seen: set = set()
    for _ in range(1500):
        answers: dict = {}
        while (qid := walk(answers).next_id) is not None:
            question = INDEX[qid]
            keys = [o["key"] for o in question["options"]]
            keys += [] if question["gate"] else ["other"]
            keys += ["not_sure"] if question["allow_not_sure"] else []
            answers[qid] = Answer((rng.choice(keys),), "x")
        assert len(answers) == QUESTION_LIMIT == 10
        assert list(answers)[-2:] == CLOSING
        assert len(engine.final_set(answers)) == 10
        seen |= set(answers)
    assert seen == {qid for qid, _ in ROUTE} | set(CLOSING)  # no rule is dead


def test_route_only_uses_real_questions_and_options() -> None:
    for qid, condition in ROUTE:
        assert qid in INDEX
        for ref, keys in _refs(condition):
            assert set(keys) <= {o["key"] for o in INDEX[ref]["options"]} | {"other", "not_sure"}


@pytest.mark.parametrize(
    ("qid", "options", "detail", "message"),
    [
        ("S01Q01", ["z"], None, "Unknown option"),
        ("S01Q01", ["a", "b"], None, "Only one"),
        ("S01Q01", ["other"], " ", "describe"),
        ("S09Q01", ["a", "d"], None, "combined"),
        ("S11Q01", ["a"], "a lot", "number"),
        ("S11Q01", ["a"], "nan", "greater"),
        ("S11Q03", ["a"], "next month", "YYYY-MM-DD"),
        ("S06Q00", ["other"], "x", "Unknown option"),
        ("S99Q01", ["a"], None, "Unknown question"),
    ],
)
def test_invalid_answers_are_rejected(qid, options, detail, message) -> None:
    with pytest.raises(AnswerError, match=message):
        validate_answer(qid, options, detail)


def test_valid_answers_are_normalised() -> None:
    assert validate_answer("S11Q01", ["a"], "50,000").detail == "50000"
    assert validate_answer("S09Q01", ["a", "c"], None).options == ("a", "c")


def test_facts_conflicts_and_notes() -> None:
    answers = answer_all({**SHOP, "S11Q01": "a"})
    answers["S11Q01"] = Answer(("a",), "50000")
    facts = derive_facts(answers)
    assert facts["payment_required"] and not facts["booking_required"]
    assert facts["client_budget"] == 50000.0
    assert "Payments" in {n["area"] for n in technical_notes(facts)}
    conflicted = answer_all({"S05Q01": "d", "S04Q01": "c"})
    assert "no payment is part" in find_conflicts(conflicted)[0]["message"]
    portal = derive_facts(answer_all({"S01Q01": "d", "S04Q01": "d", "S06Q00": "b", "S02Q01": "c"}))
    assert portal["accounts_required"] and portal["stores_records"]
    brochure = technical_notes(derive_facts(answer_all(PORTFOLIO)))
    assert next(n for n in brochure if n["area"] == "Backend and database")["suggestion"] == "None"
