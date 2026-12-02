"""Anki's own buttons in the menu bar, right next to "⌂ דף הבית": one menu, "אנקי", with the buttons
of Anki's top toolbar and of the deck list's bottom bar (דפדוף, סטטיסטיקה, סינכרון, חפיסות משותפות,
יצירת חפיסה, ייבוא…). Which ones, and in what order, is the setting anki_tabs (all of them by default).
"""

from __future__ import annotations

from typing import Any

from ..core.errors import log_error

MENU_TITLE = "אנקי"
# (2.0.54) the buttons, their names and what they do: home/bar.py (ACTIONS, ANKI_KEYS) – one list for the bar, this menu
# and the page "אנקי"
from .bar import ANKI_KEYS as ALL  # noqa: E402

DEFAULT = ALL
# where a separator goes in the menu: before the first of the bottom bar's buttons, and before the preferences
_SEP_BEFORE = {"anki-shared", "anki-prefs"}

_actions: list[Any] = []
_menu: list[Any] = []


def choices() -> list[tuple[str, str]]:
    from .bar import ACTIONS

    return [(k, ACTIONS[k].title) for k in ALL]


def build() -> None:
    """(Re)create "⌂ דף הבית" and the "אנקי" menu at the start of the menu bar."""
    from aqt import mw
    from aqt.qt import QMenu, qconnect

    from ..core.config import cfg
    from . import go_home_dash as go_home  # ⌂: the overview (home_opens_dash)
    from .bar import run

    try:
        bar = mw.form.menubar
        for a in _actions:
            try:
                bar.removeAction(a)
                a.deleteLater()
            except RuntimeError:
                pass
        _actions.clear()
        for m in _menu:
            try:
                m.deleteLater()
            except RuntimeError:
                pass
        _menu.clear()
        first = next((a for a in bar.actions() if a not in _actions), None)
        home = bar.addAction("⌂ דף הבית")
        qconnect(home.triggered, lambda _c=False: go_home())
        names = dict(choices())
        chosen = [c for c in (cfg("anki_tabs") if cfg("anki_tabs") is not None else DEFAULT) if c in names]
        menu = QMenu(MENU_TITLE, mw)
        added = False
        for cmd in chosen:
            if added and cmd in _SEP_BEFORE:
                menu.addSeparator()
            act = menu.addAction(names[cmd])
            qconnect(act.triggered, lambda _c=False, c=cmd: run(c))
            added = True
        items = [home]
        if added:
            items.append(menu.menuAction())
            _menu.append(menu)
        for act in items:
            if first is not None:
                if act is home:
                    bar.removeAction(act)
                bar.insertAction(first, act)
            elif act is not home:
                bar.addAction(act)
            _actions.append(act)
    except Exception:
        log_error("menu bar tabs")


def titles() -> list[str]:
    return [a.text() for a in _actions]


def menu_titles() -> list[str]:
    """The items of the "אנקי" menu (for the tests)."""
    if not _menu:
        return []
    return [a.text() for a in _menu[0].actions() if not a.isSeparator()]
