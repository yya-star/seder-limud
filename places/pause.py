"""Pausing a book until a date.

The book's reviews move to the chosen date (spread over a few days so it isn't a
heavy day), and its new questions are suspended until then. On that date (checked
when Anki opens) the new questions come back by themselves. Cancelling a pause
early brings the reviews back to the coming days.

Kept in the collection (so it syncs). Only review cards move; a card still in its
learning steps is left as it is.
"""

from __future__ import annotations

from ..core import undo  # one undo step that never fails the action (core/undo.py)

import datetime as dt

from ..core import events
from ..core.errors import log_error
from ..core.qt import mw as _mw

KEY = "sederLimudPauses"


def _today() -> dt.date:
    from ..core.day import today

    return today()


def spread_days(n_reviews: int) -> int:
    """Over how many extra days the returning reviews spread (2–7, ~15 a day)."""
    return max(2, min(7, n_reviews // 15))


def pauses() -> list[dict]:
    try:
        return [p for p in (_mw().col.get_config(KEY, []) or []) if isinstance(p, dict) and p.get("book")]
    except Exception:
        return []


def _save(items: list[dict]) -> None:
    _mw().col.set_config(KEY, items)


def paused(book: str) -> dict | None:
    return next((p for p in pauses() if p["book"] == book), None)


def pause_book(book: str, until: dt.date) -> tuple[int, int]:
    """Returns (reviews moved, new questions suspended)."""
    from .store import cids_for_place

    col = _mw().col
    cids = cids_for_place(book)
    if not cids:
        return 0, 0
    ids = ",".join(str(int(c)) for c in cids)
    revs = col.db.list(f"select id from cards where id in ({ids}) and queue = 2")
    news = col.db.list(f"select id from cards where id in ({ids}) and queue = 0")
    days = (until - _today()).days
    pos = col.add_custom_undo_entry("השהיית ספר")
    if revs:
        col.sched.set_due_date(revs, f"{days}-{days + spread_days(len(revs))}")
    if news:
        col.sched.suspend_cards(news)
    undo.finish(col, pos)
    _save([p for p in pauses() if p["book"] != book]
          + [{"book": book, "until": until.isoformat(), "revs": revs, "news": news}])
    events.emit("schedule_changed")
    return len(revs), len(news)


def unpause_book(book: str, early: bool = True) -> None:
    """End a pause. early: also bring the reviews back to the coming days."""
    p = paused(book)
    if not p:
        return
    col = _mw().col
    try:
        news = [c for c in p.get("news", []) if col.db.scalar("select 1 from cards where id = ? and queue = -1", c)]
        pos = col.add_custom_undo_entry("ביטול השהיה")
        if news:
            col.sched.unsuspend_cards(news)
        if early:
            revs = [c for c in p.get("revs", []) if col.db.scalar("select 1 from cards where id = ? and queue = 2", c)]
            if revs:
                col.sched.set_due_date(revs, f"0-{spread_days(len(revs))}")
        undo.finish(col, pos)
    except Exception:
        log_error("unpause")
    _save([x for x in pauses() if x["book"] != book])
    events.emit("schedule_changed")


def sweep() -> None:
    """On opening: a pause whose date has come ends by itself."""
    today = _today().isoformat()
    for p in pauses():
        if p.get("until", "9999") <= today:
            unpause_book(p["book"], early=False)
