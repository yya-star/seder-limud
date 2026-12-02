"""The study screen, inside Anki's own reviewer (no windows laid over it).

  - the card as a page, in the look chosen for the home screen (one of the looks of
    theme/looks.py), each paragraph in its own direction, long cards fitted to the screen
  - big answer buttons with their keys, and the missing space in "3ימים" fixed
  - a line above the card: which repetition, when the last one was, its place,
    and how many were answered / are left in this session
  - editing the question / answer right on the card (Anki's keys are switched off
    while typing, so typing can't rate the card)
  - the arrows (↑ shows the answer, ← ↓ → rate), and "למה השאלה כאן?" (W)
  - a clean mode (Ctrl+Shift+F): no colours or decorations, no menu bar
  - multiple choice: the fitting answer button marked, and (if switched on) rating by itself

  fields   finding the note's fields in the rendered card (pure)
  info     the line above the card, "why is this question here"
  clean    the clean mode
  mc       multiple-choice questions: the suggestion and the automatic rating
  settings_tab   the tabs "לימוד" and "מראה › מסך הלימוד" in the settings window
  web/     review.css + review.js (the card), bottom.css + bottom.js (the buttons)
"""

from __future__ import annotations

import json
from typing import Any

from ..core import config, events, hooks
from ..core.config import cfg
from ..core.errors import log_error
from ..core.features import Feature
from . import clean, mc
from ..core.qt import mw as _mw

config.register({
    "review_style": True,
    "review_layout": 'workspace',
    "review_badge": False,
    "inline_edit": False,  # 2.0.21: off by default (another editing add-on, e.g. Edit Field During Review, does more)
    "inline_edit_trigger": "click",
    "arrow_rating": True,
    "show_key_hints": True,
    "fit_to_screen": True,
    "clean_review": False,
    "mc_highlight_suggestion": True,
    "mc_auto_rate": False,
    "mc_auto_rate_delay_ms": 1200,
    # 2.0.10 – brought back from 1.11.1 and בור סוד
    "review_nav": True,
    "answer_button_size": "large",
    "reviewer_font_size": 0,
    "card_style": "page",
    "card_align": "center",
    "fixed_text_zoom": True,
    "card_width": 860,
    "hide_answer_intervals": False,
    "ease_hint": True,
    "ease_hint_answers": 30,
    "review_sidebar_open": False,
    # 2.0.21
    "answer_buttons_style": False,  # the big coloured answer buttons – apart from the card's look; off: Anki's own (or another add-on's)
    "fields_panel": True,  # F2: every field under the card, editable – also without editing on the card
})

_session = {"answered": 0}
_panels = {"fields": False}  # F2 (every field) – the decks panel is remembered in review_sidebar_open
_disabled: list[Any] = []


from ..core.qt import addon_url as _url  # noqa: E402


# ---------------------------------------------------------------- the page and the card


def _on_content(web_content: Any, context: Any) -> None:
    from aqt.reviewer import Reviewer, ReviewerBottomBar

    if isinstance(context, Reviewer):
        web_content.css.append(_url("review/web/review.css"))
        web_content.css.append(_url("review/web/appearance.css"))
        web_content.js.append(_url("review/web/review.js"))
        from ..theme.palettes import style

        web_content.head += style("review")  # (2.0.51) the looks written in theme/palettes.py
    elif isinstance(context, ReviewerBottomBar):  # the big buttons only with review_style (bottom.js)
        web_content.css.append(_url("review/web/bottom.css"))
        web_content.css.append(_url("review/web/appearance-bottom.css"))
        web_content.js.append(_url("review/web/bottom.js"))


def _on_card(text: str, card: Any, kind: str) -> str:
    if kind not in ("reviewQuestion", "reviewAnswer") or card is None:
        return text
    from ..theme.looks import look_class
    from . import fields, info

    if cfg("inline_edit"):
        try:
            text = fields.wrap(text, list(card.note().fields), _hidden_fields(card))
        except Exception:
            log_error("wrap fields")
    top = ""
    if cfg("review_badge"):
        try:
            pieces = info.badge(card)
            new, learn, rev = _mw().col.sched.counts()
            left = new + learn + rev
            progress = f"נענו {_session['answered']} · נשארו {left}"
            done = _session["answered"]
            pct = round(100 * done / max(1, done + left))
            top = (f'<div id="slr-top"><span class="pieces">{" · ".join(info.html.escape(p) for p in pieces)}</span>'
                   f'<span class="prog" title="{progress}"><i style="width:{pct}%"></i></span>'
                   f'<span class="progtext">{progress}</span></div>')
        except Exception:
            log_error("review badge")
    cls = [look_class() if cfg("review_style") else "plain", "answer" if kind == "reviewAnswer" else "question"]
    from .appearance import active_layout

    layout = active_layout()
    if layout != "default":
        cls.append("layout-" + layout)
    if cfg("fit_to_screen"):
        cls.append("fit")
    if cfg("review_style") and cfg("card_style") == "scroll":
        cls.append("scroll")
    if cfg("card_align") in ("right", "original"):
        cls.append("al-" + cfg("card_align"))
    css_vars = []
    fs = int(cfg("reviewer_font_size") or 0)
    if 10 <= fs <= 80:
        css_vars.append(f"--slr-fs:{fs}px")
    own = ""
    if cfg("review_style"):  # (2.0.51) own colours ("מראה › צבעים") on the study screen too
        own = _own_colours(css_vars)
    style = f' style="{";".join(css_vars)}"' if css_vars else ""
    return f'{own}{top}<div id="slr" class="{" ".join(cls)}"{style}>{text}</div>'


