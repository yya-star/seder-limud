"""Clean study mode: no colours, frames or decorations, and no menu bar – only the question.

Switched with a shortcut (Ctrl+Shift+F by default), the study menu, or the settings tab; it stays
on until switched off. The look itself lives in review.css / bottom.css (html.slr-clean).
"""

from __future__ import annotations


from ..core.config import cfg, set_cfg
from ..core.errors import log_error
from ..core.qt import mw as _mw


def active() -> bool:
    return bool(cfg("clean_review")) and _mw().state == "review"


def apply() -> None:
    """Put the page (and the buttons' page) in the mode the setting says, and hide / show the menu bar."""
    mw = _mw()
    if mw.state != "review":
        return
    on = "true" if active() else "false"
    js = f"document.documentElement.classList.toggle('slr-clean', {on});"
    for web in (getattr(mw.reviewer, "web", None), getattr(getattr(mw.reviewer, "bottom", None), "web", None)):
        try:
            if web is not None:
                web.eval(js)
        except Exception:
            log_error("clean mode page")
    _menubar(not active())


def _menubar(visible: bool) -> None:
    try:
        _mw().form.menubar.setVisible(visible)
    except Exception:
        log_error("clean mode menu bar")


def leave() -> None:
    """Out of the study screen: the menu bar is always back."""
    _menubar(True)


def toggle() -> None:
    from aqt.utils import tooltip

    mw = _mw()
    if mw.state != "review":
        tooltip("הממשק הנקי עובד בזמן לימוד.", parent=mw)
        return
    on = not cfg("clean_review")
    set_cfg("clean_review", on)
    apply()
    tooltip("ממשק נקי – אותו מקש מחזיר את הרגיל" if on else "הממשק הרגיל הוחזר", parent=mw, period=2200)
