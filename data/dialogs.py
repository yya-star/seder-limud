"""The windows of the data part: export, restore, folder import, "קל לזכור", and the
"גיבוי" tab in the settings window."""

from __future__ import annotations

import datetime as dt
import os
from typing import Any

from ..core.config import cfg, set_cfg
from ..core.errors import log_error
from ..core.ui import button, buttons_row, label, note, style_dialog, title
from ..core.qt import mw as _mw


def _when(path: str) -> str:
    try:
        from ..schedule.hebcal import hebrew_text

        t = dt.datetime.fromtimestamp(os.path.getmtime(path))
        return f"{hebrew_text(t.date(), with_year=False)}, {t:%H:%M}"
    except Exception:
        return ""


# ---------------------------------------------------------------- export


class ExportDialog:
    def __init__(self, parent: Any = None, did: int | None = None) -> None:
        from aqt.qt import (QButtonGroup, QCheckBox, QComboBox, QDialog, QHBoxLayout, QLineEdit, QRadioButton,
                            QTreeWidget, QTreeWidgetItem, QVBoxLayout, Qt)

        from ..core import features

        mw = _mw()
        self.d = d = QDialog(parent or mw)
        style_dialog(d, "ייצוא ל-Word / PDF", min_width=560)
        d.resize(620, 640)
        lay = QVBoxLayout(d)
        lay.addWidget(title("ייצוא שאלות ותשובות"))
        lay.addWidget(note("השאלה מודגשת והתשובה מתחתיה. אפשר להדפיס, לשלוח או ללמוד מהדף."))
        row = QHBoxLayout()
        self.by_deck = QRadioButton("לפי חפיסות")
        self.by_place = QRadioButton("לפי מקום בספרים")
        self.by_deck.setChecked(True)
        grp = QButtonGroup(d)
        for b in (self.by_deck, self.by_place):
            grp.addButton(b)
            row.addWidget(b)
        row.addStretch()
        lay.addLayout(row)
        if not features.is_active("places"):
            self.by_place.setEnabled(False)
        self.tree = QTreeWidget(d)
        self.tree.setHeaderHidden(True)
        items: dict[str, Any] = {}
        cur = did or mw.col.decks.get_current_id()
        for dd in sorted(mw.col.decks.all_names_and_ids(include_filtered=False), key=lambda x: x.name):
            parent_name = dd.name.rsplit("::", 1)[0] if "::" in dd.name else None
            it = QTreeWidgetItem([dd.name.split("::")[-1]])
            it.setData(0, Qt.ItemDataRole.UserRole, dd.id)
            it.setFlags(it.flags() | Qt.ItemFlag.ItemIsUserCheckable)
            it.setCheckState(0, Qt.CheckState.Checked if dd.id == cur else Qt.CheckState.Unchecked)
            (items[parent_name].addChild(it) if parent_name in items else self.tree.addTopLevelItem(it))
            items[dd.name] = it
        self.tree.expandAll()
        self.tree.itemChanged.connect(self._cascade)
        lay.addWidget(self.tree, 1)
        self.fmt = QComboBox(d)
        self.fmt.addItem("Word (.docx)", "docx")
        self.fmt.addItem("PDF", "pdf")
        self.title = QLineEdit(d)
        self.title.setText("שאלות ותשובות")
        frow = QHBoxLayout()
        frow.addWidget(label("קובץ:"))
        frow.addWidget(self.fmt)
        frow.addWidget(label("כותרת:"))
        frow.addWidget(self.title, 1)
        lay.addLayout(frow)
        self.answers = QCheckBox("לכלול את התשובות")
        self.answers.setChecked(True)
        self.numbering = QCheckBox("מספור שאלות")
        self.numbering.setChecked(True)
        self.one = QCheckBox("שאלה אחת לכל רשומה")
        self.one.setChecked(True)
        self.susp = QCheckBox("לכלול שאלות מושהות")
        self.page = QCheckBox("כל חפיסה ראשית בעמוד חדש (Word)")
        for w in (self.answers, self.numbering, self.one, self.susp, self.page):
            lay.addWidget(w)
        self.by_deck.toggled.connect(lambda on: (self.tree.setEnabled(on), self.page.setEnabled(on)))
        lay.addLayout(buttons_row(button("ביטול", d.reject), button("שמירה…", self.save, primary=True)))

    def _cascade(self, item: Any, _col: int) -> None:
        state = item.checkState(0)
        self.tree.blockSignals(True)
        stack = [item.child(i) for i in range(item.childCount())]
        while stack:
            ch = stack.pop()
            ch.setCheckState(0, state)
            stack += [ch.child(i) for i in range(ch.childCount())]
        self.tree.blockSignals(False)

    def checked(self) -> list[int]:
        from aqt.qt import QTreeWidgetItemIterator, Qt

        out = []
        it = QTreeWidgetItemIterator(self.tree)
        while it.value():
            if it.value().checkState(0) == Qt.CheckState.Checked:
                out.append(int(it.value().data(0, Qt.ItemDataRole.UserRole)))
            it += 1
        return out

    def options(self) -> dict:
        return {"answers": self.answers.isChecked(), "numbering": self.numbering.isChecked(),
                "one_per_note": self.one.isChecked(), "suspended": self.susp.isChecked(),
                "page_per_deck": self.page.isChecked(), "font": cfg("export_font") or "David"}

    def write(self, path: str) -> int:
        from ..schedule.hebcal import hebrew_text
        from . import export

        opts = self.options()
        sections = export.by_decks(self.checked(), opts) if self.by_deck.isChecked() else export.by_places(None, opts)
        sub = hebrew_text(dt.date.today())
        fn = export.write_pdf if self.fmt.currentData() == "pdf" else export.write_docx
        return fn(path, self.title.text().strip(), sub, sections, opts)

    def save(self) -> None:
        from aqt.qt import QFileDialog
        from aqt.utils import showWarning, tooltip

        ext = self.fmt.currentData()
        if self.by_deck.isChecked() and not self.checked():
            tooltip("סמנו לפחות חפיסה אחת", parent=self.d)
            return
        start = os.path.join(cfg("export_folder") or os.path.expanduser("~"), f"{self.title.text().strip() or 'שאלות'}.{ext}")
        path, _f = QFileDialog.getSaveFileName(self.d, "שמירה", start, "Word (*.docx)" if ext == "docx" else "PDF (*.pdf)")
        if not path:
            return
        if not path.lower().endswith("." + ext):
            path += "." + ext
        try:
            n = self.write(path)
        except Exception as e:
            log_error("export")
            showWarning(f"הייצוא נכשל:\n{e}", parent=self.d)
            return
        set_cfg("export_folder", os.path.dirname(path))
        self.d.accept()
        tooltip(f"נשמרו {n} שאלות ✔<br>{os.path.basename(path)}", parent=_mw(), period=4000)


