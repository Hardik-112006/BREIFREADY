"""Which question comes next. Edit this list to change the client's path.

The client answers 10 questions, one at a time. After every answer the rules are read from top to
bottom, and the first question that fits the answers so far and was not asked yet comes next. A rule
that depends on a question nobody asked does not apply. The last places are kept for ``CLOSING``.
"""

from typing import Any, Dict, List, Optional, Tuple

QUESTION_LIMIT = 10
CLOSING = ["S11Q01", "S11Q03"]  # build budget, deadline: every estimate needs them

Condition = Optional[Dict[str, Any]]


def _is(question_id: str, *keys: str) -> Dict[str, Any]:
    return {"q": question_id, "in": list(keys)}


def _all(*conditions: Dict[str, Any]) -> Dict[str, Any]:
    return {"all": list(conditions)}


def _any(*conditions: Dict[str, Any]) -> Dict[str, Any]:
    return {"any": list(conditions)}


PRODUCTS, SERVICES, INFORMATION = _is("S01Q01", "a"), _is("S01Q01", "b"), _is("S01Q01", "c")
UNUSUAL = _is("S01Q01", "d", "other", "not_sure")
PAYS_ONLINE = _is("S05Q01", "a", "b", "other")
BOOKS = _is("S06Q00", "a")
INFO_SITE = _is("S04Q01", "a")
SELLS = _all(PAYS_ONLINE, _any(PRODUCTS, _is("S04Q01", "c")))
ENQUIRIES = _is("S04Q01", "b")
ONGOING_SERVICE = _is("S04Q01", "d", "other", "not_sure")

ROUTE: List[Tuple[str, Condition]] = [
    ("S01Q01", None),  # what the business offers

    # The first answer opens one of four directions.
    ("S05Q01", PRODUCTS),  # pay online?
    ("S06Q00", SERVICES),  # reserve a date or slot?
    ("S04Q01", INFORMATION),  # main action at launch
    ("S01Q02", UNUSUAL),  # main problem
    ("S01Q03", _is("S01Q02", "b", "c")),  # how it is handled today
    ("S04Q01", UNUSUAL),
    ("S04Q01", _all(PRODUCTS, _is("S05Q01", "c", "d", "not_sure"))),
    ("S04Q01", _is("S06Q00", "b")),

    # Bookings
    ("S06Q00", _is("S04Q01", "d")),
    ("S06Q01", BOOKS),  # what is booked
    ("S06Q05", _is("S06Q01", "b", "c")),  # class or room: how many people per slot
    ("S06Q03", _is("S06Q01", "a", "d", "other")),  # person or visit: how a time is chosen
    ("S05Q01", BOOKS),
    ("S06Q07", BOOKS),  # reschedule or cancel

    # Selling
    ("S05Q01", _is("S04Q01", "c")),
    ("S05Q02", SELLS),  # what is purchased
    ("S05Q09", _is("S05Q02", "a", "d")),  # products: stock
    ("S05Q04", _is("S05Q02", "b", "c", "other")),  # services and quotes: when to pay
    ("S05Q09", _all(PRODUCTS, _is("S05Q01", "c"))),
    ("S05Q07", SELLS),  # cancellation and refunds

    # Enquiries and requests
    ("S03Q03", ENQUIRIES),  # what to collect
    ("S03Q04", ENQUIRIES),  # what happens after sending
    ("S03Q05", _is("S03Q04", "b")),  # what staff can decide

    # Information site
    ("S07Q02", INFO_SITE),  # sections
    ("S07Q03", INFO_SITE),  # how often content changes
    ("S07Q04", _is("S07Q03", "b", "c", "d", "other")),  # who edits it
    ("S12Q01", INFO_SITE),  # who provides content
    ("S07Q05", INFO_SITE),  # brand materials
    ("S12Q03", INFO_SITE),  # domain and existing site
    ("S07Q08", INFO_SITE),  # languages

    # Portal or app people keep using
    ("S02Q01", ONGOING_SERVICE),  # users
    ("S02Q02", _is("S02Q01", "b", "c", "d", "other")),  # who signs in
    ("S04Q07", ONGOING_SERVICE),  # different workflows

    # Anything that is more than an information site
    ("S02Q03", None),  # guest or account
    ("S09Q01", None),  # automatic messages
    ("S05Q03", PAYS_ONLINE),  # payment methods
    ("S08Q08", None),  # file uploads
    ("S09Q06", None),  # existing systems
    ("S05Q01", None),

    # General questions fill the places that are left.
    ("S12Q03", None),
    ("S07Q05", None),
    ("S12Q01", None),
]
