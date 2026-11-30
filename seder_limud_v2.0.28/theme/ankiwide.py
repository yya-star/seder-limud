"""Small touches on Anki's own windows (from בור סוד), each with its own setting in the "מראה" tab:

  style_stats      the statistics window in the add-on's look (fonts, rounded boxes, gold headings)
  nice_tooltips    tooltips in cream and gold (dark in dark mode) everywhere in Anki
  browser_sidebar  a "סדר לימוד" section at the top of the browser's sidebar: due today, studied
                   today, forgotten again and again, new, suspended, without a place
  desktop_shortcut a button: a "סדר לימוד" shortcut on the desktop that opens Anki (Windows)
"""

from __future__ import annotations

import os
from typing import Any

from ..core.config import cfg
from ..core.errors import log_error
from ..core.qt import mw as _mw

_TIP_MARK = "/* seder-limud tooltips */"
OPEN_KEY = "sederLimudSidebarOpen"


def _night() -> bool:
    try:
        from aqt.theme import theme_manager

        return bool(theme_manager.night_mode)
    except Exception:
        return False


# ---------------------------------------------------------------- the statistics window

STATS_CSS = """
body { font-family: "Assistant", "Segoe UI", Arial, sans-serif !important; }
h1, h2, .graph h1, .title { color: %(gold)s !important; font-family: "Frank Ruhl Libre", "David", serif !important; }
.graph, .card { border-radius: 14px !important; border: 1px solid %(line)s !important; box-shadow: 0 4px 14px rgba(0,0,0,.06) !important; }
"""


def on_stats(dialog: Any) -> None:
    if not cfg("style_stats"):
        return
    web = getattr(getattr(dialog, "form", None), "web", None)
    if web is None:
        return
    colors = {"gold": "#d8b46a", "line": "#2f3440"} if _night() else {"gold": "#8a6a24", "line": "#e4ddd0"}
    css = STATS_CSS % colors
    js = ("(function(c){var s=document.getElementById('slr-stats');if(!s){s=document.createElement('style');"
          "s.id='slr-stats';document.head.appendChild(s);}s.textContent=c;})(%s);")

    def inject(_ok: bool = True) -> None:
        import json

        try:
            web.eval(js % json.dumps(css))
        except Exception:
            log_error("stats look")

    try:
        web.loadFinished.connect(inject)
    except Exception:
        log_error("stats look hook")


# ---------------------------------------------------------------- tooltips


def tooltip_qss() -> str:
    if _night():
        bg, fg, line = "#2a2f3a", "#ece7dc", "#8a6d2a"
    else:
        bg, fg, line = "#fff8e6", "#3a2a17", "#c9a227"
    return (f"{_TIP_MARK}\nQToolTip {{ background: {bg}; color: {fg}; border: 1px solid {line}; border-radius: 6px; "
            f"padding: 4px 8px; font-size: 13px; }}\n")


def apply_tooltips(*_a: Any) -> None:
    """Add (or take away) the tooltip style on the whole application. Anki replaces the
    application's style sheet when the theme changes – so this runs again after it."""
    try:
        from aqt.qt import QApplication

        app = QApplication.instance()
        if app is None:
            return
        sheet = app.styleSheet() or ""
        if _TIP_MARK in sheet:
            sheet = sheet[:sheet.index(_TIP_MARK)]
        if cfg("nice_tooltips"):
            sheet += tooltip_qss()
        if sheet != (app.styleSheet() or ""):
            app.setStyleSheet(sheet)
    except Exception:
        log_error("tooltips")


# ---------------------------------------------------------------- the browser's sidebar


def _searches() -> list[tuple[str, str]]:
    from ..core import features

    lapses = 4
    try:
        from ..core.config import DEFAULTS

        if "leech_lapses" in DEFAULTS:
            lapses = max(1, int(cfg("leech_lapses") or 4))
    except Exception:
        pass
    out = [("ממתינות היום", "is:due"), ("נלמדו היום", "rated:1"), ("שכחתי היום", "rated:1:1"),
           ("נשכחות שוב ושוב", f"prop:lapses>={lapses}"), ("חדשות", "is:new"), ("מושהות", "is:suspended")]
    if features.is_active("places"):
        out.append(("בלי מקום בספרים", "-tag:מקום::*"))
    return out


