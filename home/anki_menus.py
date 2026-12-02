"""(2.0.49) Anki's menus (קובץ, עריכה, כלים…) in one button of the bar – the setting bar_anki_menus, off by default.

While the bar is on the screen, the menu bar is squeezed to no height – not hidden: a hidden menu bar would take its
actions' keyboard shortcuts with it (Ctrl+Shift+… of Anki and of other add-ons), and Alt would no longer open it.
The button opens the original menus – the same QAction objects, so everything other add-ons put there is in it, with
its shortcut, its tick and its state – never copies. The way back is always there: "החזר את שורת התפריטים" at the
end of the menu, the same in "עוד", and the switch in the bar's editor. When the bar is not on the screen (the home
screen only, and another screen is shown; the profile closes; the home screen is off) the menu bar comes back.
review/clean.py hides the menu bar in the clean study mode with setVisible – a different thing, so the two don't clash.
"""

from __future__ import annotations

from typing import Any

from ..core.config import cfg
from ..core.errors import log_error

_squeezed = {"on": False}
QT_MAX = 16777215


def wanted() -> bool:
    """The setting is on, and the bar is on this screen."""
    from aqt import mw

    from . import bar

    if not cfg("bar_anki_menus") or mw.col is None:
        return False
    host = bar.toolbar_host()
    if host in ("ours", "both"):
        return True  # the bar is on every screen (inside Anki's toolbar)
    from . import active

    return active() and mw.state == "deckBrowser"  # the bar only in the home page


def sync(*_a: Any) -> None:
    """Squeeze or restore the menu bar, as wanted now."""
    try:
        _apply(wanted())
    except Exception:
        log_error("Anki's menus in the bar")
        restore()


def _apply(squeeze: bool) -> None:
    from aqt import mw

    menubar = mw.form.menubar
    if squeeze and not _squeezed["on"]:
        menubar.setMaximumHeight(0)
        _squeezed["on"] = True
    elif not squeeze and _squeezed["on"]:
        restore()


def restore(*_a: Any) -> None:
    from aqt import mw

    try:
        mw.form.menubar.setMaximumHeight(QT_MAX)
    except Exception:
        pass
    _squeezed["on"] = False


def squeezed() -> bool:
    return _squeezed["on"]


def build_menu(parent: Any = None) -> Any:
    """A menu with Anki's menus in it – the original menus, shared (not copied) – and the way back."""
    from aqt import mw

    from ..core.ui import menu as styled_menu

    m = styled_menu(parent or mw)
    for action in mw.form.menubar.actions():
        if action.isSeparator() or not action.isVisible():
            continue
        m.addAction(action)  # the same QAction: its submenu, shortcut and state come along
    m.addSeparator()
    back = m.addAction("החזר את שורת התפריטים")
    back.triggered.connect(lambda _c=False: turn_off())
    return m


def popup(*_a: Any) -> None:
    from aqt.qt import QCursor

    m = build_menu()
    try:
        m.exec(QCursor.pos())
    finally:
        for a in list(m.actions()):  # let go of Anki's actions before the menu goes (they belong to the menu bar)
            m.removeAction(a)
        m.deleteLater()


def turn_off() -> None:
    from ..core.config import set_cfg

    restore()
    set_cfg("bar_anki_menus", False)
