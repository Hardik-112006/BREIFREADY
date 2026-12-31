"""Adaptive 10-question fuzzy relevance and conditional branching MCQ engine."""

from difflib import SequenceMatcher
import json
import re
from typing import Any, Dict, List, Optional, Tuple
import uuid

from sqlalchemy.orm import Session

from agents.questions import QuestionsAgent, QuestionsInput
from app.models.project import Project, ProjectRequest
from app.models.requirement import Question, Requirement, Scenario
from app.services.discovery.engine import load_bank, question_index
from app.services.gemini_service import GeminiService

TARGET_BATCH_SIZE = 10
_TOKEN_RE = re.compile(r"[a-z0-9]{3,}")
_STOPWORDS = {
    "the", "and", "for", "with", "that", "this", "from", "your", "you", "will",
    "have", "what", "which", "how", "should", "need", "want", "can", "are", "into",
}

# Domain keyword boosts so e-commerce, portfolio, hospital, SaaS, etc. get tailored sets
_DOMAIN_BOOSTS = {
    "ecommerce": (
        {"shop", "store", "clothing", "product", "products", "cart", "checkout", "order", "orders", "payment", "delivery", "shipping", "upi", "cod", "refund"},
        {"S04", "S06", "S07", "S08"},
    ),
    "portfolio": (
        {"portfolio", "gallery", "resume", "cv", "showcase", "projects", "blog", "contact", "freelance", "designer", "photographer"},
        {"S02", "S03", "S09", "S10"},
    ),
    "healthcare": (
        {"hospital", "clinic", "patient", "patients", "doctor", "doctors", "appointment", "appointments", "medical", "prescription", "ehr", "lab", "billing"},
        {"S04", "S05", "S08", "S10"},
    ),
}


def _tokens(text: str) -> set[str]:
    return {t for t in _TOKEN_RE.findall((text or "").lower()) if t not in _STOPWORDS}


def _fuzzy_similarity(a: str, b: str) -> float:
    ta, tb = _tokens(a), _tokens(b)
    if not ta or not tb:
        return 0.0
    jaccard = len(ta & tb) / max(1, len(ta | tb))
    overlap = len(ta & tb) / max(1, min(len(ta), len(tb)))
    seq = SequenceMatcher(None, a[:160].lower(), b[:160].lower()).ratio()
    return max(jaccard, overlap * 0.85, seq * 0.6)


def _project_context(db: Session, project: Project) -> Dict[str, Any]:
    requests = db.query(ProjectRequest).filter(ProjectRequest.project_id == project.id).all()
    reqs = db.query(Requirement).filter(Requirement.project_id == project.id).all()
    scenarios = db.query(Scenario).filter(Scenario.project_id == project.id).all()
    questions = db.query(Question).filter(Question.project_id == project.id).all()

    raw_text = "\n".join(
        [project.title, project.summary or "", *(r.raw_content for r in requests)]
    )
    return {
        "raw_text": raw_text,
        "raw_tokens": _tokens(raw_text),
        "confirmed": [r for r in reqs if r.category == "confirmed"],
        "unclear": [r for r in reqs if r.category == "unclear"],
        "missing": [r for r in reqs if r.category == "missing"],
        "scenarios": scenarios,
        "answered": [q for q in questions if (q.answer_text or "").strip()],
    }


def _extract_parent_condition(ask_if: Optional[dict]) -> Tuple[Optional[str], Optional[str]]:
    """Extract (parent_bank_id, expected_keys_csv) from a simple ask_if dict."""
    if not ask_if or not isinstance(ask_if, dict):
        return None, None
    if "q" in ask_if and "in" in ask_if:
        return ask_if["q"], "|".join(str(k) for k in ask_if["in"])
    if "all" in ask_if and ask_if["all"]:
        return _extract_parent_condition(ask_if["all"][0])
    if "any" in ask_if and ask_if["any"]:
        return _extract_parent_condition(ask_if["any"][0])
    return None, None


