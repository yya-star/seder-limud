"""Windows without the Windows frame (from בור סוד's modern_windows, rebuilt): the browser, Anki's add and edit
windows and the add-on's add window get a title bar of their own, in the colours of the look – drag it to move,
double-click to enlarge, ─ ☐ ✕ – and thin edges to resize (startSystemResize: snapping to the screen's sides
works). The window stays Anki's window: menus, buttons and keys as before.

Off by default (frameless_windows): on some computers a window without a frame jumps or won't resize – then
it's turned off again in the settings, and windows opened afterwards are ordinary. A window is changed only
before it is first shown, so nothing on the screen jumps."""

from __future__ import annotations

import sys
from typing import Any

from ..core.config import cfg
from ..core.errors import log_error

M = 6  # the width of the edges for resizing


def qss() -> str:
    from .theme import _mix, colors, font_stack, is_night, px

    c = colors()
    night = is_night()
    bar = c["surface"] if night else _mix(c["accent"], "#000000", 0.2)
    text = c["text"] if night else "#f3e8cd"
    gold = c["gold"]
    return f"""
#slTitleBar {{ background: {bar}; border-bottom: 2px solid {gold}; }}
#slTitleBar QLabel {{ color: {text}; font-family: {font_stack()}; font-size: {px(14)}px; font-weight: bold;
  padding: 0 10px; background: transparent; }}
#slWinBtns {{ background: transparent; }}
#slWinBtns QPushButton {{ min-width: 30px; max-width: 30px; min-height: 24px; max-height: 24px; padding: 0;
  border-radius: 12px; border: 1px solid {gold}; color: {text}; font-size: 12px; background: transparent; margin: 0 2px; }}
#slWinBtns QPushButton:hover {{ background: {_mix(bar, gold, 0.45)}; }}
#slWinBtns QPushButton#slClose:hover {{ background: #b03a2e; color: #fff; border-color: #7a1f1f; }}
"""


def _round_corners(win: Any) -> None:
    """Windows 11: rounded corners also without a frame."""
    if sys.platform != "win32":
        return
    try:
        import ctypes

        pref = ctypes.c_int(2)  # DWMWCP_ROUND
        ctypes.windll.dwmapi.DwmSetWindowAttribute(int(win.winId()), 33, ctypes.byref(pref), 4)
    except Exception:
        pass


def _buttons(win: Any) -> Any:
    from aqt.qt import QHBoxLayout, QPushButton, Qt, QWidget

    box = QWidget()
    box.setObjectName("slWinBtns")
    lay = QHBoxLayout(box)
    lay.setContentsMargins(4, 3, 6, 3)
    lay.setSpacing(2)

    def toggle() -> None:
        win.showNormal() if win.isMaximized() else win.showMaximized()

    box.maxbtn = None
    for name, text, tip, fn in (("slMin", "─", "מזעור", win.showMinimized), ("slMax", "☐", "הגדלה / שחזור", toggle),
                                ("slClose", "✕", "סגירה", win.close)):
        b = QPushButton(text)
        b.setObjectName(name)
        b.setToolTip(tip)
        b.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        b.clicked.connect(lambda _c=False, f=fn: f())
        lay.addWidget(b)
        if name == "slMax":
            box.maxbtn = b
    return box


def _title_bar(win: Any) -> tuple[Any, Any]:
    from aqt.qt import QHBoxLayout, QLabel, Qt, QWidget

    bar = QWidget()
    bar.setObjectName("slTitleBar")
    bar.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
    lay = QHBoxLayout(bar)
    lay.setContentsMargins(6, 2, 2, 2)
    label = QLabel(win.windowTitle())
    lay.addWidget(label, 1)
    btns = _buttons(win)
    lay.addWidget(btns)
    win.windowTitleChanged.connect(label.setText)
    bar.setFixedHeight(34)
    return bar, btns


