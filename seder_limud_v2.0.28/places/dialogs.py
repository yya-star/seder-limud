"""The windows of the places part:

  PickPlaceDialog    "מקם בעץ": type a place, see at once what it reads as
  AssignDialog       "שיוך שאלות למקום": every question without a place, with a suggestion
  CustomBookDialog   a personal book (name, section, outline)
  PlaceExamDialog    an exam on a range in a book
  PauseDialog        pausing a book until a date
"""

from __future__ import annotations

from ..core import undo  # one undo step that never fails the action (core/undo.py)

import datetime as dt
import time
from typing import Any, Callable

from aqt.qt import (QCheckBox, QComboBox, QDialog, QFormLayout, QHBoxLayout, QHeaderView, QLabel, QLineEdit,
                    QListWidget, QListWidgetItem, QMessageBox, QPlainTextEdit, QPushButton, QSpinBox, QTableWidget,
                    QTableWidgetItem, QTimer, QVBoxLayout, QWidget, Qt, qconnect)

from ..core.ui import button, label, note, style_dialog, title
from . import custom, exams, pause, store, tags
from .library import suggest
from ..core.qt import mw as _mw

EXAMPLES = "יו״ד צב א · או״ח שח ג · שבת י ע״א · בראשית א ג · רמב״ם שבת ב א"


def _toast(text: str) -> None:
    from aqt.utils import tooltip

    tooltip(text, parent=_mw(), period=3000)


# ---------------------------------------------------------------- "מקם בעץ"


class PickPlaceDialog(QDialog):
    """mode "move": the questions get this place instead of theirs; "add": this place too."""

    def __init__(self, parent: QWidget, cids: list[int], mode: str = "move",
                 after: Callable[[], None] | None = None) -> None:
        super().__init__(parent)
        self.cids, self.mode, self.after = cids, mode, after
        n = len({_mw().col.get_card(c).nid for c in cids})
        what = "את השאלה" if n == 1 else f"את {n} השאלות"
        head = f"לאן להעביר {what}?" if mode == "move" else f"לאיזה מקום נוסף לשייך {what}?"
        style_dialog(self, "מקם בעץ", min_width=520)
        lay = QVBoxLayout(self)
        lay.addWidget(title(head))
        lay.addWidget(note("הקלידו ספר ומקום, למשל: " + EXAMPLES))
        self.edit = QLineEdit()
        self.edit.setPlaceholderText("מקום…")
        lay.addWidget(self.edit)
        self.result = label(" ", "SLResult")
        lay.addWidget(self.result)
        self.hit: tuple | None = None
        recent = store.recent()
        if recent:
            lay.addWidget(note("מקומות אחרונים:"))
            row = QHBoxLayout()
            for book, key, lab in recent[:6]:
                b = QPushButton(lab)
                b.setToolTip("לכאן, בלחיצה אחת")
                qconnect(b.clicked, lambda _c=False, h=(book, key, lab): self.pick(h, typed=""))
                row.addWidget(b)
            row.addStretch()
            lay.addLayout(row)
        self.ok = button("העבר לכאן" if mode == "move" else "שייך גם לכאן", self.accept_typed, primary=True)
        self.ok.setEnabled(False)
        row = QHBoxLayout()
        row.addStretch()
        row.addWidget(button("ביטול", self.reject))
        row.addWidget(self.ok)
        lay.addLayout(row)
        self.timer = QTimer(self)
        self.timer.setSingleShot(True)
        self.timer.setInterval(150)
        qconnect(self.timer.timeout, self.update_hit)
        qconnect(self.edit.textChanged, lambda _t: self.timer.start())
        qconnect(self.edit.returnPressed, self.accept_typed)
        self.edit.setFocus()

    def update_hit(self) -> None:
        text = self.edit.text().strip()
        self.hit = store.resolve(text) if text else None
        self.ok.setEnabled(bool(self.hit))
        if self.hit:
            self.result.setText("✓ " + self.hit[2])
        else:
            self.result.setText("לא מזוהה עדיין…" if text else " ")

    def accept_typed(self) -> None:
        self.update_hit()
        if self.hit:
            self.pick(self.hit, typed=self.edit.text().strip())

    def pick(self, hit: tuple, typed: str) -> None:
        book, key, lab = hit
        if self.mode == "add":
            n = store.add_place(self.cids, book, key, parent=self)
            msg = f"שויכו גם ל{lab}"
        else:
            n = store.move_to(self.cids, book, key, parent=self)
            msg = f"הועברו ל{lab}"
        store.remember(book, key, lab)
        if typed:
            store.learn_from(typed)
        if n:
            _toast(msg + "  (אפשר לבטל: עריכה ← בטל)")
        self.accept()
        if self.after:
            QTimer.singleShot(400, self.after)


