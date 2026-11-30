"""An opt-in command bar belonging to the main window across study screens."""
from ..core.config import cfg

_bar = None


def hide(*_args):
    if _bar is not None:
        _bar.hide()


def apply(*_args):
    global _bar
    from aqt import mw
    if cfg("command_strip") != "icons" or mw.col is None:
        hide()
        return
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
    _bar.show()