class _Mover:
    """Drag and double-click on the title bar (or an empty spot of the menu bar); resize at the edges."""

    def __new__(cls, win: Any, drag: Any, btns: Any) -> Any:
        from aqt.qt import QEvent, QMenuBar, QObject, Qt

        class Mover(QObject):
            def _edges(self, pos: Any) -> Any:
                if win.isMaximized():
                    return None
                r = win.rect()
                e = Qt.Edge(0)
                if pos.x() <= M:
                    e |= Qt.Edge.LeftEdge
                if pos.x() >= r.width() - M:
                    e |= Qt.Edge.RightEdge
                if pos.y() <= M:
                    e |= Qt.Edge.TopEdge
                if pos.y() >= r.height() - M:
                    e |= Qt.Edge.BottomEdge
                return e if e != Qt.Edge(0) else None

            def eventFilter(self, obj: Any, ev: Any) -> bool:  # noqa: N802
                try:
                    t = ev.type()
                    if obj is win:
                        if t == QEvent.Type.MouseMove:
                            e = self._edges(ev.position().toPoint())
                            C = Qt.CursorShape
                            if e is None:
                                win.unsetCursor()
                            elif e in (Qt.Edge.LeftEdge, Qt.Edge.RightEdge):
                                win.setCursor(C.SizeHorCursor)
                            elif e in (Qt.Edge.TopEdge, Qt.Edge.BottomEdge):
                                win.setCursor(C.SizeVerCursor)
                            elif e in (Qt.Edge.LeftEdge | Qt.Edge.TopEdge, Qt.Edge.RightEdge | Qt.Edge.BottomEdge):
                                win.setCursor(C.SizeFDiagCursor)
                            else:
                                win.setCursor(C.SizeBDiagCursor)
                        elif t == QEvent.Type.MouseButtonPress and ev.button() == Qt.MouseButton.LeftButton:
                            e = self._edges(ev.position().toPoint())
                            if e is not None and win.windowHandle():
                                win.windowHandle().startSystemResize(e)
                                return True
                        elif t == QEvent.Type.WindowStateChange:
                            m = 0 if win.isMaximized() else M
                            win.setContentsMargins(m, m, m, m)
                            if btns.maxbtn is not None:
                                btns.maxbtn.setText("❐" if win.isMaximized() else "☐")
                        return False
                    if obj is drag:
                        on_item = isinstance(obj, QMenuBar) and obj.actionAt(ev.position().toPoint()) is not None
                        if t == QEvent.Type.MouseButtonPress and ev.button() == Qt.MouseButton.LeftButton and not on_item:
                            if win.windowHandle():
                                win.windowHandle().startSystemMove()
                                return True
                        elif t == QEvent.Type.MouseButtonDblClick and ev.button() == Qt.MouseButton.LeftButton and not on_item:
                            win.showNormal() if win.isMaximized() else win.showMaximized()
                            return True
                except Exception:
                    pass
                return False

        return Mover(win)


def make_frameless(win: Any) -> bool:
    """Before the window is first shown. A main window: the menu bar is also the title bar (the buttons in its
    corner), or a title bar of its own; a dialog: a title bar at the top of its layout."""
    from aqt.qt import QDialog, QMainWindow, QMenuBar, Qt

    if getattr(win, "_sl_frameless", False) or not cfg("frameless_windows") or win.isVisible():
        return False
    if isinstance(win, QMainWindow):
        menubar = win.menuWidget()
        if isinstance(menubar, QMenuBar):
            btns = _buttons(win)
            menubar.setCornerWidget(btns, Qt.Corner.TopRightCorner)
            menubar.setMinimumHeight(34)
            drag = menubar
        else:
            drag, btns = _title_bar(win)
            win.setMenuWidget(drag)
    elif isinstance(win, QDialog) and win.layout() is not None and hasattr(win.layout(), "insertWidget"):
        drag, btns = _title_bar(win)
        win.layout().insertWidget(0, drag)
    else:
        return False
    win._sl_frameless = True
    win.setWindowFlags(win.windowFlags() | Qt.WindowType.FramelessWindowHint)
    win.setContentsMargins(M, M, M, M)
    win.setMouseTracking(True)
    mover = _Mover(win, drag, btns)
    win._sl_mover = mover
    win.installEventFilter(mover)
    drag.installEventFilter(mover)
    win.setStyleSheet((win.styleSheet() or "") + qss())
    _round_corners(win)
    return True


def _safe(win: Any) -> None:
    try:
        make_frameless(win)
    except Exception:
        log_error("frameless window")


def on_editor(editor: Any) -> None:
    win = getattr(editor, "parentWindow", None)
    if win is not None and type(win).__name__ in ("EditCurrent", "NewEditCurrent"):
        _safe(win)


def setup() -> None:
    from ..core import hooks

    hooks.on("browser_will_show", _safe, "frameless browser")
    hooks.on("editor_did_init", on_editor, "frameless edit window")
    from ..core import events

    events.listen("window_will_show", _safe)  # the add-on's own add window (questions/addwindow.py)