def _score_bank_question(q: Dict[str, Any], ctx: Dict[str, Any]) -> Tuple[float, Optional[int]]:
    """Compute fuzzy relevance score (0..10+) and best matching unclear/missing requirement ID."""
    q_surface = f"{q['text']} {q.get('topic', '')} {q.get('set_title', '')} " + " ".join(
        o.get("label", "") for o in q.get("options", [])
    )
    score = _fuzzy_similarity(q_surface, ctx["raw_text"]) * 4.0

    # Domain set boost
    for _, (keywords, set_ids) in _DOMAIN_BOOSTS.items():
        if ctx["raw_tokens"] & keywords and q["set_id"] in set_ids:
            score += 2.0

    best_req_id: Optional[int] = None
    best_req_sim = 0.0
    for req in [*ctx["missing"], *ctx["unclear"]]:
        sim = _fuzzy_similarity(q_surface, f"{req.title} {req.description or ''}")
        if sim > 0.2:
            weight = 4.5 if req.category == "missing" else 3.5
            if req.priority in ("critical", "high"):
                weight += 1.5
            score += sim * weight
            if sim > best_req_sim:
                best_req_sim = sim
                best_req_id = req.id

    for sc in ctx["scenarios"]:
        sim = _fuzzy_similarity(q_surface, f"{sc.title} {sc.scenario_prompt}")
        if sim > 0.2:
            score += sim * 2.5

    # Penalize questions already clearly answered in confirmed requirements
    for req in ctx["confirmed"]:
        if _fuzzy_similarity(q["text"], req.title) >= 0.72:
            score -= 3.0

    return score, best_req_id


def _requirement_mcq_fallback(req: Requirement, rank: int, batch_id: str) -> Dict[str, Any]:
    """Turn an unclear/missing project requirement into a structured MCQ when no bank item fits."""
    title_l = req.title.lower()
    if any(w in title_l for w in ("design", "style", "modern", "theme", "ui", "look")):
        options = [
            {"key": "a", "label": "Minimalistic (neutral palette, clean typography, subtle animations)"},
            {"key": "b", "label": "Bold & editorial (high contrast, large imagery)"},
            {"key": "c", "label": "Corporate & classic (structured cards, brand colours)"},
        ]
    elif any(w in title_l for w in ("fast", "speed", "performance", "load")):
        options = [
            {"key": "a", "label": "Standard web speed (under 2s page load, up to 500 daily users)"},
            {"key": "b", "label": "High concurrency (under 500ms API, 5,000+ daily users)"},
        ]
    else:
        options = [
            {"key": "a", "label": "Include in initial MVP launch"},
            {"key": "b", "label": "Defer to Phase 2 after launch"},
            {"key": "c", "label": "Not needed for this project"},
        ]
    return {
        "requirement_id": req.id,
        "question_text": f"Clarify requirement: {req.title}",
        "rationale": req.description or "Needed to confirm scope and acceptance criteria.",
        "rank_order": rank,
        "bank_question_id": None,
        "multi_select": False,
        "allow_other": True,
        "is_required": True,
        "options": json.dumps(options),
        "batch_id": batch_id,
        "parent_bank_id": None,
        "condition_expected_answer": None,
        "score": 5.0 if req.category == "missing" else 4.0,
    }


