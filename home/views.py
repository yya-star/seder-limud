"""Which page the home screen shows when Anki redraws it: the page you were on (kept in
state "view"), or – once, on a first install – the welcome page.

current_page() may leave JavaScript in `pending` (run after the page is drawn): the exam
form's count, the exam card, the tour.
"""

from __future__ import annotations

from typing import Any

from ..core.errors import log_error
from ..core.features import is_active


def mw() -> Any:
    from aqt import mw as main

    return main


def needs_welcome() -> bool:
    """Only on a first install: someone coming from 1.x keeps their look."""
    from ..core import config

    from . import state

    done = state.get("welcome_done")
    if done is None:
        done = not config.NEW_INSTALL
        state.put("welcome_done", done)
    return not done


def current_page(pending: list) -> str:
    """After Anki redraws the page, show the page you were on (not always the overview)."""
    from . import pages, state

    if needs_welcome():
        from .pages.welcome import welcome_page

        return welcome_page()
    if state.get("tour_pending"):
        state.put("tour_pending", False)
        pending.append("SL2.tour && SL2.tour();")
    v = state.get("view") or {}
    try:
        kind = v.get("a")
        if kind == "deck" and mw().col.decks.name_if_exists(int(v["id"])):
            return pages.deck_page(int(v["id"]))
        if kind == "dash" and v.get("detail") == "1":
            return pages.dashboard(force_overview=True)
        if kind == "library":
            from .pages.layouts import library
            return library(int(v.get("id") or 0), v.get("tab") or "decks")
        if kind == "card":
            # the question may have been deleted since (in the browser, by another add-on…): then the overview
            if mw().col.db.scalar("select 1 from cards where id = ?", int(v["id"])):
                return pages.card_page(int(v["id"]), v.get("mode") or "")
            state.put("view", {"a": "dash"})
            return pages.dashboard()
        if kind == "place" and is_active("places"):
            return pages.place_page(v["book"], v.get("key", ""))
        if kind == "place-read" and is_active("places"):
            return pages.reader_page(v["book"], v.get("key", ""))
        if kind == "studied":
            return pages.studied_page(v.get("date", ""))
        if kind == "leeches" and mw().col.decks.name_if_exists(int(v["id"])):
            return pages.leeches_page(int(v["id"]))
        if kind == "add" and v.get("editor"):  # Anki's editor inside the home screen: its frame, and the panel follows
            from ..questions import addwindow

            if addwindow.embedded_open():
                pending.append(addwindow.sync_embedded)
                return pages.embed_page()
        if kind == "anki":
            from .pages.anki import anki_page

            return anki_page()
        if kind in ("exams", "study", "exam-run") and is_active("exams"):
            from .pages import exam

            if kind in ("exams", "study"):
                pending.append("SL2.examForm && SL2.examForm();")
                mode = "study" if kind == "study" else (v.get("mode") if v.get("mode") in ("exam", "practice") else "exam")
                return exam.setup_page(int(v.get("deck") or 0), mode, v.get("source") or "all",
                                       v.get("book") or "", v.get("key") or "", v.get("by") or "")
            page, body, css = exam.run_page()
            if body:
                pending.append(pages.js_call("examCard", body, css))
            return page
    except Exception:
        log_error("home restore view")
    return pages.dashboard()