def pick_place(parent: Any, cids: list[int], mode: str = "move", after: Callable[[], None] | None = None) -> Any:
    if not cids:
        from aqt.utils import tooltip

        tooltip("קודם סמנו שאלות", parent=parent)
        return None
    d = PickPlaceDialog(parent, cids, mode, after)
    d.show()
    return d


# ---------------------------------------------------------------- assigning many questions


DECK_NAME = ""  # the "source" choice that means: suggest by the deck's name


def source_fields() -> list[str]:
    """The field names of the question types in use (for "לזהות את המקום מתוך השדה")."""
    col = _mw().col
    names: list[str] = []
    for mid, in col.db.all("select distinct mid from notes"):
        for f in (col.models.get(mid) or {}).get("flds", []):
            if f["name"] not in names:
                names.append(f["name"])
    return names


class AssignDialog(QDialog):
    """Questions with a place suggested – by a field chosen (a source field: "מקור", "הערה"…, read flexibly:
    extra words, any separators) or by the deck's name. Tick, fix the place where needed, and assign; optionally
    also the questions that already have a place, and moving them to the deck made by place."""

    def __init__(self, parent: QWidget, did: int | None = None) -> None:
        """did: only the questions of this deck (and its sub-decks) – from a deck's ⋯ menu."""
        super().__init__(parent)
        from ..core.config import cfg

        col = _mw().col
        self.dids: set[int] | None = None
        head = "שיוך שאלות למקום בעץ"
        if did:
            self.dids = {int(x) for x in col.decks.deck_and_child_ids(did)}
            head += " – " + (col.decks.name_if_exists(did) or "").replace("::", " › ")
        style_dialog(self, "שיוך שאלות למקום", min_width=900)
        self.resize(980, 640)
        lay = QVBoxLayout(self)
        lay.addWidget(title(head))
        lay.addWidget(note("לכל שאלה מוצע מקום – מתוך שדה שבוחרים (למשל \"מקור\"), גם כשיש בו עוד מילים ומפרידים "
                           "שונים, או לפי שם החפיסה. אפשר לתקן את המקום בתיבה, לסמן, וללחוץ \"שייך\". השיוך מוסיף "
                           "תגית לשאלה – התוכן וההיסטוריה של החזרות לא משתנים."))
        opts = QHBoxLayout()
        opts.addWidget(label("לזהות את המקום מתוך:"))
        self.source = QComboBox()
        self.source.addItem("שם החפיסה", DECK_NAME)
        for name in source_fields():
            self.source.addItem(f"השדה \"{name}\"", name)
        self.source.setCurrentIndex(max(0, self.source.findData(cfg("source_field") or DECK_NAME)))
        opts.addWidget(self.source)
        self.include_placed = QCheckBox("גם שאלות שכבר יש להן מקום")
        opts.addWidget(self.include_placed)
        self.to_deck = QCheckBox("ולהעביר אותן לחפיסה לפי המקום")
        self.to_deck.setToolTip("כמו \"לשמור בחפיסה לפי המקום\" בהוספה: למשל שולחן ערוך › יורה דעה › סימן פ״ז")
        opts.addWidget(self.to_deck)
        opts.addStretch()
        lay.addLayout(opts)
        qconnect(self.source.currentIndexChanged, lambda _i: self._source_changed())
        qconnect(self.include_placed.toggled, lambda _on: self.fill())
        self.table = QTableWidget(0, 4)
        self.table.setHorizontalHeaderLabels(["", "שאלה", "חפיסה", "מקום (אפשר לתקן)"])
        hh = self.table.horizontalHeader()
        hh.setSectionResizeMode(0, QHeaderView.ResizeMode.ResizeToContents)
        hh.setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        hh.setSectionResizeMode(2, QHeaderView.ResizeMode.ResizeToContents)
        hh.setSectionResizeMode(3, QHeaderView.ResizeMode.Stretch)
        self.table.verticalHeader().setVisible(False)
        lay.addWidget(self.table)
        self.msg = label("")
        row = QHBoxLayout()
        row.addWidget(self.msg, 1)
        row.addWidget(button("סגירה", self.reject))
        row.addWidget(button("שייך את המסומנות", self.assign, primary=True))
        lay.addLayout(row)
        self.rows: list[dict] = []
        self.fill()

    @staticmethod
    def unplaced(field: str = DECK_NAME, include_placed: bool = False, dids: set[int] | None = None) -> list[dict]:
        from ..core.text import plain

        mw = _mw()
        col = mw.col
        lib = store.library()
        out = []
        index: dict[int, int | None] = {}
        for cid, did, odid, tg, flds, mid in col.db.all(
                "select c.id, c.did, c.odid, n.tags, n.flds, n.mid from cards c join notes n on n.id = c.nid "
                "where c.ord = 0 order by c.id"):
            if dids is not None and (odid or did) not in dids:
                continue
            placed = tags.places_of((tg or "").split())
            if placed and not include_placed:
                continue
            deck = col.decks.name_if_exists(odid or did) or ""
            text, sure, hit = "", "", None
            if field:
                if mid not in index:
                    fl = (col.models.get(mid) or {}).get("flds", [])
                    index[mid] = next((i for i, f in enumerate(fl) if f["name"] == field), None)
                i = index[mid]
                parts = (flds or "").split("\x1f")
                source = parts[i] if i is not None and i < len(parts) else ""
                hit = lib.find_source(source) if source.strip() else None
                if hit:
                    text, sure = hit[2], "sure"
            else:
                text, sure = suggest(lib, deck)
                hit = lib.resolve(text) if text else None
                if hit and not hit[1]:  # only a whole book – not a place yet
                    hit, sure = None, "topic"
            if placed and hit and (hit[0], hit[1]) in placed:
                continue  # already in that very place
            q = plain((flds or "").split("\x1f")[0], 160) or "(ללא שאלה)"
            out.append(dict(cid=cid, q=q, deck=deck, text=text, label=hit[2] if hit else "", sure=sure,
                            placed=bool(placed)))
        return out

    def _source_changed(self) -> None:
        from ..core.config import set_cfg

        set_cfg("source_field", self.source.currentData() or "")
        self.fill()

    def fill(self) -> None:
        self.rows = self.unplaced(self.source.currentData() or DECK_NAME, self.include_placed.isChecked(), self.dids)
        self.table.setRowCount(len(self.rows))
        for i, r in enumerate(self.rows):
            cb = QCheckBox()
            cb.setChecked(bool(r["label"]) and r["sure"] == "sure")
            self.table.setCellWidget(i, 0, cb)
            self.table.setItem(i, 1, QTableWidgetItem(r["q"]))
            self.table.setItem(i, 2, QTableWidgetItem(r["deck"].replace("::", " › ")))
            cell = QWidget()
            h = QHBoxLayout(cell)
            h.setContentsMargins(2, 0, 2, 0)
            ed = QLineEdit(r["text"])
            ed.setPlaceholderText("למשל: יו״ד צב א")
            ed.setMaximumWidth(170)
            res = QLabel(r["label"] or ("צריך מקום מדויק (סימן, דף, פרק…)" if r["text"] else "לא נמצא מקום"))
            res.setObjectName("SLMuted")
            h.addWidget(ed)
            h.addWidget(res, 1)
            qconnect(ed.textChanged, lambda t, res=res, cb=cb: self._typed(t, res, cb))
            self.table.setCellWidget(i, 3, cell)
            r.update(cb=cb, ed=ed)
            for c in (1, 2):
                self.table.item(i, c).setFlags(Qt.ItemFlag.ItemIsEnabled | Qt.ItemFlag.ItemIsSelectable)
        found = sum(1 for r in self.rows if r["label"])
        if self.rows:
            self.msg.setText(f"{len(self.rows)} שאלות" + ("" if self.include_placed.isChecked() else " בלי מקום")
                             + f" · נמצא מקום ל-{found}.")
        else:
            self.msg.setText("אין שאלות לשייך. ✓")

    def _typed(self, text: str, res: QLabel, cb: QCheckBox) -> None:
        hit = store.resolve(text) if text.strip() else None
        if hit and not hit[1]:
            res.setText("צריך מקום מדויק (סימן, דף, פרק…)")
            cb.setChecked(False)
            return
        res.setText(hit[2] if hit else "לא נמצא מקום כזה")
        cb.setChecked(bool(hit))

    def assign(self) -> None:
        groups: dict[tuple[str, str], list[int]] = {}
        bad = 0
        for r in self.rows:
            if not r["cb"].isChecked():
                continue
            hit = store.resolve(r["ed"].text())
            if not hit or not hit[1]:
                bad += 1
                continue
            groups.setdefault((hit[0], hit[1]), []).append(r["cid"])
        if not groups:
            self.msg.setText("לא סומנה אף שאלה עם מקום")
            return
        col = _mw().col
        if self.to_deck.isChecked():  # the decks by place are made before the undo step (making one can't be undone)
            from ..core import events

            events.emit("ensure_place_decks", list(groups))
        pos = col.add_custom_undo_entry("שיוך שאלות למקום")
        n = 0
        for (book, key), cids in groups.items():
            n += store.move_to(cids, book, key, background=False)
        moved = 0
        if self.to_deck.isChecked():
            from ..core import events

            res: dict = {}
            events.emit("move_to_place_decks", {"groups": groups, "result": res})  # (home part; none if it's off)
            moved = int(res.get("moved", 0))
        undo.finish(col, pos)
        if moved:
            from ..core import events

            events.emit("decks_changed")
        self.fill()
        self.msg.setText(f"שויכו {n} שאלות" + (f", {moved} הועברו לחפיסה לפי המקום" if moved else "")
                         + (f", ול-{bad} לא נמצא מקום" if bad else "") + ".")