def on_sidebar(handled: bool, root: Any, stage: Any, browser: Any) -> bool:
    """A section of our own above Anki's saved searches (Anki still builds all of its own)."""
    if not cfg("browser_sidebar"):
        return handled
    try:
        from anki.collection import SearchNode
        from aqt.browser.sidebar import SidebarStage
        from aqt.browser.sidebar.item import SidebarItem, SidebarItemType

        if stage is not SidebarStage.SAVED_SEARCHES:
            return handled
        col = _mw().col

        def remember(open_: bool) -> None:
            col.set_config(OPEN_KEY, bool(open_))

        icon = "icons:clock-outline.svg"
        sec = SidebarItem("סדר לימוד", icon, on_expanded=remember, expanded=bool(col.get_config(OPEN_KEY, True)),
                          item_type=SidebarItemType.CUSTOM)
        root.add_child(sec)
        for name, search in _searches():
            sec.add_simple(name, icon, SidebarItemType.CUSTOM, SearchNode(parsable_text=search))
    except Exception:
        log_error("browser sidebar")
    return handled


# ---------------------------------------------------------------- a shortcut on the desktop (Windows)


def _desktop() -> str:
    try:
        from aqt.qt import QStandardPaths

        loc = QStandardPaths.StandardLocation.DesktopLocation
        return QStandardPaths.writableLocation(loc) or os.path.join(os.path.expanduser("~"), "Desktop")
    except Exception:
        return os.path.join(os.path.expanduser("~"), "Desktop")


def _anki_shortcut() -> str:
    """An existing "Anki" shortcut (desktop or start menu), to copy its target."""
    places = [_desktop(), os.path.join(os.environ.get("APPDATA", ""), r"Microsoft\Windows\Start Menu\Programs"),
              os.path.join(os.environ.get("PROGRAMDATA", ""), r"Microsoft\Windows\Start Menu\Programs")]
    for p in places:
        for name in ("Anki.lnk", r"Anki\Anki.lnk"):
            path = os.path.join(p, name)
            if p and os.path.isfile(path):
                return path
    return ""


def make_desktop_shortcut() -> None:
    """A new "סדר לימוד" shortcut on the desktop that opens Anki – Anki's own shortcuts are not touched."""
    import sys

    from aqt.utils import showInfo, tooltip

    mw = _mw()
    if not sys.platform.startswith("win"):
        showInfo("קיצור דרך בשולחן העבודה נוצר כאן רק ב-Windows.", parent=mw, title="סדר לימוד")
        return
    try:
        import win32com.client  # Anki on Windows comes with pywin32

        shell = win32com.client.Dispatch("WScript.Shell")
        src = _anki_shortcut()
        new = shell.CreateShortcut(os.path.join(_desktop(), "סדר לימוד.lnk"))
        if src:
            old = shell.CreateShortcut(src)
            new.TargetPath, new.Arguments = old.TargetPath, old.Arguments
            new.WorkingDirectory, new.IconLocation = old.WorkingDirectory, old.IconLocation
        else:
            new.TargetPath = sys.executable
            new.WorkingDirectory = os.path.dirname(sys.executable)
        new.Description = "אנקי עם סדר לימוד"
        new.Save()
        tooltip("נוצר קיצור דרך \"סדר לימוד\" בשולחן העבודה ✔", parent=mw, period=3000)
    except Exception:
        log_error("desktop shortcut")
        showInfo("לא הצלחתי ליצור את קיצור הדרך. הפרטים נרשמו ביומן התקלות.", parent=mw, title="סדר לימוד")


def setup() -> None:
    from ..core import hooks

    hooks.on("stats_dialog_will_show", on_stats, "stats look")
    hooks.on("theme_did_change", apply_tooltips, "tooltips after theme change")
    hooks.filter("browser_will_build_tree", on_sidebar, "browser sidebar section")