def generate_adaptive_batch(
    db: Session,
    project: Project,
    gemini: Optional[GeminiService] = None,
    target_count: int = TARGET_BATCH_SIZE,
) -> Dict[str, Any]:
    """Select up to `target_count` (10) relevant, adaptive MCQs from question_bank.json + project gaps."""
    ctx = _project_context(db, project)
    answered_texts = {q.question_text.strip().lower() for q in ctx["answered"]}
    answered_bank_ids = {q.bank_question_id for q in ctx["answered"] if q.bank_question_id}
    is_followup_round = len(ctx["answered"]) > 0 or (project.question_round or 0) >= 1
    if is_followup_round:
        answered_bank_ids |= {q.bank_question_id for q in project.questions if q.bank_question_id}
        answered_texts |= {q.question_text.strip().lower() for q in project.questions}
    batch_id = uuid.uuid4().hex[:16]

    # Build answered bank states so ask_if-ineligible questions are skipped in follow-up rounds
    from app.services.collaboration import _bank_states
    from app.services.discovery import engine as discovery_engine

    answered_states, present_answered_ids = _bank_states(ctx["answered"])

    bank_idx = question_index()
    scored_candidates: List[Dict[str, Any]] = []
    min_score = 0.0 if is_followup_round else 0.65
    for s in load_bank()["sets"]:
        for q in s["questions"]:
            qid = q["id"]
            if qid in answered_bank_ids or q["text"].strip().lower() in answered_texts:
                continue
            full_q = bank_idx[qid]
            if full_q.get("ask_if"):
                # Skip if any referenced parent was answered in a way that rules this question out
                if discovery_engine.evaluate(full_q["ask_if"], answered_states) is False:
                    continue
            score, req_id = _score_bank_question(full_q, ctx)
            if score <= min_score:
                continue
            parent_bank_id, expected = _extract_parent_condition(full_q.get("ask_if"))
            scored_candidates.append(
                {
                    "requirement_id": req_id,
                    "question_text": full_q["text"],
                    "rationale": f"Topic: {full_q.get('topic', s['title'])}",
                    "bank_question_id": qid,
                    "multi_select": bool(full_q.get("multi", False)),
                    "allow_other": not bool(full_q.get("gate", False)),
                    "is_required": True,
                    "options": json.dumps(full_q.get("options", [])),
                    "batch_id": batch_id,
                    "parent_bank_id": parent_bank_id,
                    "condition_expected_answer": expected,
                    "score": score,
                }
            )

    # Also include tailored MCQs for unclear/missing requirements
    for idx, req in enumerate([*ctx["missing"], *ctx["unclear"]], start=1):
        cand = _requirement_mcq_fallback(req, idx, batch_id)
        if cand["question_text"].strip().lower() not in answered_texts:
            scored_candidates.append(cand)

    # Sort descending by relevance score and deduplicate by question_text
    scored_candidates.sort(key=lambda c: c["score"], reverse=True)
    selected: List[Dict[str, Any]] = []
    seen_texts = set(answered_texts)
    selected_bank_ids = set(answered_bank_ids)

    for cand in scored_candidates:
        if len(selected) >= target_count:
            break
        key = cand["question_text"].strip().lower()
        if key in seen_texts:
            continue
        # Ensure parent question is included if this item has an ask_if dependency
        p_id = cand.get("parent_bank_id")
        if p_id and p_id not in selected_bank_ids and p_id in bank_idx:
            if len(selected) + 1 >= target_count:
                continue
            pq = bank_idx[p_id]
            if pq["text"].strip().lower() not in seen_texts:
                p_parent, p_exp = _extract_parent_condition(pq.get("ask_if"))
                selected.append(
                    {
                        "requirement_id": None,
                        "question_text": pq["text"],
                        "rationale": f"Screening for {pq.get('topic', 'project scope')}",
                        "bank_question_id": p_id,
                        "multi_select": bool(pq.get("multi", False)),
                        "allow_other": not bool(pq.get("gate", False)),
                        "is_required": True,
                        "options": json.dumps(pq.get("options", [])),
                        "batch_id": batch_id,
                        "parent_bank_id": p_parent,
                        "condition_expected_answer": p_exp,
                        "score": cand["score"] + 0.1,
                    }
                )
                seen_texts.add(pq["text"].strip().lower())
                selected_bank_ids.add(p_id)
        selected.append(cand)
        seen_texts.add(key)
        if cand["bank_question_id"]:
            selected_bank_ids.add(cand["bank_question_id"])

    # Persist generated batch (replacing old un-answered analysis questions)
    db.query(Question).filter(
        Question.project_id == project.id,
        Question.origin == "analysis",
        Question.answer_text.is_(None),
    ).delete()

    created_rows: List[Question] = []
    bank_to_db_id: Dict[str, int] = {
        q.bank_question_id: q.id for q in ctx["answered"] if q.bank_question_id
    }
    for rank, item in enumerate(selected, start=1):
        row = Question(
            project_id=project.id,
            requirement_id=item["requirement_id"],
            question_text=item["question_text"],
            rationale=item["rationale"],
            rank_order=rank,
            bank_question_id=item["bank_question_id"],
            multi_select=item["multi_select"],
            allow_other=item["allow_other"],
            is_required=item["is_required"],
            options=item["options"],
            batch_id=item["batch_id"],
            condition_expected_answer=item["condition_expected_answer"],
            origin="analysis",
        )
        db.add(row)
        db.flush()
        if row.bank_question_id:
            bank_to_db_id[row.bank_question_id] = row.id
        created_rows.append((row, item.get("parent_bank_id")))

    for row, parent_bank_id in created_rows:
        if parent_bank_id and parent_bank_id in bank_to_db_id:
            row.condition_question_id = bank_to_db_id[parent_bank_id]

    was_submitted = project.followups_submitted_at is not None
    project.followups_sent_at = None
    project.followups_submitted_at = None
    if is_followup_round:
        project.question_round = max(2, (project.question_round or 1) + (1 if was_submitted or ctx["answered"] else 0))
    else:
        project.question_round = max(1, project.question_round or 0)
    db.commit()
    return {
        "source": "adaptive_bank",
        "batch_id": batch_id,
        "question_round": project.question_round,
        "count": len(created_rows),
        "target_count": target_count,
        "items": [row for row, _ in created_rows],
    }
