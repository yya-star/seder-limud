"""(2.0.47) "כפתורים ותפריטים": the editor of the one bar (home/bar.py), with a preview that is the real bar.

What is in the bar (order, a gap, a separator, groups), how it looks (style, what the buttons show, size), where
(on the home screen: top / side / bottom; on the home screen only or on every screen), and Anki's own toolbar
(as usual, or ours instead – then each of Anki's buttons is in our bar or in the menu bar "אנקי").
Only what changed is saved (the design center edits some of the same settings)."""

from __future__ import annotations

from typing import Any

from ..core import config
from ..core.config import cfg
from ..core.errors import log_error
from . import bar

_KEYS = ("bar_anki_menus", "bar_button_display", "bar_items", "bar_groups", "bar_style", "bar_display", "bar_size", "home_layout", "bar_where",
         "hide_anki_toolbar", "anki_tabs", "command_palette", "menu_layout")


def preview_html(values: dict[str, Any]) -> str:
    """The real bar with these values (not saved), for the preview."""
    from .pages.common import picture

    with config.preview(values):
        try:
            body = bar.standalone_html(128, "preview")
        except Exception:
            log_error("bar preview")
            body = '<p style="padding:12px">לא הצלחתי לצייר את התצוגה המקדימה.</p>'
    return picture(body, '#sl2[data-host="bar"]{position:static;inset:auto;display:block} #sl2 > header.top{flex-wrap:wrap}'
                         ' body{background:transparent}')


def _label(key: str, gs: dict, own: dict | None = None) -> str:
    text = _plain_label(key, gs)
    mode = (own or {}).get(key)
    if mode:
        text += "   · " + dict(bar.BUTTON_DISPLAYS).get(mode, mode)
    return text


def _plain_label(key: str, gs: dict) -> str:
    if key == bar.SPACER:
        return "↔  רווח (מה שאחריו – לצד השני)"
    if key == bar.SEPARATOR:
        return "│  קו מפריד"
    if key.startswith(bar.GROUP):
        g = gs.get(key[len(bar.GROUP):])
        return f"▾  קבוצה: {g['title'] if g else '?'}"
    a = bar.act(key)  # (also a command of Anki's menus, a tab of the settings)
    if a is None:
        return key
    return a.title + ("" if bar.available(key) else "  (לא זמין עכשיו – לא מוצג)")


def _group_dialog(parent: Any, title: str, chosen: list[str]) -> tuple[str, list[str]] | None:
    from aqt.qt import QDialog, QDialogButtonBox, QLineEdit, QListWidget, QListWidgetItem, QVBoxLayout, Qt

    from ..core.ui import label, style_dialog

    d = QDialog(parent)
    style_dialog(d, "קבוצה בסרגל", min_width=360)
    lay = QVBoxLayout(d)
    lay.addWidget(label("שם הקבוצה (על הכפתור):"))
    name = QLineEdit(title)
    lay.addWidget(name)
    lay.addWidget(label("הפעולות שבתוכה (בלחיצה על הקבוצה נפתח תפריט):"))
    lst = QListWidget()
    for k, a in bar.ACTIONS.items():
        it = QListWidgetItem(a.title)
        it.setData(Qt.ItemDataRole.UserRole, k)
        it.setFlags(it.flags() | Qt.ItemFlag.ItemIsUserCheckable)
        it.setCheckState(Qt.CheckState.Checked if k in chosen else Qt.CheckState.Unchecked)
        lst.addItem(it)
    lay.addWidget(lst, 1)
    box = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
    box.accepted.connect(d.accept)
    box.rejected.connect(d.reject)
    lay.addWidget(box)
    d.resize(400, 520)
    if d.exec() != QDialog.DialogCode.Accepted:
        return None
    items = [lst.item(i).data(Qt.ItemDataRole.UserRole) for i in range(lst.count())
             if lst.item(i).checkState() == Qt.CheckState.Checked]
    return (name.text().strip() or "קבוצה"), items


