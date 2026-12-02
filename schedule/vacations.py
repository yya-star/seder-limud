"""The "חופשות והפסקות" window."""

from __future__ import annotations

import datetime as dt
from typing import Any

from aqt.qt import (QCheckBox, QDialog, QFormLayout, QGroupBox, QHBoxLayout, QLineEdit, QListWidget,
                    QPushButton, QVBoxLayout, QWidget, qconnect)

from ..core.config import cfg, set_cfg
from ..core.day import today
from ..core.ui import button, note, style_dialog, title
from ..core import hebcal as H
from ..core.dates_ui import HebDateEdit
from .offdays import occurrences, parse_vacation, reset, vacation_to_cfg

# suggestions to start from: (name, (Hebrew month, day) from, to) – can be changed before adding
PRESETS = [
    ("בין הזמנים – תשרי", (7, 11), (7, 29)),
    ("בין הזמנים – ניסן", (1, 1), (1, 29)),
    ("בין הזמנים – אב", (5, 9), (5, 29)),
]

_MODE_TEXT = {"after": "הן יידחו ליום הלימוד שאחרי.",
              "freeze": "הימים האלה ייחשבו כאילו לא היו – החזרות יזוזו קדימה בלי להצטבר."}


def _ltr(a: dt.date, b: dt.date) -> str:
    """A general date range kept left-to-right inside Hebrew text."""
    return f"\u2066{a:%d/%m/%Y} – {b:%d/%m/%Y}\u2069"


def describe(v: dict, t: dt.date) -> str:
    nxt = next(((a, b) for a, b in occurrences(v, t) if b >= t), (v["start"], v["end"]))
    a, b = nxt
    days = (b - a).days + 1
    if v["yearly"]:
        when = (f"כל שנה: {H.hebrew_text(a, False)} – {H.hebrew_text(b, False)}"
                f"   · הבאה: {_ltr(a, b)}")
    else:
        when = f"{H.hebrew_text(a)} – {H.hebrew_text(b)}   ({_ltr(a, b)})"
    name = f"{v['name']}:  " if v.get("name") else ""
    return f"{name}{when}   · {days} ימים"


class VacationDialog(QDialog):
    def __init__(self, parent: QWidget) -> None:
        super().__init__(parent)
        style_dialog(self, "חופשות והפסקות", min_width=640)
        lay = QVBoxLayout(self)
        lay.addWidget(title("חופשות והפסקות"))
        what = _MODE_TEXT.get(cfg("off_day_mode"), "הן יוקדמו ליום הלימוד שלפני.")
        lay.addWidget(note(f"בימים אלה לא יתוזמנו חזרות – {what}\n"
                           "התאריכים נבחרים בתאריך עברי. חופשה \"כל שנה\" חוזרת לבד בכל שנה באותם ימים בלוח העברי."))
        self.list = QListWidget()
        self.list.setMinimumHeight(150)
        lay.addWidget(self.list)

        box = QGroupBox("חופשה חדשה")
        form = QFormLayout(box)
        pre = QHBoxLayout()
        for name, a, b in PRESETS:
            pb = QPushButton(name.split("–")[-1].strip())
            pb.setToolTip(f"{name}: הצעה להתחלה – אפשר לשנות את התאריכים לפני ההוספה")
            qconnect(pb.clicked, lambda _c=False, n=name, a=a, b=b: self.preset(n, a, b))
            pre.addWidget(pb)
        pre.addStretch()
        form.addRow("בין הזמנים:", pre)
        self.name = QLineEdit()
        self.name.setPlaceholderText("לא חובה – למשל: בין הזמנים, נסיעה")
        form.addRow("שם:", self.name)
        t = today()
        self.start = HebDateEdit(t)
        self.end = HebDateEdit(t + dt.timedelta(days=7))
        form.addRow("מ:", self.start)
        form.addRow("עד (כולל):", self.end)
        self.yearly = QCheckBox("כל שנה (לפי התאריך העברי)")
        form.addRow("", self.yearly)
        form.addRow("", button("＋ הוספה לרשימה", self.add))
        lay.addWidget(box)

        row = QHBoxLayout()
        row.addWidget(button("מחיקת החופשה המסומנת", self.remove))
        row.addStretch()
        row.addWidget(button("ביטול", self.reject))
        row.addWidget(button("שמירה וסידור החזרות", self.save, primary=True))
        lay.addLayout(row)
        self.items: list[dict] = [v for v in (parse_vacation(x) for x in cfg("vacations") or []) if v]
        self.fill()

    def preset(self, name: str, a: tuple[int, int], b: tuple[int, int]) -> None:
        t = today()
        y = H.from_date(t)[0]
        if H.to_date(y, *b) < t:  # this year's has passed – next year's
            y += 1
        self.start.setDate(H.to_date(y, *a))
        self.end.setDate(H.to_date(y, *b))
        self.name.setText(name)
        self.yearly.setChecked(True)

    def fill(self) -> None:
        self.list.clear()
        t = today()
        for v in self.items:
            self.list.addItem(describe(v, t))

    def add(self) -> None:
        a, b = sorted((self.start.date(), self.end.date()))
        self.items.append(dict(start=a, end=b, yearly=self.yearly.isChecked(), name=self.name.text().strip()))
        self.items.sort(key=lambda v: v["start"])
        self.name.clear()
        self.yearly.setChecked(False)
        self.fill()

    def remove(self) -> None:
        r = self.list.currentRow()
        if r >= 0:
            del self.items[r]
            self.fill()

    def save(self) -> None:
        from aqt import mw

        from .moves import apply_moves

        t = today()
        # one-time vacations that already ended are forgotten (yearly ones stay)
        self.items = [v for v in self.items if v["yearly"] or v["end"] >= t]
        set_cfg("vacations", [vacation_to_cfg(v) for v in self.items])
        reset()
        horizon = 14
        for v in self.items:
            for a, b in occurrences(v, t):
                if t <= b and a <= t + dt.timedelta(days=120):
                    horizon = max(horizon, (b - t).days + 1)
        self.accept()
        apply_moves(mw, min(horizon, 120))


def open_vacations(parent: Any = None) -> Any:
    from aqt import mw

    d = VacationDialog(parent or mw)
    d.show()
    return d
