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
from .ui import button, fit_to_screen, label, note, style_dialog, title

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
    from aqt.qt import QCheckBox, QFrame, QScrollArea, QVBoxLayout, QWidget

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
    sa = QScrollArea(parent)
    sa.setWidgetResizable(True)
    sa.setWidget(page)
    sa.save = save  # type: ignore[attr-defined]
    sa.page = page  # type: ignore[attr-defined]
    return sa


def _fit_page(page: Any, parent: Any) -> Any:
    from aqt.qt import QScrollArea

    from .settings_form import adapt_controls

    if isinstance(page, QScrollArea):
        adapt_controls(page.widget())
        return page
    adapt_controls(page)
    scroller = QScrollArea(parent)
    scroller.setWidgetResizable(True)
    scroller.setWidget(page)
    scroller.page = page
    if hasattr(page, "save"):
        scroller.save = page.save
    return scroller


def open_settings(tab: str = "") -> Any:
    from aqt import mw
    from aqt.qt import QDialog, QHBoxLayout, QListWidget, QSizePolicy, QTabWidget, QVBoxLayout

    d = QDialog(mw)
    narrow = bool(config.cfg("fit_narrow_ui"))
    style_dialog(d, "הגדרות – סדר לימוד", min_width=460 if narrow else 700, fit=not narrow)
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
    pages: list = []
    if tab == "כללי ודף הבית":
        tab = "דף הבית"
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
        fit_to_screen(d, scroll=False)
    d.show()
    return d


def _shortcuts_page(parent: Any) -> Any:
    from aqt.qt import QScrollArea

    from .shortcuts import ShortcutsPage

    page = ShortcutsPage(parent)
    sa = QScrollArea(parent)
    sa.setWidgetResizable(True)
    sa.setWidget(page)
    sa.save = page.save  # type: ignore[attr-defined]
    sa.page = page  # type: ignore[attr-defined]
    return sa


def install() -> None:
    from aqt import mw

    from . import menu

    menu.add("settings", "⚙  הגדרות התוסף…", open_settings)
    add_tab("קיצורים", lambda parent: _shortcuts_page(parent), order=80)
    try:
        mw.addonManager.setConfigAction(config.ADDON_MODULE, lambda: open_settings())
    except Exception:
        log_error("config action")
