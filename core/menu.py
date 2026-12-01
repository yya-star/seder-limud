"""The "סדר לימוד" menus in Anki's menu bar.

Each part adds its own items, in a named section:

    menu.add("data", "⤓  גיבוי מלא עכשיו", backup_now)

The sections are shown as several menus (לימוד, מבחנים, הוספה, ספרים, נתונים, and "סדר לימוד" itself for
the rest), so nothing is buried in one long list; the setting menu_layout = "single" puts them all in one
menu again, a separator between sections. Callbacks are called without arguments (Qt's `checked` is
dropped) and their errors are logged and reported to the user instead of reaching Anki.
"""

from __future__ import annotations

from typing import Any, Callable

from .errors import guard, log_error

def _title() -> str:
    """"סדר לימוד"; the trial package (installed next to 1.x) says so in its name."""
    import json
    import os

    try:
        with open(os.path.join(os.path.dirname(os.path.dirname(__file__)), "manifest.json"), encoding="utf-8") as f:
            package = json.load(f).get("package", "")
    except (OSError, ValueError):
        package = ""
    return "סדר לימוד 2 (ניסיון)" if package.endswith("_alpha") else "סדר לימוד"


TITLE = _title()
SECTIONS = ["main", "study", "places", "exams", "add", "data", "settings", "help"]

# the menus of the split layout: (title, sections in it); the last one keeps the add-on's own name
MENUS = [("לימוד", ["study"]), ("מבחנים", ["exams"]), ("הוספה", ["add"]), ("ספרים", ["places"]),
         ("נתונים", ["data"]), (TITLE, ["main", "settings", "help"])]

_items: dict[str, list[tuple[str, Callable[[], Any]]]] = {s: [] for s in SECTIONS}
_menus: list[Any] = []
_built = False


def _layout() -> list[tuple[str, list[str]]]:
    from .config import cfg

    return MENUS if cfg("menu_layout") != "single" else [(TITLE, SECTIONS)]


def add(section: str, label: str, fn: Callable[[], Any]) -> None:
    if section not in _items:
        section = "help"
    _items[section].append((label, fn))
    if _built:
        build()


def build() -> None:
    """Create (or recreate) the menus. Called once the main window exists, and when the layout changes."""
    global _built
    try:
        from aqt import mw
        from aqt.qt import Qt, qconnect

        from .ui import menu as styled_menu

        bar = mw.form.menubar
        for m in _menus:
            try:
                bar.removeAction(m.menuAction())
                m.deleteLater()
            except RuntimeError:
                pass
        _menus.clear()
        color = _icon_color()
        for title, sections in _layout():
            if not any(_items[sec] for sec in sections):
                continue
            menu = styled_menu(mw, title)
            menu.setLayoutDirection(Qt.LayoutDirection.RightToLeft)
            try:
                bar.insertMenu(mw.form.menuHelp.menuAction(), menu)
            except Exception:
                bar.addMenu(menu)
            _menus.append(menu)
            first = True
            for section in sections:
                if not _items[section]:
                    continue
                if not first:
                    menu.addSeparator()
                first = False
                for label, fn in _items[section]:
                    item = label_with_icon(label, color, menu)
                    act = menu.addAction(item) if isinstance(item, str) else item
                    if not isinstance(item, str):
                        menu.addAction(act)
                    safe = guard(f"menu: {label}", notify=True)(fn)
                    qconnect(act.triggered, lambda _checked=False, f=safe: f())
        _built = True
    except Exception:
        log_error("menu build")


def _icon_color() -> str:
    try:
        from ..theme.theme import colors

        return colors()["accent"]
    except Exception:
        return "#1f3a5f"


def label_with_icon(label: str, color: str, parent: Any) -> Any:
    """A line icon instead of the emoji at the start of the label (emoji look different on
    every computer). If the icon can't be drawn, the label stays as written."""
    from aqt.qt import QAction

    from . import icons

    name, text = icons.split_label(label)
    icon = icons.qicon(name, color) if name else None
    if icon is None:
        return label
    act = QAction(icon, text, parent)
    act.setData(label)
    return act


def labels() -> list[str]:
    """The menu as it is now (for tests and diagnostics)."""
    out: list[str] = []
    for menu in _menus:
        out += [(a.data() or a.text()) if not a.isSeparator() else "—" for a in menu.actions()]
    return out


def sections_for_toolbar():
    """Read-only snapshot of registered groups for the persistent toolbar."""
    return [(title, tuple(item for section in sections for item in _items[section]))
            for title, sections in MENUS if any(_items[section] for section in sections)]
