"""Shared widgets and the look of the add-on's windows.

The colours come from a "style provider" (the theme part registers one); until
then a plain, quiet default is used. Object names used by the style:
SLTitle (a window's heading), SLMuted (a grey explanation), SLPrimary (the main button).
"""

from __future__ import annotations

from typing import Any, Callable

from .qt import rtl

_provider: Callable[[], str] | None = None

DEFAULT_QSS = """
QLabel#SLTitle { font-size: 17px; font-weight: 700; margin-bottom: 2px; }
QLabel#SLMuted { color: palette(placeholder-text); }
QLabel#SLResult { font-size: 15px; font-weight: 700; margin: 6px 0; }
QPushButton#SLPrimary { font-weight: 700; padding: 5px 14px; }
"""


def set_style_provider(fn: Callable[[], str]) -> None:
    global _provider
    _provider = fn


_menu_provider: list[Callable[[], str]] = []


def set_menu_style_provider(fn: Callable[[], str]) -> None:
    """(2.0.37) The look part gives the add-on's menus their style (menus_style); without it – Anki's menus."""
    _menu_provider[:] = [fn]


def menu(parent: Any = None, title: str = "") -> Any:
    """A menu of the add-on (a deck's ⋯, the sort, the menu bar, the fixed menu's "עוד"): rounded, roomy, in the look's
    colours – its sub-menus too. Plain if the style is off or fails."""
    from aqt.qt import QMenu, Qt

    m = QMenu(title, parent) if title else QMenu(parent)
    m.setLayoutDirection(Qt.LayoutDirection.RightToLeft)
    qss = ""
    if _menu_provider:
        try:
            qss = _menu_provider[0]() or ""
        except Exception:
            from .errors import log_error

            log_error("menu style")
    if qss:
        m.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)  # (the rounded corners show)
        m.setStyleSheet(qss)
    return m


def dialog_qss() -> str:
    if _provider:
        try:
            return _provider()
        except Exception:
            from .errors import log_error

            log_error("style provider")
    return DEFAULT_QSS


def style_dialog(dlg: Any, title: str | None = None, min_width: int | None = None, *, fit: bool = True) -> None:
    if title is not None:
        dlg.setWindowTitle(title)
    dlg.setLayoutDirection(rtl())
    dlg.setStyleSheet(dialog_qss())
    if min_width:
        dlg.setMinimumWidth(min_width)
    if fit:
        fit_when_shown(dlg)


# ---------------------------------------------------------------- windows that fit the screen
# On a small screen (or with Windows set to 125–150%) a window can be taller than the
# screen, and its bottom buttons are cut off. When a window of the add-on is first shown it
# is made to fit: if its content is too tall, the content scrolls and the last row (the
# buttons) stays fixed at the bottom; the window is kept inside the screen.


def available_screen(dlg: Any) -> Any:
    """The free area of the screen the window is on (SL_SCREEN="1092x614" pretends a size – for checks)."""
    import os

    from aqt.qt import QApplication, QRect

    fake = os.environ.get("SL_SCREEN", "")
    if "x" in fake:
        w, h = (int(x) for x in fake.lower().split("x", 1))
        return QRect(0, 0, w, h)
    scr = (dlg.screen() if hasattr(dlg, "screen") else None) or QApplication.primaryScreen()
    return scr.availableGeometry()


def make_scrollable(dlg: Any) -> bool:
    """Move the window's content (all but its last row) into a scroll area. → done?"""
    from aqt.qt import QFrame, QScrollArea, QVBoxLayout, QWidget

    lay = dlg.layout()
    if lay is None or getattr(dlg, "_sl_scroll", None) is not None or lay.count() < 2:
        return False
    items = [lay.takeAt(0) for _ in range(lay.count())]
    footer = items.pop()
    inner = QWidget()
    il = QVBoxLayout(inner)
    il.setContentsMargins(0, 0, 4, 0)
    for it in items:
        if it.widget() is not None:
            il.addWidget(it.widget())
        elif it.layout() is not None:
            il.addLayout(it.layout())
        else:
            il.addItem(it)
    sa = QScrollArea(dlg)
    sa.setWidgetResizable(True)
    sa.setFrameShape(QFrame.Shape.NoFrame)
    sa.setWidget(inner)
    lay.addWidget(sa, 1)
    if footer.widget() is not None:
        lay.addWidget(footer.widget())
    elif footer.layout() is not None:
        lay.addLayout(footer.layout())
    else:
        lay.addItem(footer)
    dlg._sl_scroll = sa
    return True