def open_export(did: int | None = None) -> Any:
    dlg = ExportDialog(_mw(), did)
    dlg.d.show()
    return dlg


# ---------------------------------------------------------------- restore


class RestoreDialog:
    def __init__(self, parent: Any = None) -> None:
        from aqt.qt import QButtonGroup, QDialog, QListWidget, QListWidgetItem, QRadioButton, Qt, QVBoxLayout

        from . import backup

        self.d = d = QDialog(parent or _mw())
        style_dialog(d, "שחזור מגיבוי", min_width=560)
        lay = QVBoxLayout(d)
        lay.addWidget(title("שחזור מגיבוי"))
        lay.addWidget(note(backup.last_backup_text()))
        self.list = QListWidget(d)
        seen = set()
        for folder in (backup.backup_folder(), backup.daily_folder()):
            for p in backup.backups_in(folder) if os.path.isdir(folder) else []:
                if p in seen:
                    continue
                seen.add(p)
                kind = "גיבוי מלא" if os.path.basename(p).startswith(backup.PREFIX) else "העתק יומי"
                size = os.path.getsize(p) / (1024 * 1024)
                it = QListWidgetItem(f"{_when(p)}  ·  {kind}  ·  ⁦{size:.1f} MB⁩")
                it.setData(Qt.ItemDataRole.UserRole, p)
                self.list.addItem(it)
        if self.list.count():
            self.list.setCurrentRow(0)
        else:
            self.list.addItem("לא נמצאו גיבויים בתיקיות של התוסף – אפשר לבחור קובץ.")
        lay.addWidget(self.list, 1)
        self.merge = QRadioButton("מיזוג – להוסיף מהגיבוי בלי למחוק כלום (שאלות שקיימות לא יוכפלו)")
        self.replace = QRadioButton("החלפה מלאה – להחזיר בדיוק את מה שבגיבוי (מה שנוסף אחריו יימחק)")
        self.merge.setChecked(True)
        grp = QButtonGroup(d)
        for b in (self.merge, self.replace):
            grp.addButton(b)
            lay.addWidget(b)
        lay.addLayout(buttons_row(button("קובץ אחר…", self.other), button("ביטול", d.reject),
                                  button("שחזור", self.go, primary=True), stretch_first=False))

    def path(self) -> str | None:
        from aqt.qt import Qt

        it = self.list.currentItem()
        return it.data(Qt.ItemDataRole.UserRole) if it is not None else None

    def other(self) -> None:
        from aqt.qt import QFileDialog

        p, _f = QFileDialog.getOpenFileName(self.d, "בחירת קובץ גיבוי", os.path.expanduser("~"),
                                            "גיבוי אנקי (*.colpkg *.apkg)")
        if p:
            self._run(p)

    def go(self) -> None:
        p = self.path()
        if p:
            self._run(p)

    def _run(self, p: str) -> None:
        from . import backup

        replace = self.replace.isChecked() and p.lower().endswith(".colpkg")
        self.d.accept()
        (backup.replace if replace else backup.merge)(p, _mw())


