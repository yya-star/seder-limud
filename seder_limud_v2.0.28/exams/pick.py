"""Which questions go into an exam: by deck, tag, place in the books, or last exam's mistakes."""

from __future__ import annotations

import random

from ..core.qt import mw as _mw

# (key, label, extra search) – "mc" and "missed" are worked out below
SOURCES = [
    ("all", "כל השאלות", ""),
    ("learned", "רק שאלות שכבר נלמדו", "-is:new"),
    ("hard", "שאלות שהתקשיתי בהן", "(prop:lapses>0 OR rated:30:1)"),
    ("week", "שאלות שנלמדו בשבוע האחרון", "rated:7"),
    ("mc", "רק שאלות רב ברירה", None),
    ("missed", "מה שטעיתי במבחן הקודם", None),
]
ORDERS = [("random", "סדר אקראי"), ("added", "לפי סדר ההוספה")]


def query(did: int = 0, source: str = "all", tag: str = "", skip_suspended: bool = True) -> str:
    """An Anki search for the choice. did 0 = all decks (with sub-decks always)."""
    from anki.collection import SearchNode

    col = _mw().col
    parts = []
    if did:
        name = col.decks.name_if_exists(did)
        if name:
            parts.append(col.build_search_string(SearchNode(deck=name)))
    extra = dict((k, x) for k, _l, x in SOURCES).get(source, "")
    if source == "mc":
        from ..questions.notetypes import MC_NAME

        extra = col.build_search_string(SearchNode(note=MC_NAME))
    if extra:
        parts.append(extra)
    if tag:
        parts.append(col.build_search_string(SearchNode(tag=tag)))
    if skip_suspended:
        parts.append("-is:suspended")
    return " ".join(parts) or "deck:*"


def collect(did: int = 0, source: str = "all", tag: str = "", place: tuple[str, str] | None = None,
            one_per_note: bool = True, skip_suspended: bool = True) -> list[int]:
    """The questions that fit, in the order they were added."""
    col = _mw().col
    if source == "missed":
        from . import history

        wanted = set(history.last_missed())
        cids = [c for c in col.find_cards(query(did, "all", tag, skip_suspended), order="c.id") if c in wanted]
    else:
        cids = list(col.find_cards(query(did, source, tag, skip_suspended), order="c.id"))
    if place:
        from ..places import store

        inside = set(store.cids_for_place(*place))
        cids = [c for c in cids if c in inside]
    if one_per_note and cids:
        seen: set[int] = set()
        nids = dict(col.db.all(f"select id, nid from cards where id in ({','.join(map(str, cids))})"))
        out = []
        for c in cids:
            if nids.get(c) not in seen:
                seen.add(nids.get(c))
                out.append(c)
        cids = out
    return cids


def choose(cids: list[int], count: int, order: str = "random", rng: random.Random | None = None) -> list[int]:
    """count 0 = all of them."""
    out = list(cids)
    if order == "random":
        (rng or random).shuffle(out)
    return out[:count] if count > 0 else out
