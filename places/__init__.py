"""Places in the books: every question can be tagged with its place – a siman and
se'if, a daf and amud, a chapter and verse – in a tree of the books (Tanakh,
Mishnah, Bavli, Yerushalmi, Rambam, Shulchan Aruch, musar, and personal books).

The tag format is the one "בור סוד" uses (מקום::<book>::<key>), so questions placed
there keep their places. This part works on the data only; the tree on screen is
drawn by the home part.

  library   the books, describing a place, reading a place from text (pure)
  tags      the tag format (pure)
  custom    personal books (pure)
  store     the library for this collection, questions by place, changing places
  exams     an exam on a range in a book
  pause     pausing a book until a date
  dialogs   the windows
  column    the "מקום" column in Anki's browser
"""

from __future__ import annotations

from typing import Any

from ..core import config, events, hooks, menu
from ..core.errors import log_error
from ..core.features import Feature
from ..core.qt import lazy
from ..core.qt import mw as _mw

config.register({"recent_places": [], "source_field": ""})


def _browser_cids(browser: Any) -> list[int]:
    for getter in ("selected_cards", "selectedNotesAsCards"):
        try:
            ids = list(getattr(browser, getter)())
            if ids:
                return ids
        except Exception:
            continue
    return []


def _browser_actions(browser: Any, qmenu: Any) -> None:
    from aqt.qt import qconnect

    from .dialogs import pick_place

    def add(text: str, fn: Any) -> None:
        act = qmenu.addAction(text)
        qconnect(act.triggered, lambda _c=False: fn())

    qmenu.addSeparator()
    add("📍 מקם בעץ…", lambda: pick_place(browser, _browser_cids(browser), "move"))
    add("📍 שייך גם למקום נוסף…", lambda: pick_place(browser, _browser_cids(browser), "add"))


def _on_browser_menus(browser: Any) -> None:
    _browser_actions(browser, browser.form.menu_Notes)


def _on_browser_context(browser: Any, qmenu: Any) -> None:
    _browser_actions(browser, qmenu)


def _setup() -> None:
    from ..core.settings import add_fields
    from ..core.settings_form import Action

    add_fields("מקומות", [
        Action("ספרים אישיים…", lambda: lazy("places.dialogs", "choose_custom_book")(_mw())),
        Action("שיוך שאלות למקום בעץ…", lambda: _show("AssignDialog")),
        Action("מבחן על טווח בספר…", lambda: _show("PlaceExamDialog")),
        Action("השהיית ספר…", lambda: _show("PauseDialog")),
    ], intro="המקומות בספרים: כל שאלה יכולה לשבת במקום שלה (סימן, דף, פרק…), עם תגית מקום::… "
             "הספרים האישיים והקיצורים נשמרים באוסף ועוברים בסנכרון.", order=30)
    menu.add("places", "📍  שיוך שאלות למקום בעץ…", lambda: _show("AssignDialog"))
    menu.add("places", "📚  ספרים אישיים…", lambda: lazy("places.dialogs", "choose_custom_book")(_mw()))
    menu.add("places", "📅  מבחן על טווח בספר…", lambda: _show("PlaceExamDialog"))
    menu.add("places", "⏸  השהיית ספר…", lambda: _show("PauseDialog"))
    hooks.on("browser_menus_did_init", _on_browser_menus, "browser menu: places")
    hooks.on("browser_will_show_context_menu", _on_browser_context, "browser context menu: places")
    hooks.on("reviewer_did_answer_card", lazy("places.exams", "on_answer"), "place exam after answer")
    hooks.on("browser_did_fetch_columns", lazy("places.column", "on_columns"), "browser place column")
    hooks.on("browser_did_fetch_row", lazy("places.column", "on_row"), "browser place column rows")
    events.listen("places_changed", lazy("places.exams", "invalidate"))


def _show(name: str) -> Any:
    from . import dialogs

    d = getattr(dialogs, name)(_mw())
    d.show()
    return d


def _on_profile() -> None:
    from . import store

    store.reset()
    for name, fn in (("pauses", lazy("places.pause", "sweep")), ("place exams", lazy("places.exams", "daily"))):
        try:
            fn()
        except Exception:
            log_error(name)


FEATURE = Feature(
    key="places", title="מקומות בספרים", setting="places_enabled", setup=_setup, on_profile=_on_profile,
    description="עץ הספרים, שיוך שאלות למקום (\"מקם בעץ\"), ספרים אישיים, מבחן על טווח בספר, השהיית ספר. "
                "כשכבוי: התגיות של השאלות נשארות, רק לא משתמשים בהן.")