def fit_to_screen(dlg: Any, *, scroll: bool = True) -> None:
    av = available_screen(dlg)
    max_w, max_h = int(av.width() * 0.96), int(av.height() * 0.92)
    if dlg.minimumWidth() > max_w:
        dlg.setMinimumWidth(max_w)
    hint = dlg.sizeHint()
    if scroll and max(hint.height(), dlg.minimumSizeHint().height(), dlg.height()) > max_h:
        make_scrollable(dlg)
    if dlg.minimumHeight() > max_h:
        dlg.setMinimumHeight(max_h)
    dlg.setMaximumSize(max(max_w, 200), max(max_h, 200))
    w = min(max(dlg.width(), dlg.sizeHint().width()), max_w)
    h = min(max(dlg.height(), min(dlg.sizeHint().height(), max_h)), max_h)
    dlg.resize(w, h)
    dlg.setMaximumSize(16777215, 16777215)
    g = dlg.frameGeometry()
    x = min(max(g.x(), av.x()), av.x() + av.width() - g.width())
    y = min(max(g.y(), av.y()), av.y() + av.height() - g.height())
    if (x, y) != (g.x(), g.y()):
        dlg.move(max(av.x(), x), max(av.y(), y))


def fit_when_shown(dlg: Any) -> None:
    from aqt.qt import QEvent, QObject, QTimer

    if getattr(dlg, "_sl_fit", None) is not None:
        return

    class _Fit(QObject):
        def eventFilter(self, obj: Any, ev: Any) -> bool:
            if ev.type() == QEvent.Type.Show and not getattr(obj, "_sl_fitted", False):
                obj._sl_fitted = True
                QTimer.singleShot(0, lambda: _safe_fit(obj))
            return False

    f = _Fit(dlg)
    dlg.installEventFilter(f)
    dlg._sl_fit = f


def _safe_fit(dlg: Any) -> None:
    try:
        fit_to_screen(dlg)
    except RuntimeError:
        pass  # the window was closed meanwhile
    except Exception:
        from .errors import log_error

        log_error("fit window to screen")


def scrolled(parent: Any, page: Any, **keep: Any) -> Any:
    """(2.0.54) A settings tab that scrolls: the page in a scroll area that carries its save() and page, and whatever
    else is given (the tests and the settings window reach the page's widgets through the tab)."""
    from aqt.qt import QScrollArea

    sa = QScrollArea(parent)
    sa.setWidgetResizable(True)
    sa.setWidget(page)
    sa.page = page
    if hasattr(page, "save"):
        sa.save = page.save
    for name, value in keep.items():
        setattr(sa, name, value)
    return sa


def show_tab(widget: Any, name: str) -> None:
    """(2.0.54) Switch the settings window that holds this widget to the tab of this name."""
    from aqt.qt import QTabWidget

    tabs = widget.window().findChild(QTabWidget)
    if tabs is None:
        return
    for i in range(tabs.count()):
        if tabs.tabText(i) == name:
            tabs.setCurrentIndex(i)


def label(text: str, obj: str = "", wrap: bool = True) -> Any:
    from aqt.qt import QLabel

    lab = QLabel(text)
    if obj:
        lab.setObjectName(obj)
    lab.setWordWrap(wrap)
    return lab


def title(text: str) -> Any:
    return label(text, "SLTitle")


def note(text: str) -> Any:
    """A muted, wrapping explanation line."""
    return label(text, "SLMuted")


def button(text: str, fn: Callable[[], Any] | None = None, primary: bool = False, tip: str = "") -> Any:
    from aqt.qt import QPushButton, qconnect

    b = QPushButton(text)
    if primary:
        b.setObjectName("SLPrimary")
    if tip:
        b.setToolTip(tip)
    if fn is not None:
        qconnect(b.clicked, lambda _c=False: fn())
    return b


def buttons_row(*widgets: Any, stretch_first: bool = True) -> Any:
    from aqt.qt import QHBoxLayout

    row = QHBoxLayout()
    if stretch_first:
        row.addStretch()
    for w in widgets:
        row.addWidget(w)
    return row
