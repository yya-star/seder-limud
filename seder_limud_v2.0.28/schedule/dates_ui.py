"""Widgets for dates: a Hebrew date picker, a small "one date for a deck" window,
and choosing a deck."""

from __future__ import annotations

import datetime as dt
from typing import Any

from aqt.qt import (QCalendarWidget, QComboBox, QDate, QDialog, QHBoxLayout, QInputDialog, QLabel,
                    QPushButton, QToolButton, QVBoxLayout, QWidget, Qt, pyqtSignal, qconnect)

from ..core.decks import pretty
from ..core.ui import button, label, style_dialog
from ..core.ui import note as note_label, title as title_label
from . import hebcal as H


class HebDateEdit(QWidget):
    """Choose a date by its Hebrew day / month / year; the general date is shown
    small beside it, and 📅 picks by the general calendar."""

    dateChanged = pyqtSignal(object)  # dt.date

    def __init__(self, date: dt.date | None = None, parent: QWidget | None = None,
                 years_back: int = 1, years_ahead: int = 6) -> None:
        super().__init__(parent)
        self._busy = False
        lay = QHBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(4)
        self.day = QComboBox()
        self.day.setMaxVisibleItems(31)
        self.month = QComboBox()
        self.month.setMaxVisibleItems(13)
        self.year = QComboBox()
        this_year = H.from_date(dt.date.today())[0]
        self._years = list(range(this_year - years_back, this_year + years_ahead + 1))
        self._fill_years()
        for w in (self.day, self.month, self.year):
            lay.addWidget(w)
        self.general = QLabel("")
        self.general.setObjectName("SLMuted")
        lay.addWidget(self.general)
        cal = QToolButton()
        cal.setText("📅")
        cal.setToolTip("בחירה לפי הלוח הכללי")
        cal.setAutoRaise(True)
        qconnect(cal.clicked, self._pick_general)
        lay.addWidget(cal)
        qconnect(self.year.currentIndexChanged, lambda _i: self._rebuild())
        qconnect(self.month.currentIndexChanged, lambda _i: self._rebuild())
        qconnect(self.day.currentIndexChanged, lambda _i: self._changed())
        self.setDate(date or dt.date.today())

    def _fill_years(self) -> None:
        self.year.clear()
        for y in self._years:
            self.year.addItem(H.year_text(y), y)

    def date(self) -> dt.date:
        y = self.year.currentData() or self._years[0]
        return H.to_date(y, self.month.currentData() or 7, self.day.currentData() or 1)

    def setDate(self, date: dt.date) -> None:
        y, m, d = H.from_date(date)
        self._busy = True
        if y not in self._years:  # outside the list – add it, so any date can be shown
            self._years = sorted(set(self._years) | {y})
            self._fill_years()
        self.year.setCurrentIndex(self._years.index(y))
        self._fill(y, m, d)
        self._busy = False
        self._changed()

    def _fill(self, y: int, m: int, d: int) -> None:
        self.month.clear()
        for mm, name in H.months_of_year(y):
            self.month.addItem(name, mm)
        if m == 13 and not H.is_leap(y):
            m = 12
        self.month.setCurrentIndex(max(0, self.month.findData(m)))
        m = self.month.currentData()
        self.day.clear()
        n = H.month_length(m, y)
        for dd in range(1, n + 1):
            self.day.addItem(H.gematria(dd), dd)
        self.day.setCurrentIndex(max(0, min(d, n) - 1))

    def _rebuild(self) -> None:
        if self._busy:
            return
        self._busy = True
        self._fill(self.year.currentData(), self.month.currentData() or 7, self.day.currentData() or 1)
        self._busy = False
        self._changed()

    def _changed(self) -> None:
        if self._busy:
            return
        d = self.date()
        self.general.setText(f"({d:%d/%m/%Y})")
        self.dateChanged.emit(d)

    def _pick_general(self) -> None:
        dlg = QDialog(self)
        style_dialog(dlg, "בחירת תאריך")
        lay = QVBoxLayout(dlg)
        cal = QCalendarWidget()
        cur = self.date()
        cal.setSelectedDate(QDate(cur.year, cur.month, cur.day))
        lay.addWidget(cal)
        heb = QLabel(H.hebrew_text(cur))
        heb.setAlignment(Qt.AlignmentFlag.AlignCenter)
        lay.addWidget(heb)
        qconnect(cal.selectionChanged, lambda: heb.setText(H.hebrew_text(cal.selectedDate().toPyDate())))
        qconnect(cal.activated, lambda _d: dlg.accept())
        ok = QPushButton("בחירה")
        qconnect(ok.clicked, dlg.accept)
        lay.addWidget(ok)
        if dlg.exec():
            self.setDate(cal.selectedDate().toPyDate())


class DateGoalDialog(QDialog):
    """A small window asking for one date for a deck: a title, an explanation, the
    Hebrew date picker, a live result line, an optional note, and remove / cancel /
    save. Subclasses fill update(), save() and remove()."""

    def __init__(self, parent: QWidget, *, title: str, explanation: str, date_label: str, start: dt.date,
                 existing: bool, remove_text: str, save_text: str, note: str = "", min_width: int = 480) -> None:
        super().__init__(parent)
        style_dialog(self, title, min_width=min_width)
        lay = QVBoxLayout(self)
        lay.addWidget(title_label(title))
        lay.addWidget(note_label(explanation))
        row = QHBoxLayout()
        row.addWidget(QLabel(date_label))
        self.date = HebDateEdit(start)
        row.addWidget(self.date)
        row.addStretch()
        lay.addLayout(row)
        self.result = label("", "SLResult")
        lay.addWidget(self.result)
        if note:
            lay.addWidget(note_label(note))
        qconnect(self.date.dateChanged, self.update)
        buttons = QHBoxLayout()
        if existing:
            buttons.addWidget(button(remove_text, self.remove))
        buttons.addStretch()
        buttons.addWidget(button("ביטול", self.reject))
        self.ok = button(save_text, self.save, primary=True)
        buttons.addWidget(self.ok)
        lay.addLayout(buttons)
        self.update()

    def update(self, *_args: Any) -> None:  # the result line
        pass

    def save(self) -> None:
        pass

    def remove(self) -> None:
        pass



def study_decks() -> list[tuple[int, str]]:
    """Normal decks, without the "exam-only" ones (their root name comes from the
    exams part's setting, when there is one)."""
    from aqt import mw

    from ..core import config

    root = ""
    if "exam_root" in config.DEFAULTS:
        root = (config.cfg("exam_root") or "").strip()
    out = []
    for d in mw.col.decks.all_names_and_ids(include_filtered=False):
        if root and (d.name == root or d.name.startswith(root + "::")):
            continue
        out.append((d.id, d.name))
    return out


def pick_deck(parent: Any, prompt: str) -> int | None:
    from aqt import mw

    decks = study_decks()
    if not decks:
        return None
    names = [pretty(n) for _i, n in decks]
    cur = mw.col.decks.get_current_id()
    idx = next((i for i, (did, _n) in enumerate(decks) if did == cur), 0)
    name, ok = QInputDialog.getItem(parent, "בחירת חפיסה", prompt, names, idx, False)
    if not ok:
        return None
    return decks[names.index(name)][0]