def open_restore() -> Any:
    dlg = RestoreDialog(_mw())
    dlg.d.show()
    return dlg


# ---------------------------------------------------------------- folder import


class FolderImportDialog:
    def __init__(self, parent: Any = None) -> None:
        from aqt.qt import QCheckBox, QDialog, QHBoxLayout, QLineEdit, QVBoxLayout

        from ..core import features

        self.d = d = QDialog(parent or _mw())
        style_dialog(d, "ייבוא תיקייה של חפיסות", min_width=540)
        lay = QVBoxLayout(d)
        lay.addWidget(title("ייבוא תיקייה של חפיסות"))
        lay.addWidget(note("כל קובצי החפיסות (‎.apkg‎) שבתיקייה – בפעם אחת. שאלות שכבר קיימות לא יוכפלו."))
        row = QHBoxLayout()
        self.folder = QLineEdit(cfg("import_folder") or "")
        self.folder.textChanged.connect(self.scan)
        row.addWidget(self.folder, 1)
        row.addWidget(button("בחירה…", self.pick))
        lay.addLayout(row)
        self.sub = QCheckBox("כולל תיקיות שבתוכה")
        self.sub.setChecked(True)
        self.exams = QCheckBox("למבחנים בלבד (לא ייכנסו ללימוד היומי)")
        self.exams.setEnabled(features.is_active("exams"))
        self.sched = QCheckBox("עם התזמון שבקבצים (אם יש)")
        for w in (self.sub, self.exams, self.sched):
            lay.addWidget(w)
        self.sub.toggled.connect(lambda _on: self.scan())
        self.found = label("")
        lay.addWidget(self.found)
        self.go_btn = button("ייבוא", self.go, primary=True)
        lay.addLayout(buttons_row(button("ביטול", d.reject), self.go_btn))
        self.files: list[str] = []
        self.scan()

    def pick(self) -> None:
        from aqt.qt import QFileDialog

        f = QFileDialog.getExistingDirectory(self.d, "בחירת תיקייה", self.folder.text() or os.path.expanduser("~"))
        if f:
            self.folder.setText(f)

    def scan(self) -> None:
        from .folderimport import find_packages

        self.files = find_packages(self.folder.text().strip(), self.sub.isChecked())
        self.found.setText(f"נמצאו {len(self.files)} קבצים" if self.folder.text().strip() else "בחרו תיקייה")
        self.go_btn.setEnabled(bool(self.files))

    def go(self, on_done: Any = None) -> None:
        from . import folderimport

        set_cfg("import_folder", self.folder.text().strip())
        self.d.accept()
        folderimport.run(_mw(), self.files, self.exams.isChecked(), self.sched.isChecked(), on_done)


