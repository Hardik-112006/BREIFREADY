"""Facts, consistency checks and technical notes derived from discovery answers.

Everything here is deterministic. The client never sees the technical notes: the client explains the
business, the freelancer decides the technology.
"""

from typing import Any, Dict, List, Set

from app.services.discovery.engine import Answer, walk


def _has(sel: Dict[str, Set[str]], qid: str, *keys: str) -> bool:
    return bool(sel.get(qid, set()) & set(keys))


def selected(answers: Dict[str, Answer]) -> Dict[str, Set[str]]:
    """Selected keys for questions that are on the current path."""
    return {qid: set(answers[qid].options) for qid in walk(answers).active}


# (first question, keys, second question, keys, message)
_CONFLICTS = [
    ("S02Q01", "a", "S02Q03", "b", "Only public visitors use the product, but an account is required."),
    ("S01Q07", "d", "S02Q01", "a", "The audience is an internal or member group, but only public visitors will use it."),
    ("S02Q01", "b", "S02Q04", "d", "Customers have accounts, but no registration is needed."),
    ("S01Q10", "d", "S11Q01", "a", "The widest feature set is the priority, but the budget is a strict cap."),
    ("S01Q10", "b", "S04Q05", "d", "Launching early is the priority, but a broad feature set is mandatory on day one."),
    ("S04Q01", "c", "S05Q01", "d", "The product sells or takes orders, but no payment is part of the project."),
    ("S03Q06", "ab", "S09Q01", "d", "Users should be told about status changes, but no automated messages are wanted."),
    ("S03Q07", "d", "S05Q07", "abc", "Requests cannot be changed or cancelled, but orders can be cancelled or refunded."),
    ("S10Q04", "d", "S11Q02", "c", "No data loss is acceptable, but recurring costs must be minimal."),
    ("S10Q03", "d", "S11Q02", "c", "An outage would be critical, but recurring costs must be minimal."),
    ("S11Q03", "ab", "S12Q02", "d", "The launch date is fixed, but there is no date for the content."),
    ("S12Q07", "d", "S12Q08", "b", "No maintenance is expected, but monthly maintenance is requested."),
]


def find_conflicts(answers: Dict[str, Answer]) -> List[Dict[str, Any]]:
    """Answers that contradict each other and need a conversation."""
    sel = selected(answers)
    return [
        {"question_ids": [q1, q2], "message": message}
        for q1, k1, q2, k2, message in _CONFLICTS
        if _has(sel, q1, *k1) and _has(sel, q2, *k2)
    ]


def derive_facts(answers: Dict[str, Answer]) -> Dict[str, Any]:
    """Explicit yes/no facts used by estimates, scenarios and technical notes."""
    sel = selected(answers)

    def has(qid: str, *keys: str) -> bool:
        return _has(sel, qid, *keys)

    def number(qid: str):
        answer = answers.get(qid)
        if qid not in sel or not answer.detail or not has(qid, "a", "b"):
            return None
        return float(answer.detail)

    deadline = answers["S11Q03"].detail if has("S11Q03", "a", "b", "c") else None
    return {
        "info_only": has("S04Q01", "a"),
        "accounts_required": has("S02Q03", "b", "c") or "S02Q02" in sel,
        "multiple_roles": has("S02Q02", "d") or has("S02Q01", "d"),
        "payment_required": has("S05Q01", "a", "b"),
        "refunds": has("S05Q07", "a", "b", "c"),
        "stock_tracking": has("S05Q09", "a"),
        "booking_required": "S06Q01" in sel,
        "stores_records": has("S04Q01", "b", "c", "d") or has("S05Q01", "a", "b") or "S06Q01" in sel,
        "file_uploads": has("S08Q08", "b", "c", "d", "other"),
        "large_media": has("S08Q08", "d"),
        "messages": has("S09Q01", "a", "b", "c", "other"),
        "sms": has("S09Q01", "b"),
        "whatsapp": has("S09Q01", "c"),
        "integration": has("S09Q06", "a", "b", "c", "other"),
        "maps_or_analytics": has("S09Q10", "a", "b", "c"),
        "multi_language": has("S07Q08", "b", "c"),
        "configurable_workflows": has("S04Q07", "c"),
        "several_workflows": has("S04Q07", "b"),
        "drafts": has("S04Q03", "a", "c"),
        "audit_trail": has("S10Q09", "a", "b"),
        "migration": has("S12Q04", "a", "b", "c"),
        "minors": has("S08Q06", "a", "b", "d"),
        "sensitive_data": has("S08Q07", "a", "b"),
        "frequent_content": has("S07Q03", "b", "c", "d"),
        "high_traffic": has("S10Q02", "c", "d"),
        "critical_uptime": has("S10Q03", "c", "d"),
        "content_not_ready": has("S12Q01", "d") or has("S12Q02", "c", "d"),
        "client_budget": number("S11Q01"),
        "monthly_budget": number("S11Q02"),
        "deadline": deadline,
    }


def technical_notes(facts: Dict[str, Any]) -> List[Dict[str, str]]:
    """Freelancer-only starting points based on the technical decision handbook."""
    notes: List[Dict[str, str]] = []

    def add(area: str, suggestion: str, why: str) -> None:
        notes.append({"area": area, "suggestion": suggestion, "why": why})

    needs_backend = any(
        facts[k]
        for k in ("accounts_required", "payment_required", "booking_required", "stores_records", "file_uploads")
    )
    if facts["info_only"] and not needs_backend:
        add("Frontend", "Static site, or a CMS if content changes often", "Information-only pages with little change.")
        add("Backend and database", "None", "Nothing needs to be stored. A hosted form service can cover enquiries.")
    else:
        add("Frontend", "Pre-rendered public pages; a React app for screens behind login",
            "Public pages benefit from speed and search. Dashboards do not need search ranking.")
        add("Backend", "One modular application with a REST API", "Simplest option to run and hand over.")
        add("Database", "PostgreSQL", "Linked records with rules that must always hold.")
    if facts["accounts_required"]:
        add("Login and permissions", "Managed auth, or your own with Argon2id, reset flow and throttling",
            "Check permissions on the server for every record.")
    if facts["payment_required"]:
        add("Payments", "Create orders on the server, verify signatures, handle duplicate webhooks",
            "A browser success screen is not proof of payment. Start gateway KYC early.")
    if facts["booking_required"]:
        add("Booking safety", "Unique constraint or row lock on the slot", "Prevents double booking.")
    if facts["file_uploads"]:
        add("File storage", "Object storage with short-lived upload and download links",
            "Files on the server disk are lost on redeploy. Store only file details in the database.")
    if facts["sms"]:
        add("SMS", "Register on DLT with approved headers and templates", "Needed in India. Allow lead time.")
    if facts["whatsapp"]:
        add("WhatsApp", "Collect opt-in and budget for per-message charges", "Messages are billed by the provider.")
    if facts["integration"]:
        add("Integration", "Confirm API access and account ownership before quoting", "This is a feasibility dependency.")
    if facts["minors"] or facts["sensitive_data"]:
        add("Privacy", "Consent notice, deletion process, restricted access; get a legal review",
            "Personal data of minors or sensitive records is involved.")
    if facts["high_traffic"]:
        add("Performance", "CDN, indexes and a load test before launch", "A high number of simultaneous users is expected.")
    if facts["critical_uptime"]:
        add("Hosting and recovery", "Paid hosting, monitoring, point-in-time backups and a tested restore",
            "Downtime costs the client money.")
    else:
        add("Hosting and recovery", "Managed platform with daily backups and one tested restore",
            "Confirm the free tier allows commercial use.")
    return notes
