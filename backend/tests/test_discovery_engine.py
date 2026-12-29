"""Tests for the conditional question bank and branching engine."""

import random

import pytest

from app.services.discovery import engine
from app.services.discovery.engine import Answer, AnswerError, validate_answer, walk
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


PORTFOLIO = {
    "S02Q01": "a", "S02Q03": "a", "S03Q01": "a", "S03Q04": "a", "S03Q06": "d", "S03Q07": "d",
    "S04Q01": "a", "S04Q03": "b", "S04Q07": "a", "S08Q00": "b", "S09Q00": "b", "S11Q03": "d", "S12Q03": "d",
}
SHOP = {"S04Q01": "c", "S02Q01": "d", "S05Q01": "a", "S06Q00": "b"}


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


def test_answers_narrow_the_path() -> None:
    portfolio, shop = answer_all(PORTFOLIO), answer_all(SHOP)
    asked = {qid[:3] for qid in portfolio}
    assert not any(q.startswith("S05") for q in portfolio)
    assert [q for q in portfolio if q[:3] in ("S06", "S08", "S09")] == ["S08Q00", "S09Q00"]
    assert not {"S02Q04", "S02Q05", "S02Q09"} & set(portfolio)
    assert "S05" not in asked and len(portfolio) < 70 < len(shop) < 123
    assert "S05Q03" in shop and "S06Q01" not in shop


def test_booking_answer_opens_booking_set_without_screening() -> None:
    path = answer_all({"S03Q01": "c", "S04Q01": "d"})
    assert "S06Q01" in path and "S06Q00" not in path


def test_not_sure_does_not_open_conditional_branches() -> None:
    path = answer_all({**SHOP, "S05Q01": "not_sure"})
    assert "S05Q02" not in path and "S05Q09" in path


def test_changing_an_early_answer_ignores_stale_answers() -> None:
    answers = answer_all(SHOP)
    assert "S05Q03" in walk(answers).active
    answers["S05Q01"] = Answer(("d",))
    path = walk(answers)
    assert "S05Q03" in path.skipped and "S05Q03" not in path.active
    assert "S05Q03" not in [i["question_id"] for i in engine.final_set(answers)]


def test_random_walks_always_finish_and_partition_the_bank() -> None:
    rng = random.Random(7)
    seen: set = set()
    for _ in range(150):
        answers: dict = {}
        ruled_out = 0
        while (qid := walk(answers).next_id) is not None:
            question = INDEX[qid]
            keys = [o["key"] for o in question["options"]]
            keys += [] if question["gate"] else ["other"]
            keys += ["not_sure"] if question["allow_not_sure"] else []
            answers[qid] = Answer((rng.choice(keys),), "x")
            path = walk(answers)
            assert len(path.active) + len(path.pending) + len(path.skipped) == 123
            assert len(path.skipped) >= ruled_out  # answering only ever narrows
            ruled_out = len(path.skipped)
        assert walk(answers).is_complete
        seen |= set(answers)
        final = engine.final_set(answers)
        assert len(final) == len(answers)
    assert seen == set(INDEX)  # every question is reachable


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
    conflicted = answer_all({**PORTFOLIO, "S02Q03": "b"})
    assert "account is required" in find_conflicts(conflicted)[0]["message"]
    brochure = technical_notes(derive_facts(answer_all(PORTFOLIO)))
    assert next(n for n in brochure if n["area"] == "Backend and database")["suggestion"] == "None"