def open_folder_import() -> Any:
    dlg = FolderImportDialog(_mw())
    dlg.d.show()
    return dlg


# ---------------------------------------------------------------- "קל לזכור"


def import_kl(path: str | None = None, deck: str | None = None, ask: bool = True) -> dict | None:
    from aqt.qt import QFileDialog, QInputDialog
    from aqt.utils import askUser, showInfo

    from . import kl

    mw = _mw()
    if not path:
        path, _f = QFileDialog.getOpenFileName(mw, "בחירת המסד של קל לזכור (בתיקייה db: מסד_לא_אשכח.sqlite)", "",
                                               "מסד קל לזכור (*.sqlite *.db);;כל הקבצים (*)")
        if not path:
            return None
    try:
        qs = kl.read(path)
    except Exception as e:
        showInfo(f"הקובץ הזה לא נראה כמו מסד של קל לזכור.\n\n{e}", parent=mw)
        return None
    if not qs:
        showInfo("לא נמצאו שאלות בקובץ.", parent=mw)
        return None
    if deck is None:
        deck, ok = QInputDialog.getText(mw, "ייבוא מקל לזכור", "לאיזו חפיסה?", text="קל לזכור")
        if not ok or not deck.strip():
            return None
    reviews = sum(len(q["reviews"]) for q in qs)
    if ask and not askUser(f"נמצאו {len(qs)} שאלות ו-{reviews} חזרות.\n\nהן ייכנסו לחפיסה \"{deck}\" עם המקום בעץ, "
                           "ההיסטוריה ומועד החזרה הבא. שאלות שהמועד שלהן עבר יפוזרו על הימים הקרובים.\n"
                           "לפני הייבוא נשמר גיבוי.\n\nלהמשיך?", parent=mw, title="ייבוא מקל לזכור"):
        return None
    try:
        mw.create_backup_now()
    except Exception:
        log_error("kl backup")
    did = mw.col.decks.id(deck.strip())
    mw.progress.start(label="מייבא מקל לזכור…", immediate=True)
    try:
        st = kl.import_into(mw.col, path, did,
                            progress=lambda n, t: mw.progress.update(label=f"מייבא מקל לזכור… {n} / {t}"))
    except Exception as e:
        log_error("kl import")
        mw.progress.finish()
        showInfo(f"הייבוא נכשל: {e}", parent=mw)
        return None
    mw.progress.finish()
    from ..core import events

    events.emit("places_changed")
    events.emit("decks_changed")
    lines = ["הייבוא הסתיים.", "", f"נוספו: {st['added']} שאלות ({st['placed']} שויכו למקום בעץ)",
             f"חזרות שהועברו להיסטוריה: {st['reviews']}"]
    if st["skipped"]:
        lines.append(f"כבר היו (דולגו): {st['skipped']}")
    if st["late"]:
        lines.append(f"שאלות שהמועד שלהן עבר – פוזרו על הימים הקרובים: {st['late']}")
    if st["new"]:
        lines.append(f"שאלות שעוד לא נשאלו (חדשות): {st['new']}")
    if st["suspended"]:
        lines.append(f"מושהות (\"לא פעיל\" בקל לזכור): {st['suspended']}")
    lines += ["", "לביטול: סדר לימוד ← ביטול ייבוא מקל לזכור"]
    if ask:
        showInfo("\n".join(lines), parent=mw, title="ייבוא מקל לזכור")
    return st