# ---------------------------------------------------------------- personal books


class CustomBookDialog(QDialog):
    def __init__(self, parent: QWidget, book_id: str | None = None) -> None:
        super().__init__(parent)
        books = store.custom_books()
        self.book = next((b for b in books if b["id"] == book_id), None)
        style_dialog(self, "ספר אישי", min_width=600)
        lay = QVBoxLayout(self)
        lay.addWidget(title("עריכת ספר אישי" if self.book else "ספר אישי חדש"))
        form = QFormLayout()
        self.name = QLineEdit((self.book or {}).get("he", ""))
        self.name.setPlaceholderText("למשל: רמב״ם הלכות שמיטה ויובל")
        form.addRow("שם:", self.name)
        self.sec = QComboBox()
        self.sec.addItem("חלק חדש: אישי", "custom")
        seen = {"custom"}
        for b in store.library().index:
            if b["sec"] not in seen:
                seen.add(b["sec"])
                self.sec.addItem(b["sec_he"], b["sec"])
        idx = self.sec.findData((self.book or {}).get("sec") or "custom")
        self.sec.setCurrentIndex(max(0, idx))
        form.addRow("מקום בעץ:", self.sec)
        gen = QHBoxLayout()
        self.g_count, self.g_sub = QSpinBox(), QSpinBox()
        self.g_count.setRange(1, 999)
        self.g_count.setValue(10)
        self.g_sub.setRange(0, 200)
        self.g_name, self.g_subname = QLineEdit("פרק"), QLineEdit("הלכה")
        for w in (self.g_name, self.g_subname):
            w.setMaximumWidth(80)
        for w in (QLabel("צור"), self.g_count, self.g_name, QLabel("ובכל אחד"), self.g_sub, self.g_subname):
            gen.addWidget(w)
        gen.addWidget(button("צור", self.generate))
        gen.addStretch()
        form.addRow("מבנה:", gen)
        lay.addLayout(form)
        lay.addWidget(note("או כתבו בעצמכם: שורה לכל פריט, ושני רווחים בתחילת שורה לפריט שבתוך הקודם. "
                           "שורה כמו \"פרק ג\" תוצג כמלבן קטן, ושורה אחרת (\"הלכות שמיטה\") ככותרת."))
        self.outline = QPlainTextEdit(custom.outline_text((self.book or {}).get("tree", [])))
        self.outline.setMinimumHeight(240)
        self.outline.setTabChangesFocus(False)
        lay.addWidget(self.outline)
        self.msg = label("")
        row = QHBoxLayout()
        if self.book:
            row.addWidget(button("מחק את הספר", self.delete))
        row.addWidget(self.msg, 1)
        row.addWidget(button("ביטול", self.reject))
        row.addWidget(button("שמירה", self.save, primary=True))
        lay.addLayout(row)

    def generate(self) -> None:
        if self.outline.toPlainText().strip():
            if QMessageBox.question(self, "ספר אישי", "להחליף את המבנה שכתוב עכשיו?") != QMessageBox.StandardButton.Yes:
                return
        self.outline.setPlainText(custom.generate(self.g_count.value(), self.g_name.text().strip() or "פרק",
                                                  self.g_sub.value(), self.g_subname.text().strip() or "הלכה"))

    def save(self) -> None:
        name = self.name.text().strip()[:60]
        if not name:
            self.msg.setText("צריך לתת שם לספר")
            return
        books = store.custom_books()
        old = next((b for b in books if self.book and b["id"] == self.book["id"]), None)
        tree = custom.parse_outline(self.outline.toPlainText(), old["tree"] if old else None)
        sec = self.sec.currentData() or "custom"
        entry = {"id": old["id"] if old else "c%d" % int(time.time() * 1000), "he": name, "sec": sec,
                 "sec_he": "אישי" if sec == "custom" else self.sec.currentText(), "tree": tree}
        books = [entry if b is old else b for b in books] if old else books + [entry]
        store.save_custom_books(books)
        from ..core import events

        events.emit("places_changed")
        self.accept()

    def delete(self) -> None:
        if QMessageBox.question(self, "מחיקת ספר", "למחוק את הספר? השאלות שלו יישארו, בלי מקום.") \
                != QMessageBox.StandardButton.Yes:
            return
        bid = self.book["id"]
        col = _mw().col
        prefix = tags.PREFIX + bid + "::"
        notes = []
        for nid in col.find_notes(f'"tag:{prefix}*"'):
            n = col.get_note(nid)
            n.tags = [t for t in n.tags if not t.startswith(prefix)]
            notes.append(n)
        pos = col.add_custom_undo_entry("מחיקת ספר אישי")
        if notes:
            col.update_notes(notes)
        undo.finish(col, pos)
        store.save_custom_books([b for b in store.custom_books() if b["id"] != bid])
        from ..core import events

        events.emit("places_changed")
        self.accept()


