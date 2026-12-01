"""Multiple-choice questions in the study screen.

The card (questions/notetypes.py) reports what the user chose ("sl:mc:1" right, "sl:mc:0" wrong,
"sl:mc:none" nothing chosen). Here: mark the answer button that fits (right → טוב, wrong → שוב),
and – if the user switched it on – rate by itself after a short pause and go on.
The keys 1–5 that pick an option are in review.js.
"""

from __future__ import annotations

from typing import Any

from ..core.config import cfg
from ..core.errors import log_error
from ..core.qt import later

RIGHT, WRONG = 3, 1  # Good / Again


def ease_for(value: str) -> int | None:
    """The rating an answer asks for; None when nothing was chosen (the user decides)."""
    return {"1": RIGHT, "0": WRONG}.get(value)


def on_result(value: str) -> None:
    from aqt import mw

    r = mw.reviewer
    ease = ease_for(value)
    if ease is None or r.state != "answer" or not r.card:
        return
    cid = r.card.id
    if cfg("mc_highlight_suggestion"):
        js = ("setTimeout(function(){var b=document.querySelector('#middle button[data-ease=\"%d\"]');"
              "if(b){b.classList.add('slr-suggest');}},120);" % ease)
        try:
            r.bottom.web.eval(js)
        except Exception:
            log_error("mc highlight")
    if cfg("mc_auto_rate"):
        def go() -> None:
            if mw.state == "review" and r.state == "answer" and r.card and r.card.id == cid:
                r._answerCard(ease)

        later(max(300, int(cfg("mc_auto_rate_delay_ms") or 1200)), go, "mc auto rate")


def on_message(handled: tuple, message: str, context: Any) -> tuple:
    """"sl:mc:…" from the card; never an unknown link for Anki."""
    from aqt.reviewer import Reviewer

    if isinstance(context, Reviewer) and message.startswith("sl:mc:"):
        try:
            on_result(message[6:])
        except Exception:
            log_error("mc result")
        return (True, None)
    return handled