_CARD_SLOTS = ("bg", "paper", "line", "text", "muted", "accent")  # the variables of review.css


def _own_colours(css_vars: list) -> str:
    """The look's own colours as the card's variables; the screen's background as a style (body is outside #slr)."""
    try:
        from ..theme.looks import look_class
        from ..theme.palette import overrides

        own = {k: v for k, v in overrides(look_class()).items() if k in _CARD_SLOTS}
    except Exception:
        log_error("review: own colours")
        return ""
    css_vars.extend(f"--{k}:{v}" for k, v in own.items())
    if "bg" in own:
        return f'<style>html body:has(#slr[id]) {{ background: {own["bg"]} !important; }}</style>'  # (beats body:has(#slr.<look>))
    return ""


def _hidden_fields(card: Any) -> set[int]:
    """Fields the template keeps out of sight and shows its own way (the options of a
    multiple-choice question): they are not wrapped for editing."""
    from ..core import notetypes as nt

    model = card.note_type()
    if model["name"] != nt.MC_NAME:
        return set()
    names = {nt.F_CORRECT, *nt.F_WRONG}
    return {i for i, f in enumerate(model["flds"]) if f["name"] in names}


def _setup_js(answer: bool) -> str:
    opts = {"trigger": cfg("inline_edit_trigger") or "click", "edit": bool(cfg("inline_edit")),
            "arrows": bool(cfg("arrow_rating")), "answer": answer,
            "qfrom": bool(cfg("question_from_selection"))}
    return f"window.SLR && SLR.setup({json.dumps(opts)});"


def _after_show(card: Any, answer: bool) -> None:
    """Everything the page needs once a side is shown: the options, the arrows, the panels,
    the zoom – and the answer bar."""
    from . import extras, nav

    r = _mw().reviewer
    js = [_setup_js(answer), nav.arrows_js(), extras.zoom_js(force=True), _panels_js(card)]
    r.web.eval("".join(js))
    try:
        r.bottom.web.eval(extras.bar_js(answer))
    except Exception:
        log_error("review bar options")
    clean.apply()


def _panels_js(card: Any) -> str:
    from . import extras

    out = []
    try:
        fields = extras.fields_html(card) if _panels["fields"] and card is not None else ""
        out.append(f"window.SLR && SLR.panel('fields', {json.dumps(fields, ensure_ascii=False)});")
        decks = extras.decks_html() if cfg("review_sidebar_open") and not cfg("clean_review") else ""
        out.append(f"window.SLR && SLR.panel('decks', {json.dumps(decks, ensure_ascii=False)});")
    except Exception:
        log_error("review panels")
    return "".join(out)


def _refresh_panels() -> None:
    r = _mw().reviewer
    if _mw().state == "review" and r.card is not None:
        r.web.eval(_panels_js(r.card))


def toggle_fields() -> None:
    """F2: every field of the note under the card, to edit."""
    if _mw().state != "review":
        return
    _panels["fields"] = not _panels["fields"]
    _refresh_panels()


def toggle_decks() -> None:
    """Ctrl+L: the decks panel (remembered between sessions)."""
    if _mw().state != "review":
        return
    from ..core.config import set_cfg

    set_cfg("review_sidebar_open", not cfg("review_sidebar_open"))
    _refresh_panels()


def _on_question(card: Any) -> None:
    _after_show(card, False)


def _on_answer(card: Any) -> None:
    _after_show(card, True)


def _on_answered(*_a: Any) -> None:
    from . import extras

    _session["answered"] += 1
    extras.count_answer()


# ---------------------------------------------------------------- messages from the card


def _shortcuts(on: bool) -> None:
    """Anki's study keys (space, 1–4, Ctrl+Z…) are Qt shortcuts that fire even while
    typing on the card: switch them off while editing, and back on after."""
    mw = _mw()
    if not on:
        if _disabled:
            return
        for sc in list(getattr(mw, "stateShortcuts", []) or []):
            if sc.isEnabled():
                sc.setEnabled(False)
                _disabled.append(sc)
        undo = getattr(mw.form, "actionUndo", None)
        if undo is not None and undo.isEnabled():
            undo.setEnabled(False)
            _disabled.append(undo)
    else:
        while _disabled:
            obj = _disabled.pop()
            try:
                obj.setEnabled(True)
            except RuntimeError:
                pass  # the shortcut was replaced meanwhile