def choose_custom_book(parent: Any) -> None:
    """Menu: a new personal book, or editing one of yours."""
    from aqt.qt import QInputDialog

    books = store.custom_books()
    if not books:
        CustomBookDialog(parent).show()
        return
    names = ["＋ ספר חדש"] + [b["he"] for b in books]
    name, ok = QInputDialog.getItem(parent, "ספרים אישיים", "איזה ספר?", names, 0, False)
    if ok:
        book_id = None if name == names[0] else books[names.index(name) - 1]["id"]
        CustomBookDialog(parent, book_id).show()


# ---------------------------------------------------------------- an exam on a range


class PlaceExamDialog(QDialog):
    def __init__(self, parent: QWidget) -> None:
        super().__init__(parent)
        from ..core.day import today
        from ..schedule.dates_ui import HebDateEdit

        style_dialog(self, "מבחן על טווח בספר", min_width=560)
        lay = QVBoxLayout(self)
        lay.addWidget(title("מבחן על טווח בספר"))
        lay.addWidget(note("בחרו ספר, טווח ותאריך. כל שאלה בטווח שהייתה חוזרת רק אחרי המבחן תוקדם, ותתפזר על ימי "
                           "הלימוד שנשארו; שאלה שעונים עליה בימים האלה תחזור שוב בימים האחרונים שלפני המבחן."))
        self.rows = store.place_rows()
        form = QFormLayout()
        self.book, self.gfrom, self.gto = QComboBox(), QComboBox(), QComboBox()
        for bid, name, n in exams.books_with_questions(self.rows):
            self.book.addItem(f"{name}  ({n})", bid)
        self.date = HebDateEdit(today() + dt.timedelta(days=21))
        form.addRow("ספר:", self.book)
        form.addRow("מ־:", self.gfrom)
        form.addRow("עד (כולל):", self.gto)
        form.addRow("תאריך המבחן:", self.date)
        lay.addLayout(form)
        self.info = label("", "SLResult")
        lay.addWidget(self.info)
        self.list = QListWidget()
        self.list.setMaximumHeight(110)
        self.list_label = note("מבחנים שנקבעו:")
        lay.addWidget(self.list_label)
        lay.addWidget(self.list)
        row = QHBoxLayout()
        self.del_btn = button("הסר את המבחן המסומן", self.delete)
        row.addWidget(self.del_btn)
        row.addStretch()
        row.addWidget(button("סגירה", self.reject))
        self.ok = button("קבע מבחן", self.create, primary=True)
        row.addWidget(self.ok)
        lay.addLayout(row)
        qconnect(self.book.currentIndexChanged, lambda _i: self.fill_groups())
        qconnect(self.gfrom.currentIndexChanged, lambda _i: self.update_info())
        qconnect(self.gto.currentIndexChanged, lambda _i: self.update_info())
        qconnect(self.date.dateChanged, lambda _d: self.update_info())
        self.fill_list()
        if self.book.count():
            self.fill_groups()
        else:
            self.info.setText("אין עדיין שאלות שמשויכות למקום בספרים.")
            self.ok.setEnabled(False)

    def fill_groups(self) -> None:
        self.gfrom.blockSignals(True)
        self.gto.blockSignals(True)
        self.gfrom.clear()
        self.gto.clear()
        for g, name, n in exams.book_groups(self.book.currentData(), self.rows):
            self.gfrom.addItem(f"{name}  ({n})", g)
            self.gto.addItem(f"{name}  ({n})", g)
        self.gto.setCurrentIndex(self.gto.count() - 1)
        self.gfrom.blockSignals(False)
        self.gto.blockSignals(False)
        self.update_info()

    def current(self) -> tuple | None:
        book, gf, gt = self.book.currentData(), self.gfrom.currentData(), self.gto.currentData()
        if not (book and gf and gt):
            return None
        return book, gf, gt, exams.cids_in_range(book, gf, gt, self.rows)

    def update_info(self) -> None:
        from ..schedule.examdate import days_left, study_offsets

        c = self.current()
        n = len(c[3]) if c else 0
        date = self.date.date()
        left = days_left(date)
        self.ok.setEnabled(bool(n) and left >= 1)
        if left < 1:
            self.info.setText("בחרו תאריך מאוחר יותר – לפחות מחר.")
            return
        days = len(study_offsets(date))
        self.info.setText(("שאלה אחת בטווח" if n == 1 else f"{n} שאלות בטווח") + f" · {days} ימי לימוד עד המבחן"
                          + (f" · בערך {-(-n // max(1, days))} ביום" if n else ""))

    def fill_list(self) -> None:
        from ..schedule.hebcal import hebrew_text

        self.list.clear()
        for e in exams.exams():
            it = QListWidgetItem(f"{e['label']} · {hebrew_text(dt.date.fromisoformat(e['date']), False)}")
            it.setData(Qt.ItemDataRole.UserRole, e["id"])
            self.list.addItem(it)
        has = self.list.count() > 0
        for w in (self.list, self.list_label, self.del_btn):
            w.setVisible(has)

    def create(self) -> None:
        c = self.current()
        if not c or not c[3]:
            return
        book, gf, gt, _cids = c
        strip = lambda s: s.rsplit("  (", 1)[0]  # noqa: E731 – the name without the count
        lab = exams.range_label(book, strip(self.gfrom.currentText()), strip(self.gto.currentText()))
        n, moved = exams.create(book, gf, gt, self.date.date(), lab)
        _toast(f"נקבע מבחן: {lab} – {n} שאלות, {moved} הוקדמו")
        self.accept()

    def delete(self) -> None:
        it = self.list.currentItem()
        if it is not None:
            exams.delete(it.data(Qt.ItemDataRole.UserRole))
            self.fill_list()


