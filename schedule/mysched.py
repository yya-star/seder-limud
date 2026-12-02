""""התזמון שלי" – personal scheduling in plain words.

Everything here is Anki's own scheduling settings (no override of the
scheduler): the learning steps, the relearning steps, the maximum interval, the
daily limits, FSRS / SM-2 and the memory goal, plus the study days.

"Days instead of minutes" (what בור סוד called "נקודת פתיחה בימים") is done with
learning steps in days: with steps [a, g]
    שוב  → a days        (back to the first step)
    קשה  → (a + g) / 2   (Anki: the average of the first two steps)
    טוב  → g days        (the second step)
    קל   → graduates: the "easy interval" with SM-2, FSRS's own choice with FSRS
and a forgotten question comes back after the relearning step (n days).

Changes to the steps are written only if the steps controls were touched, so
opening and saving never rewrites settings the user didn't change.
"""

from __future__ import annotations

import re
from typing import Any

from aqt.qt import (QButtonGroup, QCheckBox, QComboBox, QDialog, QFormLayout, QGroupBox, QHBoxLayout, QLabel,
                    QLineEdit, QRadioButton, QScrollArea, QSpinBox, QTabWidget, QVBoxLayout, QWidget, qconnect)

from ..core import events
from ..core.config import cfg, set_many
from ..core.day import today
from ..core.decks import open_options, pretty
from ..core.errors import log_error
from ..core.ui import button, label, note, style_dialog
from . import presets
from ..core.dates_ui import study_decks
from .memory import GoalPicker, ScopeBox, own_preset_name
from .offdays import DAY_NAMES, DAY_PY, DEFAULT_DAYS, OffDays

DAY = 1440.0  # minutes

# (name, explanation, again, good, easy, lapse days (0 = minutes), max interval)
PRESETS = [
    ("צפוף", "לחומר חדש או קשה, לקראת מבחן", 1, 3, 5, 1, 180),
    ("רגיל", "ההמלצה ללימוד יומי", 1, 5, 8, 3, 365),
    ("מרווח", "לחומר שכבר יושב טוב", 1, 7, 14, 3, 730),
]
ANKI_STEPS = ([1.0, 10.0], [10.0])  # Anki's defaults, in minutes
MAX_CHOICES = [(180, "חצי שנה"), (365, "שנה"), (730, "שנתיים"), (1825, "חמש שנים"), (36500, "ללא הגבלה")]


# ---------------------------------------------------------------- pure helpers


def days_label(days: float) -> str:
    d = int(round(days))
    names = {1: "מחר", 2: "מחרתיים", 7: "שבוע", 14: "שבועיים", 30: "חודש", 365: "שנה"}
    if d in names:
        return names[d]
    if d % 30 == 0 and d < 360:
        return f"{d // 30} חודשים"
    return f"{d} ימים"


def steps_text(steps: list[float]) -> str:
    out = []
    for m in steps:
        if m >= DAY and abs(m / DAY - round(m / DAY)) < 1e-6:
            out.append(f"{int(round(m / DAY))}d")
        elif m >= 60 and abs(m / 60 - round(m / 60)) < 1e-6:
            out.append(f"{int(round(m / 60))}h")
        elif m < 1:
            out.append(f"{int(round(m * 60))}s")
        else:
            out.append(f"{m:g}m")
    return " ".join(out)


def parse_steps(text: str) -> list[float] | None:
    """"1m 10m 1d" → minutes. None if not valid."""
    text = text.replace(",", " ").strip()
    if not text:
        return []
    out = []
    for tok in text.split():
        m = re.fullmatch(r"(\d+(?:\.\d+)?)([smhd]?)", tok.lower())
        if not m:
            return None
        val = float(m.group(1))
        out.append({"s": val / 60, "m": val, "h": val * 60, "d": val * DAY}[m.group(2) or "m"])
    return out


