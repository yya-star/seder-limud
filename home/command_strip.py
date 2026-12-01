"""An opt-in command bar belonging to the main window across study screens."""
from ..core.config import cfg
from ..core.errors import guard

# Stable action identifiers: settings store IDs, never translated labels.
ACTIONS = (
    ("home", "בית", "home"), ("study-all", "לימוד יומי", "play"),
    ("add", "הוספה (אנקי)", "plus"), ("browse", "דפדוף", "search"),
    ("exams", "מבחנים", "check"), ("study", "לימוד מותאם", "spark"),
    ("stats", "סטטיסטיקה", "calendar"), ("sync", "סנכרון", "sync"),
    ("quick", "הוספה מהירה", "bolt"), ("backup", "גיבוי", "download"),
    ("settings", "הגדרות", "gear"),
)
DEFAULT_ACTIONS = ["home", "study-all", "add", "browse", "exams", "stats", "sync", "settings"]

def choices():
    return [(key, title) for key, title, _ in ACTIONS]

def selected():
    value = cfg("command_strip_actions")
    if not isinstance(value, list):
        value = DEFAULT_ACTIONS
    known = dict(choices())
    return list(dict.fromkeys(k for k in value if isinstance(k, str) and k in known))

def available(key):
    from ..core.features import is_active
    if key in ("exams", "study"):
        return is_active("exams") and bool(cfg("replace_home"))
    if key == "backup":
        return is_active("data")
    return True

def invoke(key):
    from aqt import mw
    from ..core.settings import open_settings
    from . import go_home_dash, open_page
    from .bridge import dispatch
    if mw.col is None or not available(key):
        return
    from . import actions, state

    native = {"home": go_home_dash, "add": lambda: actions.open_anki_add(state.get("current_deck")), "browse": mw.onBrowse,
              "stats": mw.onStats, "sync": mw.on_sync_button_clicked, "settings": open_settings}
    if key in native:
        native[key]()
    elif key == "quick":
        from ..questions.quickwin import open_quick
        open_quick()
    elif key in ("exams", "study"):
        open_page({"a": key})
    elif key in ("study-all", "backup"):
        dispatch({"a": key})

def _callback(key):
    return guard("command strip: " + key, notify=True)(lambda: invoke(key))

_bar = None
_mode = None
_signature = None


def hide(*_args):
    if _bar is not None:
        _bar.hide()


def apply(*_args):
    global _bar, _mode, _signature
    from aqt import mw
    mode = cfg("command_strip")
    if mode not in ("icons", "compact") or mw.col is None:
        hide()
        return
    # Rebuild only when configuration or palette changes; never on every card.
    signature = (mode, tuple(selected()) if mode == "compact" else (),
                 tuple(k for k, _, _ in ACTIONS if available(k)) if mode == "compact" else (),
                 mw.palette().windowText().color().name())
    if _bar is not None and signature != _signature:
        mw.removeToolBar(_bar)
        _bar.deleteLater()
        _bar = None
    if _bar is None and mode == "compact":
        _bar = _build_compact(mw)
        _signature = signature
        _mode = mode
    if _bar is None:
        from aqt.qt import QSize, Qt, QToolBar, qconnect
        from ..core.icons import qicon
        from ..core.settings import open_settings
        from . import go_home_dash

        bar = QToolBar("פעולות", mw)
        bar.setObjectName("SederLimudCommandStrip")
        bar.setMovable(False)
        bar.setFloatable(False)
        bar.setLayoutDirection(Qt.LayoutDirection.RightToLeft)
        bar.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextUnderIcon)
        bar.setIconSize(QSize(20, 20))
        bar.setStyleSheet("QToolBar { spacing: 4px; padding: 2px; } "
                          "QToolButton { padding: 3px 9px; border: 0; border-radius: 5px; } "
                          "QToolButton:hover, QToolButton:focus { background: palette(midlight); }")
        for icon, title, action in [
            ("home", "בית", go_home_dash), ("plus", "הוספה", mw.onAddCard),
            ("search", "דפדוף", mw.onBrowse), ("calendar", "סטטיסטיקה", mw.onStats),
            ("sync", "סנכרון", mw.onSync), ("gear", "הגדרות", open_settings),
        ]:
            button = bar.addAction(qicon(icon, bar.palette().windowText().color().name()), title)
            qconnect(button.triggered, lambda checked=False, fn=action: fn())
        mw.addToolBar(Qt.ToolBarArea.TopToolBarArea, bar)
        _bar = bar
        _signature = signature
        _mode = mode
    _bar.show()



def compact_ready():
    return _bar is not None and _mode == "compact" and cfg("command_strip") == "compact"


def _build_compact(mw):
    """One native toolbar, outside the web views, so navigation never recreates it."""
    from aqt.qt import QSize, Qt, QToolBar, QToolButton, qconnect
    from ..core.icons import qicon
    from ..core import menu as menus

    bar = QToolBar("ניווט קבוע", mw)
    bar.setObjectName("SederLimudCommandStrip")
    bar.setMovable(False)
    bar.setFloatable(False)
    bar.setLayoutDirection(Qt.LayoutDirection.RightToLeft)
    bar.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextBesideIcon)
    bar.setIconSize(QSize(16, 16))
    # Native palette follows light/dark and avoids a strong coloured header.
    bar.setStyleSheet("QToolBar#SederLimudCommandStrip { background: palette(window); border: 0; "
                      "border-bottom: 1px solid palette(mid); spacing: 3px; padding: 2px 5px; } "
                      "QToolBar#SederLimudCommandStrip QToolButton { color: palette(window-text); "
                      "background: transparent; border: 1px solid transparent; border-radius: 5px; padding: 4px 7px; } "
                      "QToolBar#SederLimudCommandStrip QToolButton:hover, "
                      "QToolBar#SederLimudCommandStrip QToolButton:focus { background: palette(alternate-base); "
                      "border-color: palette(mid); }")
    color = mw.palette().windowText().color().name()
    entries = {key: (title, icon) for key, title, icon in ACTIONS if available(key)}
    chosen = [k for k in selected() if k in entries]

    def add_action(parent, key):
        title, icon = entries[key]
        act = parent.addAction(qicon(icon, color), title)
        act.setToolTip(title)
        safe = _callback(key)
        qconnect(act.triggered, lambda _checked=False, fn=safe: fn())
        return act

    for key in chosen:
        add_action(bar, key)
    # All unpinned actions stay accessible; reuse the registered module menus.
    from ..core.ui import menu as styled_menu

    more = styled_menu(bar, "עוד")
    more.setLayoutDirection(Qt.LayoutDirection.RightToLeft)
    for key in entries:
        if key not in chosen:
            add_action(more, key)
    if more.actions():
        more.addSeparator()
    for title, items in menus.sections_for_toolbar():
        submenu = more.addMenu(title)
        for label, fn in items:
            act = menus.label_with_icon(label, color, submenu)
            if isinstance(act, str):
                act = submenu.addAction(act)
            else:
                submenu.addAction(act)
            safe = guard("command strip menu: " + label, notify=True)(fn)
            qconnect(act.triggered, lambda _checked=False, f=safe: f())
    more_action = bar.addAction(qicon("more", color), "עוד")
    more_action.setMenu(more)
    button = bar.widgetForAction(more_action)
    if isinstance(button, QToolButton):
        button.setPopupMode(QToolButton.ToolButtonPopupMode.InstantPopup)
    mw.addToolBar(Qt.ToolBarArea.TopToolBarArea, bar)
    return bar
