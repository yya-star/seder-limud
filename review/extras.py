"""More of the study screen, each part with its own setting (brought back from 1.11.1 and בור סוד):

  bar_js        the answer buttons: their size, the key on each, hiding the intervals, the ease hint
  ease hint     a quiet line under the buttons for the first answers (what each one means)
  all fields    F2: every field of the note under the card, to edit (also the ones the card hides)
  decks panel   Ctrl+L: the decks with what is waiting in each, on the side of the study screen
  zoom          Ctrl+wheel changes the card's width, not the size of the text (Anki's zoom is
                compensated, so the text stays the same size)
"""

from __future__ import annotations

import html
import json
from typing import Any

from ..core.config import cfg, set_cfg
from ..core.errors import log_error
from ..core.qt import mw as _mw

EASE_HINT = "שוב = לא ידעתי  ·  קשה = ידעתי בקושי  ·  טוב = ידעתי  ·  קל = ידעתי בלי לחשוב"
HINT_KEY = "sederLimudEaseHintSeen"  # the same key as 1.x, so the count carries over


# ---------------------------------------------------------------- the answer bar


def ease_hint_left() -> int:
    if not cfg("ease_hint"):
        return 0
    try:
        seen = int(_mw().col.get_config(HINT_KEY, 0) or 0)
    except Exception:
        return 0
    return max(0, int(cfg("ease_hint_answers") or 30) - seen)


def count_answer() -> None:
    try:
        if ease_hint_left() > 0:
            col = _mw().col
            col.set_config(HINT_KEY, int(col.get_config(HINT_KEY, 0) or 0) + 1)
    except Exception:
        log_error("ease hint count")


def reset_ease_hint() -> None:
    from aqt.utils import tooltip

    _mw().col.set_config(HINT_KEY, 0)
    tooltip("השורה תופיע שוב מתחת לכפתורים", parent=_mw())


def bar_js(answer: bool) -> str:
    size = cfg("answer_button_size") if cfg("answer_button_size") in ("normal", "large", "xlarge") else "large"
    from .appearance import active_layout

    opts = {"layout": active_layout(), "styled": bool(cfg("review_style")) and bool(cfg("answer_buttons_style")), "size": size, "keys": bool(cfg("show_key_hints")), "noint": bool(cfg("hide_answer_intervals")),
            "scroll": cfg("card_style") == "scroll" and bool(cfg("review_style")),
            "hint": EASE_HINT if answer and ease_hint_left() else ""}
    return f"window.SLRB && SLRB.setup({json.dumps(opts, ensure_ascii=False)});"


# ---------------------------------------------------------------- F2: every field


def fields_html(card: Any) -> str:
    """Every field of the note, each editable on the card (the same editing as the card itself)."""
    note = card.note()
    names = [f["name"] for f in note.note_type()["flds"]]
    rows = "".join(
        f'<div class="row"><span class="nm">{html.escape(n)}</span>'
        f'<div class="slr-f val" data-f="{i}">{note.fields[i]}</div></div>'
        for i, n in enumerate(names))
    return (f'<div class="head"><b>כל השדות</b><span>לחיצה על שדה – עריכה. F2 סוגר.</span></div>{rows}')


# ---------------------------------------------------------------- Ctrl+L: the decks


def decks_html() -> str:
    """The study decks with what waits today, the current one marked (exam-only decks left out)."""
    from ..core.config import DEFAULTS

    mw = _mw()
    root = (cfg("exam_root") or "").strip() if "exam_root" in DEFAULTS else ""
    cur = mw.col.decks.get_current_id()
    out: list[str] = []

    def walk(node: Any, path: str, depth: int) -> None:
        for ch in node.children:
            name = f"{path}::{ch.name}" if path else ch.name
            if root and (name == root or name.startswith(root + "::")):
                continue
            due = ch.review_count + ch.learn_count
            cls = "deck cur" if ch.deck_id == cur else "deck"
            nums = (f'<i class="due">{due}</i>' if due else "") + (f'<i class="new">{ch.new_count}</i>' if ch.new_count else "")
            out.append(f'<button class="{cls}" data-deck="{ch.deck_id}" style="padding-inline-start:{10 + 14 * depth}px">'
                       f'<span>{html.escape(ch.name)}</span>{nums}</button>')
            if ch.children and not ch.collapsed:
                walk(ch, name, depth + 1)

    walk(mw.col.sched.deck_due_tree(), "", 0)
    return (f'<div class="head"><b>חפיסות</b><span>Ctrl+L סוגר</span></div>'
            f'{"".join(out) or "<p>אין חפיסות</p>"}')


def study_deck(did: int) -> None:
    mw = _mw()
    try:
        mw.col.decks.select(int(did))
        mw.moveToState("review")
    except Exception:
        log_error("decks panel: study")


# ---------------------------------------------------------------- zoom: the card's width, not the text


_zoom: dict[str, Any] = {"last": None, "timer": None}


def _zoom_factor() -> float:
    try:
        return round(float(_mw().reviewer.web.zoomFactor()), 3)
    except Exception:
        return 1.0


def zoom_js(force: bool = False) -> str:
    """The JS that keeps the text size and sets the width ('' when nothing changed)."""
    if not cfg("fixed_text_zoom"):
        return "window.SLR && SLR.zoom(0, 0);"
    z = _zoom_factor()
    if not force and z == _zoom["last"]:
        return ""
    _zoom["last"] = z
    w = max(320, min(1600, int(cfg("card_width") or 860)))
    return f"window.SLR && SLR.zoom({z}, {w});"


def _watch() -> None:
    mw = _mw()
    if mw.state != "review":
        return
    js = zoom_js()
    if js:
        try:
            mw.reviewer.web.eval(js)
        except Exception:
            log_error("zoom")


def start_zoom_watch() -> None:
    """Qt has no signal for the zoom changing: look a few times a second, only while studying."""
    if _zoom["timer"] is not None or not cfg("fixed_text_zoom"):
        return
    from aqt.qt import QTimer

    t = QTimer(_mw())
    t.setInterval(400)
    t.timeout.connect(_watch)
    t.start()
    _zoom["timer"] = t


def save_width(w: Any) -> None:
    try:
        set_cfg("card_width", max(320, min(1600, int(w))))
    except (TypeError, ValueError):
        pass
