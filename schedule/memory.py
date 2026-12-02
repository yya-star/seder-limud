"""How well to remember: FSRS "desired retention" in plain words, with its price.

The learner picks a goal – שימור / רגיל / לקראת מבחן, or a number of their own –
and beside each goal sees what it costs for this deck: about how many reviews and
minutes a day, from Anki's own FSRS simulator run on the deck's real questions.

The goal lives in the deck's options preset; when other decks share it, the
window asks each time whether to change it for all of them or to give this deck a
preset of its own.
"""

from __future__ import annotations

from typing import Any

from aqt.operations import QueryOp
from aqt.qt import (QDialog, QGridLayout, QGroupBox, QLabel, QRadioButton, QSpinBox, QTimer, QVBoxLayout,
                    QWidget, Qt, pyqtSignal, qconnect)

from ..core.decks import deck_search, is_normal, leaf, pretty
from ..core.errors import log_error
from ..core.ui import button, buttons_row, note, style_dialog, title
from . import presets
from ..core.qt import mw as _mw

# (key, name, retention, what it means)
GOALS: list[tuple[str, str, float, str]] = [
    ("keep", "שימור", 0.85, "מעט חזרות – לחומר שכבר יושב טוב"),
    ("normal", "רגיל", 0.90, "האיזון המומלץ"),
    ("exam", "לקראת מבחן", 0.95, "יותר חזרות, זכירה חזקה יותר"),
]
SIM_DAYS = 60


def goal_key(retention: float) -> str:
    return next((k for k, _n, r, _d in GOALS if abs(retention - r) < 0.004), "custom")


def goal_name(retention: float) -> str:
    return next((n for _k, n, r, _d in GOALS if abs(retention - r) < 0.004), f"מותאם ({round(retention * 100)}%)")


def deck_goal(did: int) -> float:
    if not is_normal(did):
        return 0.9
    try:
        return presets.current_config(did).desired_retention or 0.9
    except Exception:
        log_error("deck goal")
        return 0.9


# ---------------------------------------------------------------- the simulator


def deck_inputs(did: int, whole: bool = False) -> dict | None:
    """Everything the simulator needs about a deck (read on the main thread).
    whole: the deck's settings, but all the questions of the collection."""
    if not is_normal(did):
        return None
    col = _mw().col
    data = presets.configs_for(did)
    conf = presets.current_of(data).config.config
    search = "deck:*" if whole else deck_search(col.decks.name(did))
    return dict(
        search=search,
        size=len(col.find_cards(search)),
        params=list(conf.fsrs_params_6) or list(conf.fsrs_params_5) or [],
        new_limit=conf.new_per_day,
        review_limit=conf.reviews_per_day,
        max_interval=conf.maximum_review_interval or 36500,
        easy=list(conf.easy_days_percentages) or [1.0] * 7,
        historical=conf.historical_retention or 0.9,
        learn_steps=len(conf.learn_steps),
        relearn_steps=len(conf.relearn_steps),
        ignore_limit=data.new_cards_ignore_review_limit,
    )


def simulate(col: Any, inp: dict | None, retention: float) -> dict | None:
    """{reviews, minutes, known, size} on an average day of the next two months.
    Only reads, so it can run in the background."""
    if not inp or not inp["size"]:
        return None
    from anki.scheduler_pb2 import SimulateFsrsReviewRequest

    req = SimulateFsrsReviewRequest(
        # deck_size = *extra* imagined new questions; the deck's own come from the search.
        params=inp["params"], desired_retention=retention, deck_size=0, days_to_simulate=SIM_DAYS,
        new_limit=inp["new_limit"], review_limit=inp["review_limit"], max_interval=inp["max_interval"],
        search=inp["search"], new_cards_ignore_review_limit=inp["ignore_limit"],
        easy_days_percentages=inp["easy"], historical_retention=inp["historical"],
        learning_step_count=inp["learn_steps"], relearning_step_count=inp["relearn_steps"],
    )
    resp = col._backend.simulate_fsrs_review(req)
    days = max(1, len(resp.daily_review_count))
    return dict(
        reviews=round(sum(resp.daily_review_count) / days),
        minutes=round(sum(resp.daily_time_cost) / days / 60),
        known=round(resp.accumulated_knowledge_acquisition[-1]) if resp.accumulated_knowledge_acquisition else 0,
        size=inp["size"],
    )


def price_text(p: dict | None) -> str:
    if not p:
        return "אין שאלות בחפיסה"
    n, m = p["reviews"], p["minutes"]
    reviews = "כמעט בלי חזרות" if n < 1 else ("כחזרה אחת" if n == 1 else f"כ-{n} חזרות")
    minutes = "פחות מדקה" if m < 1 else ("כדקה" if m == 1 else f"{m} דק׳")
    return f"{reviews} · {minutes} ביום"


# ---------------------------------------------------------------- the picker


