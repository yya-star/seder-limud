"""The window around Anki: a coloured menu bar and (on Windows) a dark title bar.

Both are optional and off by default. When they are turned off again, only what
this add-on set is undone, so other add-ons that style the menu bar keep theirs.
"""

from __future__ import annotations

from ..core.errors import log_error

import sys

from aqt import mw

from ..core.config import cfg
from .theme import _mix, colors, font_stack, is_night, px

_state = {"menubar": False, "titlebar": None}


def menubar_qss() -> str:
    c = colors()
    night = is_night()
    bar = c["surface"] if night else _mix(c["accent"], "#000000", 0.2)
    text = c["text"] if night else "#f3e8cd"
    gold = c["gold"]
    return f"""
QMenuBar {{ background: {bar}; color: {text}; border-bottom: 1px solid {gold}; padding: 1px 6px;
    font-family: {font_stack()}; font-size: {px(13)}px; }}
QMenuBar::item {{ background: transparent; padding: 3px 10px; border-radius: 6px; }}
QMenuBar::item:selected, QMenuBar::item:pressed {{ background: {_mix(bar, gold, 0.4)}; color: #fff3c4; }}
QMenu {{ background: {c['surface']}; color: {c['text']}; border: 1px solid {gold}; padding: 4px; }}
QMenu::item {{ padding: 4px 22px; border-radius: 5px; }}
QMenu::item:selected {{ background: {c['accent_soft']}; color: {c['accent']}; }}
QMenu::item:disabled {{ color: {c['muted']}; }}
QMenu::separator {{ height: 1px; background: {gold}; margin: 4px 8px; }}
"""


def apply_menubar() -> None:
    try:
        bar = mw.form.menubar
    except Exception:
        return
    if cfg("style_menubar"):
        bar.setStyleSheet(menubar_qss())
        _state["menubar"] = True
    elif _state["menubar"]:
        bar.setStyleSheet("")
        _state["menubar"] = False


def _set_dark_titlebar(widget, on: bool) -> bool:
    """Windows 10/11: ask the window manager for a dark title bar."""
    if not sys.platform.startswith("win"):
        return False
    try:
        import ctypes

        hwnd = int(widget.winId())
        value = ctypes.c_int(1 if on else 0)
        dwm = ctypes.windll.dwmapi
        # 20 = DWMWA_USE_IMMERSIVE_DARK_MODE (Windows 11 / new Windows 10); 19 on older builds
        for attr in (20, 19):
            if dwm.DwmSetWindowAttribute(hwnd, attr, ctypes.byref(value), ctypes.sizeof(value)) == 0:
                return True
    except Exception:
        log_error()
    return False


def apply_titlebar() -> None:
    want = bool(cfg("dark_titlebar"))
    if not want and _state["titlebar"] is None:
        return  # never touched it
    if _set_dark_titlebar(mw, want):
        _state["titlebar"] = want


def apply_chrome() -> None:
    apply_menubar()
    apply_titlebar()