_ANKI_PLACES = (("menu", "בשורת התפריטים"), ("bar", "בסרגל שלנו"), ("both", "בשניהם"), ("none", "לא מוצג"))
_MENU_LAYOUTS = (("split", "מפוצלים: לימוד · מבחנים · הוספה · ספרים · נתונים"), ("single", "תפריט אחד"))


class _Editor:
    """(2.0.54) The editor's parts, one method each: the preview, what is in the bar, how and where it shows, Anki's
    toolbar, the rest; then what would be saved (pending), the preview's redraw (changed) and save."""

    def __init__(self, page: Any) -> None:
        from aqt.qt import QVBoxLayout

        from ..core.ui import note, title

        self.page = page
        self.initial = {k: cfg(k) for k in _KEYS}
        self.groups: dict[str, dict] = {gid: {"title": g["title"], "items": list(g["items"])}
                                        for gid, g in bar.groups().items()}
        raw = cfg("bar_button_display")
        self.own: dict[str, str] = {k: m for k, m in (raw.items() if isinstance(raw, dict) else [])
                                    if bar.act(k) is not None and m in dict(bar.BUTTON_DISPLAYS) and m}
        self.menu_now = cfg("anki_tabs") if isinstance(cfg("anki_tabs"), list) else list(bar.ANKI_KEYS)
        self.ready = False
        v = QVBoxLayout(page)
        v.addWidget(title("הסרגל"))
        v.addWidget(note("סרגל אחד: אותו תוכן, סדר ועיצוב בדף הבית ובשאר המסכים. \"עוד ⋯\" תמיד בסוף – "
                         "בו כל מה שלא בסרגל או שלא נכנס ברוחב, וגם ההגדרות."))
        v.addWidget(self._preview())
        v.addWidget(self._items_box())
        v.addWidget(self._look_box())
        v.addWidget(self._anki_box())
        v.addWidget(self._more_box())
        v.addStretch(1)
        self.ready = True
        self._fill_adders()
        self.redraw()

    # ---------------------------------------------------------------- the preview

    def _preview(self) -> Any:
        from aqt.qt import QTimer, qconnect
        from aqt.webview import AnkiWebView

        self.web = AnkiWebView(parent=self.page, title="sl2_bar_preview")
        self.web.setMinimumHeight(96)
        self.web.setMaximumHeight(140)
        self.timer = QTimer(self.page)
        self.timer.setSingleShot(True)
        self.timer.setInterval(150)
        qconnect(self.timer.timeout, self.redraw)
        return self.web

    def redraw(self) -> None:
        try:
            self.web.setHtml(preview_html(self.pending()))
        except Exception:
            log_error("bar editor: preview")

    def changed(self) -> None:
        """Something changed: the lists of what can still be added, Anki's buttons' places, and (soon) the preview."""
        if not self.ready:
            return
        self._fill_adders()
        for k, cb in self.anki_combos.items():  # an Anki button ticked / unticked in the list: its place follows
            cb.blockSignals(True)
            cb.setCurrentIndex(max(0, cb.findData(self._place_of(k))))
            cb.blockSignals(False)
        self.timer.start()

    # ---------------------------------------------------------------- what is in the bar (2.0.52: ticks)

    def _items_box(self) -> Any:
        from aqt.qt import QAbstractItemView, QGroupBox, QListWidget, QVBoxLayout, qconnect

        box = QGroupBox("מה בסרגל ובאיזה סדר – מסמנים V וגוררים")
        self.box_layout = QVBoxLayout(box)
        self.list = lst = QListWidget()
        lst.setDragDropMode(QAbstractItemView.DragDropMode.InternalMove)
        lst.setMinimumHeight(260)
        self._fill_list(bar.items())
        self.box_layout.addWidget(lst)
        self._adders()
        self._buttons()
        self._one_button()
        qconnect(lst.model().rowsMoved, lambda *_a: self.changed())
        qconnect(lst.itemChanged, lambda _it: self.changed())  # (a tick)
        return box

    def _fill_list(self, chosen: list[str]) -> None:
        """The chosen ones ticked, in their order; every other action unticked after them."""
        self.list.clear()
        for k in chosen:
            self.add_row(k)
        for k in bar.ACTIONS:
            if k not in chosen:
                self.add_row(k, on=False)

    def add_row(self, key: str, row: int | None = None, on: bool = True) -> None:
        from aqt.qt import QListWidgetItem, Qt

        it = QListWidgetItem(_label(key, self.groups, self.own))
        it.setData(Qt.ItemDataRole.UserRole, key)
        it.setFlags(it.flags() | Qt.ItemFlag.ItemIsUserCheckable)
        it.setCheckState(Qt.CheckState.Checked if on else Qt.CheckState.Unchecked)
        if row is None:
            self.list.addItem(it)
        else:
            self.list.insertItem(row, it)

    def _key(self, i: int) -> str:
        from aqt.qt import Qt

        return self.list.item(i).data(Qt.ItemDataRole.UserRole)

    def all_keys(self) -> list[str]:
        return [self._key(i) for i in range(self.list.count())]

    def keys(self) -> list[str]:
        """What is in the bar: the ticked rows, in their order."""
        from aqt.qt import Qt

        return [self._key(i) for i in range(self.list.count())
                if self.list.item(i).checkState() == Qt.CheckState.Checked]

    def tick(self, key: str, on: bool) -> None:
        from aqt.qt import Qt

        for i in range(self.list.count()):
            if self._key(i) == key:
                self.list.item(i).setCheckState(Qt.CheckState.Checked if on else Qt.CheckState.Unchecked)
                return
        if on:
            self.add_row(key)

    def _here(self) -> int | None:
        r = self.list.currentRow()
        return r + 1 if r >= 0 else None

    def move(self, step: int) -> None:
        r = self.list.currentRow()
        if r < 0 or not (0 <= r + step < self.list.count()):
            return
        it = self.list.takeItem(r)
        self.list.insertItem(r + step, it)
        self.list.setCurrentRow(r + step)
        self.changed()

    def remove(self) -> None:
        """A gap, a separator, a group or an added item leaves the list; an action is only unticked."""
        from aqt.qt import Qt

        r = self.list.currentRow()
        if r < 0:
            return
        key = self._key(r)
        if key in bar.ACTIONS:
            self.list.item(r).setCheckState(Qt.CheckState.Unchecked)
        else:
            self.list.takeItem(r)
            if key.startswith(bar.GROUP):
                self.groups.pop(key[len(bar.GROUP):], None)
        self.changed()

    def add_special(self, key: str) -> None:
        self.add_row(key, self._here())
        self.changed()

    def _adders(self) -> None:
        """(2.0.52) More to add: a command of Anki's menus (and other add-ons' menus), a tab of the settings."""
        from aqt.qt import QComboBox, QHBoxLayout, QLabel

        from ..core.ui import button

        self.adder, self.tabs_adder = QComboBox(), QComboBox()
        for cb, text, tip in ((self.adder, "מתפריטי אנקי:", "פקודה מהתפריטים של אנקי (קובץ, עריכה, כלים…) וגם של "
                                                          "תוספים אחרים – הכפתור מפעיל את הפקודה המקורית"),
                              (self.tabs_adder, "לשונית בהגדרות:", "כפתור שפותח את הלשונית הזו בחלון ההגדרות")):
            cb.setMinimumContentsLength(12)
            cb.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)
            cb.setToolTip(tip)
            row = QHBoxLayout()
            row.addWidget(QLabel(text))
            row.addWidget(cb, 1)
            row.addWidget(button("הוספה", lambda cb=cb: self.add_from(cb), tip=tip))
            self.box_layout.addLayout(row)

    def _fill_adders(self) -> None:
        have = set(self.all_keys())
        for cb, entries in ((self.adder, [(bar.MENU + p, p) for p, _a in bar.menu_entries()]),
                            (self.tabs_adder, [(bar.SETTINGS + t, t) for t in bar.settings_tabs()])):
            cb.blockSignals(True)
            cb.clear()
            for k, text in entries:
                if k not in have:
                    cb.addItem(text, k)
            cb.blockSignals(False)

    def add_from(self, cb: Any) -> None:
        k = cb.currentData()
        if k:
            self.add_special(k)

    def _buttons(self) -> None:
        from aqt.qt import QHBoxLayout

        from ..core.ui import button

        rows = [
            [("▲", lambda: self.move(-1), ""), ("▼", lambda: self.move(1), ""), ("הסרה", self.remove, "")],
            [("רווח", lambda: self.add_special(bar.SPACER), "מה שאחריו עובר לצד השני של הסרגל"),
             ("קו מפריד", lambda: self.add_special(bar.SEPARATOR), ""),
             ("קבוצה חדשה…", self.new_group, "כפתור עם שם שפותח תפריט של פעולות שבחרתם")],
            [("עריכת קבוצה…", self.edit_group, ""),
             ("התפריט הקבוע הישן", self.load_old_strip,
              "טוען לרשימה את הפעולות של \"התפריט הקבוע\" מהגרסאות הקודמות (נשמר רק בלחיצה על שמירה)")],
        ]
        for items_row in rows:  # (short rows: the page fits a narrow window)
            r = QHBoxLayout()
            for text, fn, tip in items_row:
                r.addWidget(button(text, fn, tip=tip))
            r.addStretch(1)
            self.box_layout.addLayout(r)

    def new_group(self) -> None:
        got = _group_dialog(self.page, "", [])
        if got is None:
            return
        n = 1
        while f"g{n}" in self.groups:
            n += 1
        self.groups[f"g{n}"] = {"title": got[0], "items": got[1]}
        self.add_special(bar.GROUP + f"g{n}")

    def edit_group(self) -> None:
        from aqt.qt import Qt

        it = self.list.currentItem()
        key = it.data(Qt.ItemDataRole.UserRole) if it else ""
        if not key.startswith(bar.GROUP):
            from aqt.utils import tooltip

            tooltip("בוחרים קבוצה ברשימה, ואז \"עריכת קבוצה\".", parent=self.page)
            return
        gid = key[len(bar.GROUP):]
        g = self.groups.get(gid, {"title": "", "items": []})
        got = _group_dialog(self.page, g["title"], g["items"])
        if got is None:
            return
        self.groups[gid] = {"title": got[0], "items": got[1]}
        it.setText(_label(key, self.groups, self.own))
        self.changed()

    def load_old_strip(self) -> None:
        from ..core.config import migrate_strip_order, stored

        self._fill_list(migrate_strip_order(stored("command_strip_actions")))
        self.changed()

    def _one_button(self) -> None:
        """(2.0.50) The chosen button its own way: icon and label, label under it, icon only, label only."""
        from aqt.qt import QComboBox, QHBoxLayout, QLabel, qconnect

        self.one = QComboBox()
        for val, name in bar.BUTTON_DISPLAYS:
            self.one.addItem(name, val)
        self.one.setEnabled(False)
        row = QHBoxLayout()
        row.addWidget(QLabel("הכפתור שנבחר ברשימה:"))
        row.addWidget(self.one, 1)
        self.box_layout.addLayout(row)
        qconnect(self.list.currentRowChanged, self._on_row)
        qconnect(self.one.currentIndexChanged, self._on_one)

    def _current(self) -> tuple[Any, str]:
        from aqt.qt import Qt

        it = self.list.currentItem()
        return it, (it.data(Qt.ItemDataRole.UserRole) if it else "")

    def _on_row(self, _r: int) -> None:
        _it, key = self._current()
        ok = bar.act(key) is not None
        self.one.blockSignals(True)
        self.one.setCurrentIndex(max(0, self.one.findData(self.own.get(key, "") if ok else "")))
        self.one.blockSignals(False)
        self.one.setEnabled(ok)

    def _on_one(self, _i: int) -> None:
        it, key = self._current()
        if bar.act(key) is None:
            return
        val = self.one.currentData()
        if val:
            self.own[key] = val
        else:
            self.own.pop(key, None)
        it.setText(_label(key, self.groups, self.own))
        self.changed()

    # ---------------------------------------------------------------- how and where

    def _look_box(self) -> Any:
        from aqt.qt import QComboBox, QFormLayout, QGroupBox, qconnect

        box = QGroupBox("איך ואיפה")
        form = QFormLayout(box)
        form.setRowWrapPolicy(QFormLayout.RowWrapPolicy.WrapLongRows)
        self.combos: dict[str, Any] = {}
        for key, text, options, value in (
                ("bar_where", "הסרגל מוצג", bar.WHERE, cfg("bar_where")),
                ("home_layout", "מקומו בדף הבית", bar.POSITIONS, bar.position()),
                ("bar_style", "עיצוב", bar.STYLES, bar.style()),
                ("bar_display", "על הכפתורים", bar.DISPLAYS, cfg("bar_display")),
                ("bar_size", "גודל", bar.SIZES, bar.size())):
            cb = QComboBox()
            for val, name in options:
                cb.addItem(name, val)
            cb.setCurrentIndex(max(0, cb.findData(value)))  # (an unknown value: the first, the default)
            cb.setMinimumContentsLength(14)
            cb.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)
            qconnect(cb.currentIndexChanged, lambda _i: self.changed())
            self.combos[key] = cb
            form.addRow(text, cb)
        return box

    # ---------------------------------------------------------------- Anki's toolbar

    def _place_of(self, k: str) -> str:
        in_bar, in_menu = k in self.keys(), k in self.menu_now
        return "both" if in_bar and in_menu else "bar" if in_bar else "menu" if in_menu else "none"

    def _on_place(self, k: str, cb: Any) -> None:
        where = cb.currentData()
        self.tick(k, where in ("bar", "both"))
        if where in ("menu", "both") and k not in self.menu_now:
            self.menu_now.append(k)
        if where in ("bar", "none") and k in self.menu_now:
            self.menu_now.remove(k)
        self.changed()

    def _anki_box(self) -> Any:
        from aqt.qt import QCheckBox, QComboBox, QFormLayout, QGroupBox, QRadioButton, QVBoxLayout, qconnect

        from ..core.ui import note

        box = QGroupBox("הסרגל של אנקי")
        al = QVBoxLayout(box)
        r_anki = QRadioButton("הסרגל של אנקי כרגיל")
        self.ours = QRadioButton("הסרגל שלנו במקומו")
        (self.ours if cfg("hide_anki_toolbar") else r_anki).setChecked(True)
        al.addWidget(note("הכפתורים של אנקי: חפיסות, הוספה, דפדוף, סטטיסטיקה, סינכרון."))
        al.addWidget(r_anki)
        al.addWidget(self.ours)
        al.addWidget(note("כשהסרגל שלנו במקומו: כל כפתור של אנקי – בסרגל שלנו, או בתפריט \"אנקי\" שבשורת התפריטים."))
        form = QFormLayout()
        form.setRowWrapPolicy(QFormLayout.RowWrapPolicy.WrapLongRows)
        self.anki_combos: dict[str, Any] = {}
        for k in bar.ANKI_KEYS:
            cb = QComboBox()
            for val, name in _ANKI_PLACES:
                cb.addItem(name, val)
            cb.setCurrentIndex(max(0, cb.findData(self._place_of(k))))
            qconnect(cb.currentIndexChanged, lambda _i, k=k, cb=cb: self._on_place(k, cb))
            self.anki_combos[k] = cb
            form.addRow(bar.ACTIONS[k].title, cb)
        al.addLayout(form)
        al.addWidget(note("תפריטים שתוספים אחרים הוסיפו לסרגל של אנקי נשארים בסוף הסרגל שלנו, כשהוא מוצג במקומו."))
        self.menus_box = QCheckBox("תפריטי אנקי (קובץ, עריכה, כלים…) בכפתור בסרגל – ניסיוני")
        self.menus_box.setChecked(bool(cfg("bar_anki_menus")))
        self.menus_box.setToolTip("כשהסרגל מוצג, שורת התפריטים של אנקי מתכווצת, וכפתור \"תפריטים\" בסרגל פותח את "
                                  "התפריטים המקוריים – גם של תוספים אחרים, עם הקיצורים שלהם. החזרה: בסוף התפריט, "
                                  "ב\"עוד\", או כאן.")
        qconnect(self.menus_box.toggled, lambda _c: self.changed())
        qconnect(self.ours.toggled, lambda _c: self.changed())
        al.addWidget(self.menus_box)
        return box

    # ---------------------------------------------------------------- the rest

    def _more_box(self) -> Any:
        from aqt.qt import QCheckBox, QComboBox, QFormLayout, QGroupBox

        box = QGroupBox("עוד")
        form = QFormLayout(box)
        form.setRowWrapPolicy(QFormLayout.RowWrapPolicy.WrapLongRows)
        self.palette = QCheckBox("Ctrl+K: קפיצה לחפיסה או לפעולה")
        self.palette.setChecked(bool(cfg("command_palette")))
        form.addRow(self.palette)
        self.menus = QComboBox()
        for val, name in _MENU_LAYOUTS:
            self.menus.addItem(name, val)
        self.menus.setCurrentIndex(max(0, self.menus.findData(cfg("menu_layout"))))
        form.addRow("תפריטי התוסף בשורת התפריטים", self.menus)
        return box

    # ---------------------------------------------------------------- saving

    def pending(self) -> dict[str, Any]:
        """Every value as the editor shows it now (not saved)."""
        ks = self.keys()
        used = {k[len(bar.GROUP):] for k in ks if k.startswith(bar.GROUP)}
        vals: dict[str, Any] = {k: cb.currentData() for k, cb in self.combos.items()}
        vals.update({"bar_items": ks, "bar_groups": {g: self.groups[g] for g in self.groups if g in used},
                     "bar_button_display": {k: m for k, m in self.own.items() if k in ks},
                     "hide_anki_toolbar": self.ours.isChecked(), "bar_anki_menus": self.menus_box.isChecked(),
                     "anki_tabs": [k for k in bar.ANKI_KEYS if k in self.menu_now],
                     "command_palette": self.palette.isChecked(), "menu_layout": self.menus.currentData()})
        return vals

    def save(self) -> bool:
        """Only what changed (the design center edits some of the same settings)."""
        diff = {k: val for k, val in self.pending().items() if val != self.initial.get(k)}
        if not diff:
            return False
        config.set_many(diff)
        try:
            if "anki_tabs" in diff:
                from . import anki_tabs

                anki_tabs.build()
            if "menu_layout" in diff:
                from ..core import menu

                menu.build()
            from . import _refresh

            _refresh()
        except Exception:
            log_error("bar editor: apply")
        return False


def build(parent: Any) -> Any:
    from aqt.qt import QWidget

    from ..core.ui import scrolled

    page = QWidget(parent)
    ed = _Editor(page)
    page.editor = ed  # type: ignore[attr-defined]
    page.save = ed.save  # type: ignore[attr-defined]
    for name in ("list", "combos", "anki_combos", "ours", "menus_box", "groups", "one", "pending", "web"):
        setattr(page, name, getattr(ed, name))  # (the tests reach the widgets through the page)
    return scrolled(parent, page)