class GoalPicker(QWidget):
    """Three goals and "מותאם", each with its price for the deck. value() is the
    retention (0.70–0.99)."""

    changed = pyqtSignal(float)

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.did: int | None = None
        self._inp: dict | None = None
        self._last: dict[str, dict | None] = {}
        self._prices: dict[str, QLabel] = {}
        self._radios: dict[str, QRadioButton] = {}
        grid = QGridLayout(self)
        grid.setContentsMargins(0, 0, 0, 0)
        grid.setHorizontalSpacing(14)
        grid.setVerticalSpacing(4)
        for row, (key, name, r, desc) in enumerate(GOALS):
            rb = QRadioButton(f"{name}  ({round(r * 100)}%)")
            rb.setToolTip(desc)
            self._radios[key] = rb
            grid.addWidget(rb, row, 0)
            grid.addWidget(note(desc), row, 1)
            self._prices[key] = note("")
            grid.addWidget(self._prices[key], row, 2)
        row = len(GOALS)
        self._radios["custom"] = QRadioButton("מותאם:")
        grid.addWidget(self._radios["custom"], row, 0)
        self.custom = QSpinBox()
        self.custom.setRange(70, 99)
        self.custom.setSuffix("%")
        self.custom.setValue(90)
        self.custom.setMaximumWidth(90)
        grid.addWidget(self.custom, row, 1, Qt.AlignmentFlag.AlignLeading)
        self._prices["custom"] = note("")
        grid.addWidget(self._prices["custom"], row, 2)
        grid.setColumnStretch(2, 1)
        self.summary = note("")
        grid.addWidget(self.summary, row + 1, 0, 1, 3)
        for key, rb in self._radios.items():
            qconnect(rb.toggled, lambda on, k=key: on and self._picked(k))
        self._debounce = QTimer(self)
        self._debounce.setSingleShot(True)
        qconnect(self._debounce.timeout, self._price_custom)
        qconnect(self.custom.valueChanged, self._custom_changed)

    def value(self) -> float:
        key = next((k for k, rb in self._radios.items() if rb.isChecked()), "normal")
        if key == "custom":
            return self.custom.value() / 100
        return next(r for k, _n, r, _d in GOALS if k == key)

    def setValue(self, retention: float) -> None:
        key = goal_key(retention)
        if key == "custom":
            self.custom.blockSignals(True)
            self.custom.setValue(int(round(retention * 100)))
            self.custom.blockSignals(False)
        self._radios[key].setChecked(True)
        self.custom.setEnabled(key == "custom")
        self._update_summary()

    def _picked(self, key: str) -> None:
        self.custom.setEnabled(key == "custom")
        self._update_summary()
        self.changed.emit(self.value())

    def _custom_changed(self, *_: Any) -> None:
        if not self._radios["custom"].isChecked():
            self._radios["custom"].setChecked(True)
        self._debounce.start(350)
        self._update_summary()
        self.changed.emit(self.value())

    def set_deck(self, did: int | None, whole: bool = False) -> None:
        """Work out the prices for this deck, in the background."""
        self.did = did
        self._last = {}
        for p in self._prices.values():
            p.setText("מחשב…")
        self.summary.setText("")
        try:
            self._inp = deck_inputs(did, whole) if did else None
        except Exception:
            log_error("memory inputs")
            self._inp = None
        inp = self._inp
        goals = [(k, r) for k, _n, r, _d in GOALS] + [("custom", self.custom.value() / 100)]

        def done(res: dict) -> None:
            if self.did != did:
                return
            self._last = res
            for k, p in res.items():
                self._prices[k].setText(price_text(p))
            self._update_summary()

        def failed(exc: Exception) -> None:
            try:
                raise exc
            except Exception:
                log_error("memory simulate")
            for p in self._prices.values():
                p.setText("")

        QueryOp(parent=self.window(), op=lambda col: {k: simulate(col, inp, r) for k, r in goals},
                success=done).failure(failed).run_in_background()

    def _price_custom(self) -> None:
        inp, r, did = self._inp, self.custom.value() / 100, self.did

        def done(res: dict | None) -> None:
            if self.did == did:
                self._last["custom"] = res
                self._prices["custom"].setText(price_text(res))
                self._update_summary()

        QueryOp(parent=self.window(), op=lambda col: simulate(col, inp, r), success=done) \
            .failure(lambda _e: None).run_in_background()

    def _update_summary(self) -> None:
        key = next((k for k, rb in self._radios.items() if rb.isChecked()), None)
        p = self._last.get(key) if key else None
        if p and p.get("size"):
            known = min(p["known"], p["size"])
            where = "באוסף" if self._inp and self._inp.get("search") == "deck:*" else "שבחפיסה"
            self.summary.setText(f"בחירה זו: בעוד חודשיים תזכרו בערך {known} מתוך {p['size']} השאלות {where}. "
                                 "(הערכה של הסימולטור של אנקי, לפי מגבלות החפיסה ביום.)")
        else:
            self.summary.setText("")