def day_steps(steps: list[float]) -> tuple[int, int] | None:
    """(again, good) when the steps are exactly two whole days, a < g; else None."""
    if len(steps) == 2 and all(s >= DAY and abs(s / DAY - round(s / DAY)) < 1e-6 for s in steps):
        a, g = int(round(steps[0] / DAY)), int(round(steps[1] / DAY))
        if a < g:
            return a, g
    return None


def lapse_days(steps: list[float]) -> int:
    """Days of a single whole-day relearning step; 0 otherwise (minutes)."""
    if len(steps) == 1 and steps[0] >= DAY and abs(steps[0] / DAY - round(steps[0] / DAY)) < 1e-6:
        return int(round(steps[0] / DAY))
    return 0


def first_answers(again: int, good: int, easy: int, fsrs: bool) -> list[tuple[str, str]]:
    """What each button does the first time a new question is shown (days mode)."""
    hard = (again + good) / 2
    return [("שוב", days_label(again)), ("קשה", days_label(hard)), ("טוב", days_label(good)),
            ("קל", "לפי FSRS" if fsrs else days_label(easy))]


def graduating_good(good: int) -> int:
    """SM-2: the interval after "טוב" on the last step – about 2.5 × the step."""
    return max(good + 1, int(round(good * 2.5)))


# ---------------------------------------------------------------- the window


class DaysSpin(QSpinBox):
    """A number of days: "יום 1" / "3 ימים"."""

    def textFromValue(self, v: int) -> str:  # noqa: N802 – Qt's name
        return "יום 1" if v == 1 else f"{v} ימים"

    def valueFromText(self, text: str) -> int:  # noqa: N802
        digits = re.sub(r"\D", "", text)
        return int(digits) if digits else self.minimum()

    def validate(self, text: str, pos: int) -> Any:
        from aqt.qt import QValidator

        return (QValidator.State.Acceptable if re.sub(r"\D", "", text) else QValidator.State.Intermediate, text, pos)


