"""The add-on's settings window ("הגדרות התוסף…" in the menu, and Anki's Config
button in the add-ons list).

The first tab, "חלקי התוסף", turns each part on or off (read at start-up, so a
change takes effect after Anki restarts). Parts may add tabs of their own:

    settings.add_tab("מראה", build)   # build(parent) → QWidget, optionally with a save() method
    settings.add_fields("תזמון", [Field(...), ...])   # or a tab from a list of fields (core/settings_form.py)

Everything the add-on lets you set is in this one window, a tab per part.
"""

from __future__ import annotations

from typing import Any, Callable

from . import config, features
from .errors import log_error
from .ui import button, label, note, scrolled, style_dialog, title

_tabs: list[tuple[int, str, Callable[[Any], Any]]] = []
_STATUS = {"on": "פעיל", "off": "כבוי", "failed": "נכשל בהפעלה – ראו יומן התקלות", "": ""}


def add_tab(name: str, build: Callable[[Any], Any], order: int = 50) -> None:
    """A tab of the settings window (tabs are shown by order, then by when they were added)."""
    _tabs[:] = [t for t in _tabs if t[1] != name]
    _tabs.append((order, name, build))


def add_fields(name: str, items: list, intro: str = "", order: int = 50, on_save: Any = None) -> None:
    """A tab built from a list of fields (see core/settings_form.py)."""
    from . import settings_form

    add_tab(name, lambda parent: settings_form.build(parent, name, items, intro, on_save), order)


def _parts_tab(parent: Any) -> Any:
    from aqt.qt import QCheckBox, QFrame, QVBoxLayout, QWidget

    page = QWidget(parent)
    v = QVBoxLayout(page)
    v.addWidget(title("חלקי התוסף"))
    v.addWidget(note("כל חלק אפשר להדליק או לכבות בנפרד. השינוי נכנס לתוקף אחרי הפעלה מחדש של אנקי. "
                     "כיבוי של חלק לא מוחק שום דבר – ההגדרות והנתונים שלו נשמרים, וחוזרים כשמדליקים אותו."))
    page.boxes = {}  # type: ignore[attr-defined]
    for f in features.FEATURES:
        if not f.setting:
            continue
        box = QFrame()
        box.setFrameShape(QFrame.Shape.StyledPanel)
        bl = QVBoxLayout(box)
        cb = QCheckBox(f.title)
        cb.setChecked(bool(config.cfg(f.setting)))
        font = cb.font()
        font.setBold(True)
        cb.setFont(font)
        bl.addWidget(cb)
        if f.description:
            bl.addWidget(note(f.description))
        state = _STATUS.get(f.status, f.status)
        if state:
            bl.addWidget(note("מצב עכשיו: " + state))
        v.addWidget(box)
        page.boxes[f.setting] = cb  # type: ignore[attr-defined]
    v.addStretch()

    def save() -> bool:
        changed = {k: cb.isChecked() for k, cb in page.boxes.items() if cb.isChecked() != bool(config.cfg(k))}
        if changed:
            config.set_many(changed)
        return bool(changed)

    page.save = save  # type: ignore[attr-defined]
    return scrolled(parent, page)


def _fit_page(page: Any, parent: Any) -> Any:
    from aqt.qt import QScrollArea

    from .settings_form import adapt_controls

    if isinstance(page, QScrollArea):
        adapt_controls(page.widget())
        return page
    adapt_controls(page)
    return scrolled(parent, page)