# ---------------------------------------------------------------- shared presets


class ScopeBox(QGroupBox):
    """"These settings are shared": change for this deck only (a preset of its own)
    or for all. chosen() is False until one is picked; own() → this deck only."""

    def __init__(self, did: int, on_change: Any) -> None:
        self.shared = presets.sharing_decks(did)
        super().__init__("ההגדרות של החפיסה הזו משותפות")
        lay = QVBoxLayout(self)
        names = ", ".join(pretty(n) for _i, n in self.shared[:6])
        more = f" ועוד {len(self.shared) - 6}" if len(self.shared) > 6 else ""
        lay.addWidget(note(f"אותה קבוצת הגדרות משמשת גם את: {names}{more}."))
        self.this = QRadioButton("לשנות רק לחפיסה הזו (תקבל קבוצת הגדרות משלה)")
        self.all = QRadioButton(f"לשנות לכל {len(self.shared) + 1} החפיסות")
        for rb in (self.this, self.all):
            lay.addWidget(rb)
            qconnect(rb.toggled, lambda _on: on_change())
        self.setVisible(bool(self.shared))

    def chosen(self) -> bool:
        return not self.shared or self.this.isChecked() or self.all.isChecked()

    def own(self) -> bool:
        return bool(self.shared) and self.this.isChecked()


def own_preset_name(did: int) -> str:
    try:
        base = presets.current_of(presets.configs_for(did)).config.name
    except Exception:
        base = "הגדרות"
    return f"{base} – {leaf(_mw().col.decks.name(did))}"


# ---------------------------------------------------------------- the window


class MemoryDialog(QDialog):
    def __init__(self, parent: QWidget, did: int) -> None:
        super().__init__(parent)
        self.did = did
        style_dialog(self, "זכירה", min_width=660)
        lay = QVBoxLayout(self)
        lay.addWidget(title(f"🧠 כמה טוב לזכור את \"{pretty(_mw().col.decks.name(did))}\"?"))
        lay.addWidget(note("כל שאלה תחזור בדיוק כשהסיכוי שתזכרו אותה יורד לאחוז שבחרתם. "
                           "אחוז גבוה יותר = זכירה חזקה יותר, אבל יותר חזרות ביום. "
                           "המחיר שליד כל אפשרות מחושב על השאלות של החפיסה הזו."))
        if not presets.fsrs_on():
            lay.addWidget(note("⚠ המטרה פועלת רק עם אלגוריתם FSRS, וכרגע מופעל SM-2. "
                               "אפשר להחליף בחלון \"התזמון שלי\" (ההחלפה חלה על כל האוסף)."))
        self.picker = GoalPicker(self)
        self.picker.setValue(deck_goal(did))
        lay.addWidget(self.picker)
        self.scope = ScopeBox(did, self._enable_save)
        lay.addWidget(self.scope)
        self.ok = button("שמירה", self.save, primary=True)
        lay.addLayout(buttons_row(button("ביטול", self.reject), self.ok))
        self._enable_save()
        self.picker.set_deck(did)

    def _enable_save(self) -> None:
        self.ok.setEnabled(self.scope.chosen())
        self.ok.setToolTip("" if self.scope.chosen() else "בחרו קודם למי לשנות")

    def save(self) -> None:
        from aqt.utils import tooltip

        from ..core import events

        r = round(self.picker.value(), 2)

        def change(conf: Any) -> None:
            conf.desired_retention = r

        def done(_: Any) -> None:
            tooltip(f"המטרה נשמרה: {goal_name(r)}", parent=_mw())
            events.emit("schedule_changed")

        presets.update(_mw(), self.did, change, own_preset=self.scope.own(),
                       own_name=own_preset_name(self.did), on_done=done)
        self.accept()


def memory_line(did: int) -> str:
    """For the deck page: "🧠 רגיל (90%)" – only with FSRS, and not for filtered decks."""
    if not presets.fsrs_on() or not is_normal(did):
        return ""
    r = deck_goal(did)
    name = goal_name(r)
    return f"🧠 {name}" + ("" if name.startswith("מותאם") else f" ({round(r * 100)}%)")


def open_memory(parent: Any = None, did: int | None = None) -> Any:
    from aqt.utils import showInfo

    from ..core.dates_ui import pick_deck

    parent = parent or _mw()
    did = did or pick_deck(parent, "זכירה – לאיזו חפיסה?")
    if not did:
        return None
    if not is_normal(did):
        showInfo("זו חפיסה מסוננת (לימוד מותאם). את מטרת הזכירה קובעים בחפיסות שמהן השאלות הגיעו.", parent=parent)
        return None
    d = MemoryDialog(parent, did)
    d.show()
    return d