def undo_kl(ask: bool = True) -> tuple[int, int]:
    from aqt.utils import askUser, showInfo

    from . import kl

    mw = _mw()
    n = len(kl.imported_cards(mw.col))
    if not n:
        if ask:
            showInfo("לא נמצאו שאלות שיובאו מקל לזכור.", parent=mw)
        return 0, 0
    if ask and not askUser(f"למחוק {n} שאלות שיובאו מקל לזכור, יחד עם היסטוריית החזרות שלהן?\n"
                           "שאלות שהוספתם בעצמכם לא יימחקו. לפני המחיקה נשמר גיבוי.", parent=mw, defaultno=True):
        return 0, 0
    try:
        mw.create_backup_now()
    except Exception:
        log_error("kl backup")
    notes, revs = kl.remove_import(mw.col)
    from ..core import events

    events.emit("decks_changed")
    if ask:
        showInfo(f"נמחקו {notes} שאלות ו-{revs} חזרות.", parent=mw)
    return notes, revs


# ---------------------------------------------------------------- the "גיבוי" settings tab


def settings_tab(parent: Any) -> Any:
    from aqt.qt import QCheckBox, QComboBox, QHBoxLayout, QLineEdit, QSpinBox, QVBoxLayout, QWidget

    from . import backup

    page = QWidget(parent)
    v = QVBoxLayout(page)
    v.addWidget(title("גיבוי"))
    v.addWidget(note(backup.last_backup_text()))
    arow = QHBoxLayout()
    arow.addWidget(label("גיבוי מלא אוטומטי:"))
    auto = QComboBox()
    for k, t in (("off", "כבוי"), ("daily", "פעם ביום"), ("weekly", "פעם בשבוע")):
        auto.addItem(t, k)
    auto.setCurrentIndex(max(0, auto.findData(cfg("backup_auto") or "off")))
    auto.setToolTip("נעשה כשפותחים את אנקי (ואחר כך כל חצי שעה אם הוא נשאר פתוח), ברגע שקט – בדף הבית או בדף חפיסה.")
    arow.addWidget(auto)
    arow.addStretch(1)
    v.addLayout(arow)
    v.addWidget(note(f"אנקי צריך להיות פתוח. הגיבוי נשמר בתיקיית הגיבויים, ונשארים {int(cfg('backup_keep') or 10)} האחרונים."))
    daily = QCheckBox("העתק יומי של הגיבוי של אנקי לתיקייה מחוץ לאנקי (בדרך כלל מסונכרנת לענן)")
    daily.setChecked(bool(cfg("daily_copy")))
    v.addWidget(daily)
    row = QHBoxLayout()
    folder = QLineEdit(cfg("daily_copy_folder") or "")
    folder.setPlaceholderText(backup.default_daily_folder())
    row.addWidget(label("תיקייה:"))
    row.addWidget(folder, 1)
    keep = QSpinBox()
    keep.setRange(1, 365)
    keep.setValue(int(cfg("daily_copy_keep") or 14))
    row.addWidget(label("לשמור ימים:"))
    row.addWidget(keep)
    v.addLayout(row)
    media = QCheckBox("בגיבוי המלא – גם התמונות והקבצים")
    media.setChecked(bool(cfg("backup_include_media")))
    v.addWidget(media)
    v.addLayout(buttons_row(button("פתיחת התיקייה", lambda: backup.open_folder()),
                            button("גיבוי מלא עכשיו", lambda: backup.backup_now(page)), stretch_first=False))
    v.addStretch(1)

    def save() -> bool:
        from ..core.config import set_many

        set_many({"backup_auto": auto.currentData(), "daily_copy": daily.isChecked(), "daily_copy_folder": folder.text().strip(),
                  "daily_copy_keep": keep.value(), "backup_include_media": media.isChecked()})
        return False

    page.save = save  # type: ignore[attr-defined]
    page.daily = daily  # type: ignore[attr-defined]
    page.auto = auto  # type: ignore[attr-defined]
    return page