class MySchedule(QDialog):
    def __init__(self, parent: QWidget, did: int | None = None) -> None:
        super().__init__(parent)
        from aqt import mw

        self.mw = mw
        self.data: Any = None
        self.steps_touched = False
        self._loading = False
        style_dialog(self, "התזמון שלי", min_width=760)
        self.resize(800, 760)
        lay = QVBoxLayout(self)
        tabs = QTabWidget()
        self.tabs = tabs
        tabs.addTab(self._scroll(self._intervals_tab(did)), "מרווחים וזכירה")
        tabs.addTab(self._scroll(self._days_tab()), "ימי לימוד וחופשות")
        lay.addWidget(tabs)
        self.save_btn = button("שמירה", self.save, primary=True)
        row = QHBoxLayout()
        row.addWidget(button("הגדרות מתקדמות של אנקי…", self._advanced))
        row.addStretch()
        row.addWidget(button("ביטול", self.reject))
        row.addWidget(self.save_btn)
        lay.addLayout(row)
        self.load()

    @staticmethod
    def _scroll(w: QWidget) -> QScrollArea:
        sa = QScrollArea()
        sa.setWidgetResizable(True)
        sa.setWidget(w)
        return sa

    # ---- tab 1: intervals

    def _intervals_tab(self, did: int | None) -> QWidget:
        page = QWidget()
        v = QVBoxLayout(page)
        v.setSpacing(8)
        scope = QGroupBox("על מה")
        sl = QVBoxLayout(scope)
        self.all_rb = QRadioButton("כל החפיסות – אותו תזמון לכל הלימוד")
        self.one_rb = QRadioButton("חפיסה מסוימת:")
        grp0 = QButtonGroup(self)
        grp0.addButton(self.all_rb)
        grp0.addButton(self.one_rb)
        sl.addWidget(self.all_rb)
        drow = QHBoxLayout()
        drow.addWidget(self.one_rb)
        self.deck = QComboBox()
        self.deck.setMaxVisibleItems(20)
        cur = did or self.mw.col.decks.get_current_id()
        for d_id, name in study_decks():
            self.deck.addItem(pretty(name), d_id)
            if d_id == cur:
                self.deck.setCurrentIndex(self.deck.count() - 1)
        drow.addWidget(self.deck, 1)
        sl.addLayout(drow)
        (self.one_rb if did is not None or not cfg("schedule_apply_all") else self.all_rb).setChecked(True)
        qconnect(self.deck.currentIndexChanged, lambda _i: self.load())
        qconnect(self.all_rb.toggled, lambda _on: self.load())
        v.addWidget(scope)
        self.preset_info = note("")
        v.addWidget(self.preset_info)
        self.scope_holder = QVBoxLayout()
        v.addLayout(self.scope_holder)
        self.scope: ScopeBox | None = None

        algo = QGroupBox("אלגוריתם")
        al = QVBoxLayout(algo)
        self.fsrs = QRadioButton("FSRS – לומד מההיסטוריה שלך כמה מהר אתה שוכח (מומלץ)")
        self.sm2 = QRadioButton("SM-2 – הקלאסי: כל \"טוב\" מכפיל את המרווח בערך פי 2.5")
        al.addWidget(self.fsrs)
        al.addWidget(self.sm2)
        al.addWidget(note("ההחלפה חלה על כל האוסף. היסטוריית החזרות נשמרת, ואפשר לחזור בכל עת."))
        qconnect(self.fsrs.toggled, lambda _on: self._refresh())
        v.addWidget(algo)

        pre = QHBoxLayout()
        pre.addWidget(QLabel("ערכה מוכנה:"))
        for i, (name, tip, *_rest) in enumerate(PRESETS):
            pre.addWidget(button(name, lambda i=i: self.apply_preset(i), tip=tip))
        pre.addWidget(button("כמו אנקי (בדקות)", self.apply_anki, tip="שלבי למידה בדקות, כמו ברירת המחדל של אנקי"))
        pre.addStretch()
        v.addLayout(pre)

        first = QGroupBox("שאלה חדשה – אחרי הפעם הראשונה")
        fl = QVBoxLayout(first)
        self.mode_days = QRadioButton("חוזרת בימים (מומלץ ללימוד יומי)")
        self.mode_min = QRadioButton("חוזרת עוד היום, אחרי דקות (כמו אנקי)")
        grp = QButtonGroup(self)
        grp.addButton(self.mode_days)
        grp.addButton(self.mode_min)
        fl.addWidget(self.mode_days)
        grid = QFormLayout()
        self.again = self._days_spin(1, 30)
        self.good = self._days_spin(2, 60)
        self.easy = self._days_spin(1, 365)
        self.hard_lbl = note("")
        self.easy_fsrs = note("ב-FSRS: לפי FSRS (בדרך כלל יותר מ\"טוב\")")
        grid.addRow("\"שוב\" ← אחרי", self.again)
        grid.addRow("\"קשה\" ←", self.hard_lbl)
        grid.addRow("\"טוב\" ← אחרי", self.good)
        easy_row = QHBoxLayout()
        easy_row.addWidget(self.easy)
        easy_row.addWidget(self.easy_fsrs)
        easy_row.addStretch()
        grid.addRow("\"קל\" ← אחרי", easy_row)
        self.days_box = QWidget()
        self.days_box.setLayout(grid)
        fl.addWidget(self.days_box)
        fl.addWidget(self.mode_min)
        self.min_steps = QLineEdit()
        self.min_steps.setPlaceholderText("לדוגמה: 1m 10m  (דקות m, שעות h, ימים d)")
        self.min_row = QWidget()
        mr = QFormLayout(self.min_row)
        mr.setContentsMargins(24, 0, 0, 0)
        mr.addRow("שלבי למידה:", self.min_steps)
        fl.addWidget(self.min_row)
        v.addWidget(first)

        lapse = QGroupBox("שאלה ששכחתי (\"שוב\" על שאלה שכבר למדתי)")
        ll = QHBoxLayout(lapse)
        self.lapse_days_rb = QRadioButton("חוזרת אחרי")
        self.lapse = self._days_spin(1, 30)
        self.lapse_min_rb = QRadioButton("חוזרת עוד היום (אחרי 10 דקות)")
        grp2 = QButtonGroup(self)
        grp2.addButton(self.lapse_days_rb)
        grp2.addButton(self.lapse_min_rb)
        for w in (self.lapse_days_rb, self.lapse, self.lapse_min_rb):
            ll.addWidget(w)
        ll.addStretch()
        v.addWidget(lapse)

        more = QGroupBox("כמויות")
        ml = QFormLayout(more)
        self.max_ivl = QComboBox()
        self.max_ivl.setMaximumWidth(200)
        for d, name in MAX_CHOICES:
            self.max_ivl.addItem(name, d)
        ml.addRow("המרווח הארוך ביותר:", self.max_ivl)
        self.new_day = QSpinBox()
        self.new_day.setRange(0, 9999)
        self.new_day.setMaximumWidth(120)
        ml.addRow("שאלות חדשות ביום:", self.new_day)
        self.rev_day = QSpinBox()
        self.rev_day.setRange(0, 99999)
        self.rev_day.setMaximumWidth(120)
        ml.addRow("מקסימום חזרות ביום:", self.rev_day)
        v.addWidget(more)

        self.goal_box = QGroupBox("כמה טוב לזכור (FSRS)")
        gl = QVBoxLayout(self.goal_box)
        self.goal = GoalPicker(self)
        gl.addWidget(self.goal)
        v.addWidget(self.goal_box)

        prev = QGroupBox("איך זה ייראה")
        pl = QVBoxLayout(prev)
        self.preview = label("")
        pl.addWidget(self.preview)
        v.addWidget(prev)

        self.children = QCheckBox("להחיל גם על כל תתי-החפיסות")
        self.children.setVisible(False)
        v.addWidget(self.children)
        v.addStretch()

        for w in (self.again, self.good, self.easy, self.lapse):
            qconnect(w.valueChanged, lambda _v: self._touched())
        for w in (self.mode_days, self.mode_min, self.lapse_days_rb, self.lapse_min_rb):
            qconnect(w.toggled, lambda _on: self._touched())
        qconnect(self.min_steps.textEdited, lambda _t: self._touched())
        qconnect(self.max_ivl.currentIndexChanged, lambda _i: self._refresh())
        return page

    def _days_spin(self, lo: int, hi: int) -> QSpinBox:
        s = DaysSpin()
        s.setRange(lo, hi)
        s.setMaximumWidth(120)
        return s

    # ---- tab 2: study days

    def _days_tab(self) -> QWidget:
        page = QWidget()
        v = QVBoxLayout(page)
        v.addWidget(note("סמנו באילו ימים אתם לומדים. אנקי יעדיף לתזמן חזרות לימים האלה (Easy Days), "
                         "וחזרות שבכל זאת נופלות על יום חופש יסודרו לפי הבחירה למטה."))
        row = QHBoxLayout()
        cur_days = set(cfg("study_days") or DEFAULT_DAYS)
        self.day_cbs: list[tuple[int, QCheckBox]] = []
        for name, py in zip(DAY_NAMES, DAY_PY):
            cb = QCheckBox(name)
            cb.setChecked(py in cur_days)
            qconnect(cb.toggled, lambda _on: self._refresh())
            row.addWidget(cb)
            self.day_cbs.append((py, cb))
        row.addStretch()
        v.addLayout(row)
        yrow = QHBoxLayout()
        self.yomtov = QCheckBox("ימים טובים הם ימי חופש")
        self.yomtov.setChecked(bool(cfg("skip_yomtov")))
        self.diaspora = QComboBox()
        self.diaspora.addItem("ארץ ישראל", False)
        self.diaspora.addItem("חוץ לארץ (יום טוב שני)", True)
        self.diaspora.setCurrentIndex(1 if cfg("diaspora") else 0)
        yrow.addWidget(self.yomtov)
        yrow.addWidget(self.diaspora)
        yrow.addStretch()
        v.addLayout(yrow)
        box = QGroupBox("חזרה שנופלת על יום חופש (שבת, חג, חופשה)")
        bl = QVBoxLayout(box)
        self.mode_btns: dict[str, QRadioButton] = {}
        cur_mode = cfg("off_day_mode") or "before"
        for key, text in (("before", "להקדים ליום הלימוד שלפני"),
                          ("after", "לדחות ליום הלימוד שאחרי"),
                          ("freeze", "כאילו היום לא קיים – הזמן נעצר, וכל החזרות זזות קדימה לפי מספר ימי החופש")):
            rb = QRadioButton(text)
            rb.setChecked(key == cur_mode)
            bl.addWidget(rb)
            self.mode_btns[key] = rb
        self.auto_move = QCheckBox("לסדר אוטומטית פעם ביום, בפתיחת אנקי")
        self.auto_move.setChecked(bool(cfg("auto_move_off_days")))
        bl.addWidget(self.auto_move)
        v.addWidget(box)
        brow = QHBoxLayout()
        from .moves import apply_moves, spread_backlog
        from .vacations import open_vacations

        brow.addWidget(button("🏖 חופשות והפסקות…", lambda: open_vacations(self)))
        brow.addWidget(button("⇉ פיזור חזרות שהצטברו…", lambda: spread_backlog(self),
                              tip="אחרי הפסקה: לחלק את החזרות שהצטברו על כמה ימים"))
        brow.addWidget(button("סידור חזרות מימי חופש עכשיו", lambda: apply_moves(self, 21)))
        brow.addStretch()
        v.addLayout(brow)
        v.addStretch()
        return page

    # ---- loading

    def load(self) -> None:
        did = self.deck.currentData()
        if not did:
            return
        self._loading = True
        try:
            self.data = presets.configs_for(did)
            cur = presets.current_of(self.data)
            conf = cur.config.config
            others = cur.use_count - 1
            n_presets = len(self.data.all_config)
            if self.all_rb.isChecked():
                self.preset_info.setText(
                    "התזמון יחול על כל החפיסות."
                    + (f" כרגע יש {n_presets} קבוצות הגדרות שונות; הערכים כאן נלקחו מ\"{cur.config.name}\", "
                       "והשמירה תחיל אותם על כולן." if n_presets > 1 else ""))
            else:
                self.preset_info.setText(f"קבוצת ההגדרות: \"{cur.config.name}\""
                                         + (f" – משותפת לעוד {others} חפיסות." if others > 0 else " – רק לחפיסה זו."))
            self.deck.setEnabled(self.one_rb.isChecked())
            if self.scope is not None:
                self.scope.setParent(None)
                self.scope = None
            if self.one_rb.isChecked():
                self.scope = ScopeBox(did, self._refresh)
                self.scope_holder.addWidget(self.scope)
            self.children.setVisible(self.one_rb.isChecked())
            (self.fsrs if self.data.fsrs else self.sm2).setChecked(True)
            learn, relearn = list(conf.learn_steps), list(conf.relearn_steps)
            ag = day_steps(learn)
            self.again.setValue(ag[0] if ag else 1)
            self.good.setValue(ag[1] if ag else max(2, conf.graduating_interval_good or 5))
            self.easy.setValue(conf.graduating_interval_easy or 8)
            (self.mode_days if ag else self.mode_min).setChecked(True)
            self.min_steps.setText(steps_text(learn))
            lp = lapse_days(relearn)
            self.lapse.setValue(lp or 3)
            (self.lapse_days_rb if lp else self.lapse_min_rb).setChecked(True)
            mx = conf.maximum_review_interval or 36500
            idx = self.max_ivl.findData(mx)
            if idx < 0:
                self.max_ivl.addItem(days_label(mx), mx)
                idx = self.max_ivl.count() - 1
            self.max_ivl.setCurrentIndex(idx)
            self.new_day.setValue(conf.new_per_day)
            self.rev_day.setValue(conf.reviews_per_day)
            self.goal.setValue(conf.desired_retention or 0.9)
            self.goal.set_deck(did, whole=self.all_rb.isChecked())
        finally:
            self._loading = False
        self.steps_touched = False
        self._refresh()

    def _touched(self) -> None:
        if not self._loading:
            self.steps_touched = True
        self._refresh()

    def apply_preset(self, i: int) -> None:
        _name, _tip, again, good, easy, lapse, mx = PRESETS[i]
        self.mode_days.setChecked(True)
        self.again.setValue(again)
        self.good.setValue(good)
        self.easy.setValue(easy)
        if lapse:
            self.lapse_days_rb.setChecked(True)
            self.lapse.setValue(lapse)
        else:
            self.lapse_min_rb.setChecked(True)
        idx = self.max_ivl.findData(mx)
        if idx >= 0:
            self.max_ivl.setCurrentIndex(idx)
        self.steps_touched = True
        self._refresh()

    def apply_anki(self) -> None:
        self.mode_min.setChecked(True)
        self.min_steps.setText(steps_text(ANKI_STEPS[0]))
        self.lapse_min_rb.setChecked(True)
        self.steps_touched = True
        self._refresh()

    # ---- the preview

    def _refresh(self) -> None:
        if self._loading:
            return
        fsrs = self.fsrs.isChecked()
        days = self.mode_days.isChecked()
        self.good.setMinimum(self.again.value() + 1)
        self.days_box.setEnabled(days)
        self.min_row.setEnabled(not days)
        self.easy.setVisible(not fsrs)
        self.easy_fsrs.setVisible(fsrs)
        self.lapse.setEnabled(self.lapse_days_rb.isChecked())
        self.goal_box.setVisible(fsrs)
        self.hard_lbl.setText(days_label((self.again.value() + self.good.value()) / 2) + " (באמצע)")
        if self.scope is None:
            self.save_btn.setEnabled(True)
            self.save_btn.setToolTip("")
        else:
            self.save_btn.setEnabled(self.scope.chosen())
            self.save_btn.setToolTip("" if self.scope.chosen() else "בחרו קודם למי לשנות (למעלה)")
        self.preview.setText("<br>".join(self.preview_lines()))

    def preview_lines(self) -> list[str]:
        fsrs = self.fsrs.isChecked()
        lines = []
        if self.mode_days.isChecked():
            a, g, e = self.again.value(), self.good.value(), self.easy.value()
            first = " · ".join(f"{b} ← {t}" for b, t in first_answers(a, g, e, fsrs))
            lines.append(f"<b>שאלה חדשה:</b> {first}")
            if fsrs:
                lines.append(f"אחרי \"טוב\" גם בפעם השנייה (אחרי {days_label(g)}), FSRS קובע את ההמשך לפי מטרת הזכירה.")
            else:
                g2 = graduating_good(g)
                lines.append(f"אחרי \"טוב\" גם בפעם השנייה: {days_label(g2)}, ומשם בערך פי 2.5 בכל \"טוב\".")
        else:
            steps = parse_steps(self.min_steps.text())
            lines.append("<b>שאלה חדשה:</b> " + ("שלבי הלמידה לא תקינים – כתבו למשל 1m 10m"
                                                  if steps is None else f"חוזרת עוד היום ({self.min_steps.text()})."))
        if self.lapse_days_rb.isChecked():
            lines.append(f"<b>שאלה ששכחתם:</b> חוזרת {days_label(self.lapse.value())}"
                         + (" ואז FSRS ממשיך." if fsrs else "."))
        else:
            lines.append("<b>שאלה ששכחתם:</b> חוזרת עוד היום, אחרי 10 דקות.")
        mx = self.max_ivl.currentData()
        if mx and mx < 36500:
            lines.append(f"אף שאלה לא תחכה יותר מ{self.max_ivl.currentText()}.")
        days = [py for py, cb in self.day_cbs if cb.isChecked()]
        off = [n for n, py in zip(DAY_NAMES, DAY_PY) if py not in days]
        if off:
            mode = next((k for k, b in self.mode_btns.items() if b.isChecked()), "before")
            what = {"before": "יוקדמו ליום שלפני", "after": "יידחו ליום שאחרי",
                    "freeze": "יזוזו קדימה כאילו היום לא היה"}[mode]
            lines.append(f"חזרות שנופלות על {', '.join(off)}"
                         + (" או על יום טוב" if self.yomtov.isChecked() else "") + f" {what}.")
        return lines

    # ---- saving

    def _advanced(self) -> None:
        did = self.deck.currentData()
        if did:
            open_options(did)

    def save(self) -> None:
        from aqt.utils import showWarning, tooltip

        days = sorted(py for py, cb in self.day_cbs if cb.isChecked())
        if not days:
            showWarning("צריך לסמן לפחות יום לימוד אחד.", parent=self)
            return
        learn = relearn = None
        if self.steps_touched:
            if self.mode_days.isChecked():
                learn = [self.again.value() * DAY, self.good.value() * DAY]
            else:
                learn = parse_steps(self.min_steps.text())
                if learn is None:
                    showWarning("שלבי הלמידה לא תקינים. כתבו למשל: 1m 10m", parent=self)
                    return
            relearn = [self.lapse.value() * DAY] if self.lapse_days_rb.isChecked() else list(ANKI_STEPS[1])
        mode = next((k for k, b in self.mode_btns.items() if b.isChecked()), "before")
        if mode == "freeze" and cfg("off_day_mode") != "freeze":
            from .moves import reset_freeze_marker

            reset_freeze_marker()  # count days off from now on
        set_many({"study_days": days, "skip_yomtov": self.yomtov.isChecked(),
                  "diaspora": bool(self.diaspora.currentData()), "off_day_mode": mode,
                  "auto_move_off_days": self.auto_move.isChecked()})
        easy_days = OffDays(days, False, False, [], today()).easy_days()
        days_mode = self.mode_days.isChecked()
        values = dict(new=self.new_day.value(), rev=self.rev_day.value(), max=self.max_ivl.currentData(),
                      goal=round(self.goal.value(), 2), easy=self.easy.value(), good=self.good.value())

        def change(conf: Any) -> None:
            conf.new_per_day = values["new"]
            conf.reviews_per_day = values["rev"]
            conf.maximum_review_interval = values["max"]
            conf.desired_retention = values["goal"]
            if learn is not None:
                presets.set_list(conf.learn_steps, learn)
                presets.set_list(conf.relearn_steps, relearn)
                if days_mode:
                    conf.graduating_interval_good = graduating_good(values["good"])
                    conf.graduating_interval_easy = max(values["easy"], conf.graduating_interval_good)

        def all_presets(conf: Any) -> None:
            presets.set_list(conf.easy_days_percentages, easy_days)

        did = self.deck.currentData()

        def done(_: Any) -> None:
            from . import EASY_DAYS_KEY

            self.mw.col.set_config(EASY_DAYS_KEY, easy_days)
            tooltip("התזמון נשמר ✔", parent=self.mw)
            events.emit("schedule_changed")

        everything = self.all_rb.isChecked()

        def all_and_change(conf: Any) -> None:
            all_presets(conf)
            change(conf)

        try:
            presets.update(self.mw, did, change, own_preset=bool(self.scope and self.scope.own()),
                           children=self.children.isChecked() and not everything, fsrs=self.fsrs.isChecked(),
                           change_others=all_and_change if everything else all_presets,
                           own_name=own_preset_name(did), on_done=done)
        except Exception:
            log_error("my schedule save")
            showWarning("השמירה לא הצליחה. הפרטים נרשמו ביומן התקלות.", parent=self)
            return
        self.accept()


def open_my_schedule(parent: Any = None, did: int | None = None) -> Any:
    from aqt import mw

    d = MySchedule(parent or mw, did)
    d.show()
    return d