def open_settings(tab: str = "") -> Any:
    from aqt import mw
    from aqt.qt import QDialog, QHBoxLayout, QListWidget, QSizePolicy, QTabWidget, QVBoxLayout

    d = QDialog(mw)
    narrow = bool(config.cfg("fit_narrow_ui"))
    style_dialog(d, "הגדרות – סדר לימוד", min_width=460 if narrow else 700, fit=not narrow)
    if not narrow:
        d.resize(980, 680)
    lay = QVBoxLayout(d)
    tabs = QTabWidget(d)
    tabs.tabBar().hide()
    if narrow:
        # Hidden pages may have large minimums. Only the viewport controls the shell.
        tabs.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Ignored)
    navigation = QListWidget(d)
    navigation.setAccessibleName("נושאי ההגדרות")
    navigation.setFixedWidth(156)
    if narrow:  # (2.0.47) long topic names wrap; no sideways scrolling in the list
        from aqt.qt import Qt

        navigation.setWordWrap(True)
        navigation.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
    pages: list = []
    # old names of tabs still open them
    tab = {"כללי ודף הבית": "דף הבית", "מראה": "מראה › כללי", "מסך הלימוד": "לימוד"}.get(tab, tab)
    for _order, name, build in sorted(_tabs, key=lambda t: t[0]):
        try:
            page = build(d)
            pages.append((name, _fit_page(page, d) if narrow else page))
        except Exception:
            log_error(f"settings tab {name}")
    pages.append(("חלקי התוסף", _parts_tab(d)))
    for name, w in pages:
        tabs.addTab(w, name)
        navigation.addItem(name)
        if name == tab:
            tabs.setCurrentWidget(w)
    navigation.setCurrentRow(tabs.currentIndex())
    navigation.currentRowChanged.connect(tabs.setCurrentIndex)
    tabs.currentChanged.connect(navigation.setCurrentRow)
    content = QHBoxLayout()
    content.addWidget(navigation)
    content.addWidget(tabs, 1)
    lay.addLayout(content)
    msg = label("")
    row = QHBoxLayout()
    row.addWidget(msg, 1)

    def save() -> None:
        restart = False
        for _n, w in pages:
            if hasattr(w, "save"):
                try:
                    restart = bool(w.save()) or restart
                except Exception:
                    log_error("settings save")
        d.accept()
        if restart:
            from aqt.utils import showInfo

            showInfo("נשמר. השינוי בחלקי התוסף ייכנס לתוקף אחרי הפעלה מחדש של אנקי.", parent=mw,
                     title="סדר לימוד")

    row.addWidget(button("ביטול", d.reject))
    row.addWidget(button("שמירה", save, primary=True))
    lay.addLayout(row)
    d.tabs = tabs  # type: ignore[attr-defined]
    d.pages = pages  # type: ignore[attr-defined]
    if narrow:
        _fit_settings(d, navigation, [w for _n, w in pages])
    d.show()
    if narrow:
        # (2.0.47) once more when shown: the real screen and the frame (title bar) are known only then
        from aqt.qt import QTimer

        QTimer.singleShot(0, lambda: _fit_settings(d, navigation, [w for _n, w in pages], shown=True))
    return d


def _fit_settings(d: Any, navigation: Any, pages: list, shown: bool = False) -> None:
    """(2.0.47) The settings window: as wide as its pages need (not more), never larger than the screen, and inside
    it. Its size can never grow past the screen (a maximum is kept); the pages scroll instead."""
    from .ui import available_screen

    try:
        av = available_screen(d)
        max_w, max_h = int(av.width() * 0.96), int(av.height() * 0.92)
        if shown:  # the frame (title bar, borders) is part of what must fit
            extra_w = max(0, d.frameGeometry().width() - d.width())
            extra_h = max(0, d.frameGeometry().height() - d.height())
            max_w, max_h = max_w - extra_w, max_h - extra_h
        need = 0
        for w in pages:
            inner = w.widget() if hasattr(w, "widget") and w.widget() is not None else w
            need = max(need, inner.sizeHint().width())
        want_w = navigation.width() + 40 + max(520, min(need + 24, 760))
        want_h = 700
        d.setMinimumSize(min(460, max_w), min(360, max_h))
        d.setMaximumSize(max(max_w, 300), max(max_h, 300))
        d.resize(min(want_w, max_w) if not shown else min(d.width(), max_w),
                 min(want_h, max_h) if not shown else min(d.height(), max_h))
        if shown:
            g = d.frameGeometry()
            x = min(max(g.x(), av.x()), av.x() + av.width() - g.width())
            y = min(max(g.y(), av.y()), av.y() + av.height() - g.height())
            if (x, y) != (g.x(), g.y()):
                d.move(max(av.x(), x), max(av.y(), y))
    except Exception:
        log_error("settings: fit the screen")


def _shortcuts_page(parent: Any) -> Any:
    from .shortcuts import ShortcutsPage

    return scrolled(parent, ShortcutsPage(parent))


def install() -> None:
    from aqt import mw

    from . import menu

    menu.add("settings", "⚙  הגדרות התוסף…", open_settings)
    add_tab("קיצורים", lambda parent: _shortcuts_page(parent), order=80)
    try:
        mw.addonManager.setConfigAction(config.ADDON_MODULE, lambda: open_settings())
    except Exception:
        log_error("config action")