def _on_js(handled: tuple, message: str, context: Any) -> tuple:
    from aqt.reviewer import Reviewer

    if not isinstance(context, Reviewer) or not message.startswith("slr:"):
        return handled
    try:
        c = json.loads(message[4:])
    except ValueError:
        return (True, None)
    a = c.get("a")
    mw = _mw()
    if a == "edit-start":
        _shortcuts(False)
    elif a == "edit-end":
        _shortcuts(True)
    elif a == "save" and mw.reviewer.card is not None:
        note = mw.reviewer.card.note()
        i = int(c.get("i", -1))
        if 0 <= i < len(note.fields) and note.fields[i] != c.get("html", ""):
            note.fields[i] = c.get("html", "")
            mw.col.update_note(note)
    elif a == "why":
        show_why()
    elif a == "qfrom" and mw.reviewer.card is not None:
        from aqt.qt import QTimer

        cid, text = mw.reviewer.card.id, str(c.get("text") or "")
        QTimer.singleShot(0, lambda: events.emit("question_from", cid, text))
    elif a == "nav":
        from . import nav

        nav.later(1 if int(c.get("d", 1)) > 0 else -1)
    elif a == "deck":
        from aqt.qt import QTimer

        from . import extras

        did = int(c.get("id", 0) or 0)
        if did:
            QTimer.singleShot(0, lambda: extras.study_deck(did))
    elif a == "panel-close":
        if c.get("name") == "fields":
            _panels["fields"] = False
        elif c.get("name") == "decks" and cfg("review_sidebar_open"):
            from ..core.config import set_cfg

            set_cfg("review_sidebar_open", False)
    elif a == "cardw":
        from . import extras

        extras.save_width(c.get("w"))
    return (True, None)


def show_why() -> None:
    mw = _mw()
    card = getattr(mw.reviewer, "card", None)
    if mw.state != "review" or card is None:
        from aqt.utils import tooltip

        tooltip("זה עובד בזמן לימוד: על השאלה שמוצגת.", parent=mw)
        return
    from . import info

    mw.reviewer.web.eval(f"window.SLR && SLR.why({json.dumps(info.why_lines(card), ensure_ascii=False)});")


def _on_shortcuts(state: str, shortcuts: list) -> None:
    if state != "review":
        return
    from ..core.shortcuts import key
    from . import nav

    keys = [("why_shortcut", show_why), ("clean_mode_shortcut", clean.toggle),
            ("review_sidebar_shortcut", toggle_decks)]
    if cfg("fields_panel"):
        keys.append(("edit_mode_shortcut", toggle_fields))
    if cfg("review_nav"):
        keys += [("nav_next_shortcut", lambda: nav.go(1)), ("nav_prev_shortcut", lambda: nav.go(-1))]
    for name, fn in keys:
        k = key(name)
        if k:
            shortcuts.append((k, fn))


def _on_state(new: str, _old: str) -> None:
    if new != "review":
        _shortcuts(True)
        clean.leave()
        _panels["fields"] = False
    else:
        from . import extras

        extras.start_zoom_watch()
    if new == "overview" or new == "deckBrowser":
        _session["answered"] = 0


def _setup() -> None:
    from ..core import menu, settings

    from . import settings_tab

    # (2.0.48) what it does, and how it looks (with the other "מראה" tabs)
    settings.add_tab("לימוד", settings_tab.build, order=40)
    settings.add_tab("מראה › מסך הלימוד", settings_tab.build_look, order=63)
    menu.add("study", "❓  למה השאלה הזו כאן? (בזמן לימוד)", show_why)
    menu.add("study", "◯  ממשק נקי / רגיל (בזמן לימוד)", clean.toggle)
    menu.add("study", "☰  חלונית החפיסות (בזמן לימוד)", toggle_decks)
    menu.add("study", "✎  כל השדות לעריכה (בזמן לימוד)", toggle_fields)
    hooks.on("webview_will_set_content", _on_content, "review content")
    hooks.filter("card_will_show", _on_card, "review card")
    hooks.on("reviewer_did_show_question", _on_question, "review question")
    hooks.on("reviewer_did_show_answer", _on_answer, "review answer")
    hooks.on("reviewer_did_answer_card", _on_answered, "review answered")
    hooks.filter("webview_did_receive_js_message", _on_js, "review messages")
    hooks.filter("webview_did_receive_js_message", mc.on_message, "review mc result")
    hooks.on("state_shortcuts_will_change", _on_shortcuts, "review shortcuts")
    hooks.on("state_did_change", _on_state, "review state")


FEATURE = Feature(
    key="review", title="מסך הלימוד", setting="review_enabled", on_by_default=False, setup=_setup,  # (off: 2.0.55)
    description="הכרטיס כדף במראה שבחרת, כפתורי תשובה גדולים, שורת מידע (איזו חזרה, מקום, התקדמות), עריכה ישירה "
                "בכרטיס, דירוג בחיצים, ממשק נקי, דירוג אוטומטי ברב ברירה, ו\"למה השאלה כאן?\" (W). כשכבוי: מסך הלימוד הרגיל של אנקי.")