# ---------------------------------------------------------------- pausing a book


class PauseDialog(QDialog):
    def __init__(self, parent: QWidget) -> None:
        super().__init__(parent)
        from ..core.day import today
        from ..schedule.dates_ui import HebDateEdit

        style_dialog(self, "השהיית ספר", min_width=520)
        lay = QVBoxLayout(self)
        lay.addWidget(title("השהיית ספר עד תאריך"))
        lay.addWidget(note("החזרות של הספר יחכו עד התאריך, ואז יחזרו מפוזרות על כמה ימים כדי שלא יהיה עומס. "
                           "שאלות חדשות של הספר מושהות עד אז."))
        form = QFormLayout()
        self.book = QComboBox()
        for bid, name, n in exams.books_with_questions(store.place_rows()):
            self.book.addItem(f"{name}  ({n})", bid)
        self.until = HebDateEdit(today() + dt.timedelta(days=30))
        form.addRow("ספר:", self.book)
        form.addRow("עד:", self.until)
        lay.addLayout(form)
        self.list = QListWidget()
        self.list.setMaximumHeight(110)
        self.list_label = note("ספרים מושהים:")
        lay.addWidget(self.list_label)
        lay.addWidget(self.list)
        row = QHBoxLayout()
        self.cancel_btn = button("בטל את ההשהיה המסומנת", self.unpause)
        row.addWidget(self.cancel_btn)
        row.addStretch()
        row.addWidget(button("סגירה", self.reject))
        self.ok = button("השהה", self.do_pause, primary=True)
        self.ok.setEnabled(self.book.count() > 0)
        row.addWidget(self.ok)
        lay.addLayout(row)
        self.fill()

    def fill(self) -> None:
        from ..schedule.hebcal import hebrew_text

        self.list.clear()
        for p in pause.pauses():
            it = QListWidgetItem(f"{store.place_label(p['book'], '')} – עד "
                                 f"{hebrew_text(dt.date.fromisoformat(p['until']), False)}")
            it.setData(Qt.ItemDataRole.UserRole, p["book"])
            self.list.addItem(it)
        has = self.list.count() > 0
        for w in (self.list, self.list_label, self.cancel_btn):
            w.setVisible(has)

    def do_pause(self) -> None:
        from ..core.day import today
        from ..schedule.hebcal import hebrew_text

        until = self.until.date()
        if until <= today():
            _toast("בחרו תאריך מאוחר יותר")
            return
        book = self.book.currentData()
        revs, news = pause.pause_book(book, until)
        _toast(f"{store.place_label(book, '')} מושהה עד {hebrew_text(until, False)} "
               f"({revs} חזרות, {news} חדשות)")
        self.fill()

    def unpause(self) -> None:
        it = self.list.currentItem()
        if it is not None:
            pause.unpause_book(it.data(Qt.ItemDataRole.UserRole))
            _toast("ההשהיה בוטלה")
            self.fill()

