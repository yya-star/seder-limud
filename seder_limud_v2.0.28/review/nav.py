"""Moving between the questions of the study screen without answering ("review_nav", from בור סוד):
an arrow on each side of the card, and Alt+→ / Alt+← (changeable in the shortcuts tab).

The order is Anki's own queue (get_queued_cards). The question moved to is shown with its own
scheduling states, so answering it is recorded as usual; after an answer Anki goes on from the
head of its queue.
"""

from __future__ import annotations

from typing import Any

from ..core.config import cfg
from ..core.errors import log_error
from ..core.qt import mw as _mw


def _queue(limit: int = 1000) -> Any:
    return _mw().col.sched.get_queued_cards(fetch_limit=limit)


def arrows_js() -> str:
    """The two arrows on the card page (or nothing, when switched off / one question left)."""
    if not cfg("review_nav"):
        return "window.SLR && SLR.nav(0);"
    try:
        n = len(_queue(50).cards)
    except Exception:
        log_error("nav queue")
        n = 0
    return f"window.SLR && SLR.nav({n});"


def go(delta: int) -> None:
    """delta 1 = the next question in the queue, -1 = the one before (round the end)."""
    mw = _mw()
    rv = getattr(mw, "reviewer", None)
    if mw.state != "review" or not rv or not rv.card or rv.state not in ("question", "answer"):
        return
    try:
        from anki.cards import Card
        from anki.scheduler.v3 import QueuedCards
        from aqt.reviewer import V3CardInfo

        out = _queue()
        cards = list(out.cards)
        if len(cards) < 2:
            from aqt.utils import tooltip

            tooltip("אין עוד שאלות בתור", parent=mw)
            return
        ids = [c.card.id for c in cards]
        i = ids.index(rv.card.id) if rv.card.id in ids else 0
        j = (i + delta) % len(cards)
        q = QueuedCards()
        q.CopyFrom(out)
        del q.cards[:]
        q.cards.append(cards[j])
        q.cards.extend(c for k, c in enumerate(cards) if k != j)
        clear = getattr(rv, "_clear_auto_advance_timers", None)
        if clear:
            clear()
        rv._v3 = V3CardInfo.from_queue(q)
        rv.card = Card(mw.col, backend_card=cards[j].card)
        rv.card.start_timer()
        info = getattr(rv, "_card_info", None)
        if info is not None:
            try:
                info.set_card(rv.card)
            except Exception:
                pass
        rv._showQuestion()
    except Exception:
        log_error("nav")


def later(delta: int) -> None:
    """From a page message: never navigate inside the message handler itself."""
    from aqt.qt import QTimer

    QTimer.singleShot(0, lambda: go(delta))
