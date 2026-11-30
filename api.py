"""A small fixed API for other add-ons (first: "מקורות מאוצריא"), so they don't depend on the add-on's inner code.

Another add-on finds this module among the loaded ones and checks API_NAME / API_VERSION. Everything here is called
on the main thread; a function that can't do what's asked returns None / 0 / False (and never raises).

  find_place(texts)              the first text that reads as a place in the books → (book, key, label) or None
  count_at(book, key)            how many questions there are at a place
  show_place(book, key)          the place's page on the home screen → True if shown
  add_question_at(book, key)     a new question at the place → True if opened
  place_for_editor(editor)       the place typed in "מאיפה" of the add window that this Anki editor belongs to
  register_source_opener(fn)     fn(note=None, place=None, beside=None) opens a source; then "📜 מקור" shows on the
                                 question page, the add page and in the quick add window. beside (from version 2): the
                                 window where the question is being written – the source opens next to it
  side_room(on, right)           (2) the source is open on the left half of Anki's window: the home screen moves its
                                 page right of `right` (the source's right edge on the screen) – and back
"""

from __future__ import annotations

from typing import Any, Callable

from .core.errors import log_error

API_NAME = "seder_limud"
API_VERSION = 2
_opener: dict[str, Any] = {"fn": None}


def _places_on() -> bool:
    from .core import features

    return features.is_active("places")


def find_place(texts: list[str]) -> tuple | None:
    if not _places_on():
        return None
    from .places import store

    try:
        for t in texts or []:
            hit = store.resolve(str(t)) if t else None
            if hit and hit[1]:
                return hit[0], hit[1], hit[2]
    except Exception:
        log_error("api find_place")
    return None


def count_at(book: str, key: str) -> int:
    if not _places_on():
        return 0
    from .places import store

    try:
        return len(store.cids_for_place(book, key))
    except Exception:
        log_error("api count_at")
        return 0


def show_place(book: str, key: str) -> bool:
    if not _places_on():
        return False
    try:
        from .home import open_page

        open_page({"a": "place", "book": book, "key": key})
        return True
    except Exception:
        log_error("api show_place")
        return False


def add_question_at(book: str, key: str) -> bool:
    try:
        from .home import open_page

        open_page({"a": "add", "book": book, "key": key})
        return True
    except Exception:
        log_error("api add_question_at")
        return False


def place_for_editor(editor: Any) -> tuple | None:
    """Anki's editor inside the add-on's add window (a window of its own, or inside the home screen)."""
    try:
        from aqt.qt import QApplication

        from .questions.addwindow import AddPanel

        for w in QApplication.allWidgets():
            if isinstance(w, AddPanel) and getattr(w, "editor", None) is editor:
                hit = w._read_place()
                return (hit[0], hit[1]) if hit and hit[1] else None
    except Exception:
        log_error("api place_for_editor")
    return None


def register_source_opener(fn: Callable[..., Any]) -> bool:
    _opener["fn"] = fn if callable(fn) else None
    return _opener["fn"] is not None


def source_opener() -> Callable[..., Any] | None:
    """For the add-on's own pages: the function another add-on gave, or None (then no "📜 מקור")."""
    return _opener["fn"]


def open_source(note: Any = None, place: tuple | None = None, beside: Any = None) -> bool:
    fn = _opener["fn"]
    if fn is None:
        return False
    try:
        try:
            fn(note=note, place=place, beside=beside)
        except TypeError:  # an opener from before "beside" (מקורות מאוצריא 2.1)
            fn(note=note, place=place)
        return True
    except Exception:
        log_error("api open_source")
        return False


def side_room(on: bool, right: int = 0) -> bool:
    """The home screen's page moves right of the source window (on the left half of Anki's window), and back."""
    try:
        from aqt import mw
        from aqt.qt import QPoint

        web = mw.web
        px = 0
        if on:
            left = web.mapToGlobal(QPoint(0, 0)).x()
            px = max(0, int((int(right) - left) / (web.zoomFactor() or 1))) + 12
        web.eval("(function(){var r=document.getElementById('sl2'); if(!r) return;"
                 f"if({'true' if on and px else 'false'}){{r.dataset.sourceRoom='1';"
                 f"r.style.setProperty('--source-room','{px}px');}} else {{delete r.dataset.sourceRoom;}}}})();")
        return True
    except Exception:
        log_error("api side_room")
        return False
