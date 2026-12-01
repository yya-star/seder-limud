"""Anki's top toolbar (חפיסות, הוסף, דפדוף, סטטיסטיקה, סינכרון) taken off the screen;
its buttons – and those of the deck list's bottom bar – are on the home screen's
"אנקי" page instead.

The bar is not hidden with Qt (Anki shows it again on every screen change, and hiding /
showing moved the window): its page is drawn empty, so Anki sizes it to nothing.
"""

from __future__ import annotations

from typing import Any

EMPTY = ("<style>html, body { height: 0 !important; min-height: 0 !important; margin: 0 !important; "
         "padding: 0 !important; overflow: hidden !important; } body > * { display: none !important; }</style>")


def wanted() -> bool:
    from ..core.config import cfg

    from . import active

    from .command_strip import compact_ready

    return cfg("command_strip") == "icons" or compact_ready() or (bool(cfg("hide_anki_toolbar")) and active())


def on_content(web_content: Any, context: Any) -> None:
    import aqt.toolbar

    top = getattr(aqt.toolbar, "TopToolbar", None)
    from ..core.config import cfg
    if cfg("command_strip") == "icons":
        import aqt.overview
        import aqt.reviewer
        contexts = tuple(cls for cls in (getattr(aqt.overview, "Overview", None),
                         getattr(aqt.overview, "OverviewBottomBar", None), getattr(aqt.toolbar, "BottomToolbar", None),
                         getattr(aqt.reviewer, "ReviewerBottomBar", None)) if isinstance(cls, type))
        if isinstance(context, contexts):
            web_content.head += """<style>
            body button:not(:disabled) {border-radius:6px !important; border-bottom:3px solid currentColor !important;}
            body button:focus-visible {outline:2px solid currentColor;outline-offset:2px}
            </style>"""
    if isinstance(top, type) and isinstance(context, top) and wanted():
        web_content.head += EMPTY


def apply() -> None:
    """Redraw the toolbar after the setting changed."""
    from aqt import mw

    try:
        mw.toolbar.draw()
    except Exception:
        from ..core.errors import log_error

        log_error("toolbar redraw")


# the buttons of Anki's two bars, for the "אנקי" page: (command, label, icon, tip)
BUTTONS = [
    ("anki-decks", "רשימת החפיסות של אנקי", "list", "הרשימה הרגילה של אנקי (פעם אחת)"),
    ("anki-add", "הוספה (החלון של אנקי)", "plus", "חלון ההוספה הרגיל של אנקי"),
    ("anki-browse", "דפדוף", "search", "חיפוש, עריכה והעברה של שאלות"),
    ("anki-stats", "סטטיסטיקה", "calendar", "ההתקדמות שלך"),
    ("sync", "סינכרון", "sync", "סינכרון עם AnkiWeb"),
    ("anki-shared", "קבלת חפיסות משותפות", "import", "חפיסות שאחרים שיתפו ב-AnkiWeb"),
    ("anki-create", "יצירת חפיסה", "deck", "חפיסה חדשה"),
    ("anki-import", "ייבוא קובץ", "import", "ייבוא חפיסה או קובץ"),
    ("anki-export", "ייצוא", "download", "ייצוא חפיסה או האוסף"),
    ("anki-prefs", "העדפות של אנקי", "gear", "ההגדרות של אנקי עצמו"),
]
