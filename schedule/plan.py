"""A study plan by a target date (from 1.x): "finish the new questions of this deck by …".

The add-on works out how many new questions a day that takes – counting only study days (no
Shabbat, Yom Tov or vacations) – and sets the deck's "new cards a day" in Anki's own options, again
each day at start-up. If the deck shares its options preset with other decks, it gets one of its
own first, so the plan changes only this deck. The plans are kept in the collection (they sync),
under the same key as 1.x.
"""

from __future__ import annotations

import datetime as dt
import math
from typing import Any

from ..core.errors import log_error
from ..core.qt import mw as _mw

PLANS_KEY = "sederLimudPlans"


def plans() -> dict:
    try:
        return dict(_mw().col.get_config(PLANS_KEY, {}) or {})
    except Exception:
        return {}


def _save(p: dict) -> None:
    _mw().col.set_config(PLANS_KEY, p)


def _today() -> dt.date:
    from ..core.day import today

    return today()


def study_days_until(target: dt.date, start: dt.date | None = None, off: Any = None) -> int:
    """Study days from today (or start) to the target date, both included. off: the days off
    (offdays.OffDays; the current settings when not given)."""
    if off is None:
        from .offdays import current

        off = current()
    d = start or _today()
    n = 0
    while d <= target and n < 3650:
        if not off.is_off(d):
            n += 1
        d += dt.timedelta(days=1)
    return n


def new_left(did: int) -> int:
    col = _mw().col
    dids = ",".join(map(str, col.decks.deck_and_child_ids(did)))
    return int(col.db.scalar(
        f"select count() from cards where (case when odid != 0 then odid else did end) in ({dids}) "
        f"and type = 0 and queue >= 0") or 0)


def needed_per_day(left: int, days: int) -> int:
    """New questions a day to learn `left` of them in `days` study days (pure)."""
    if left <= 0:
        return 0
    return math.ceil(left / days) if days > 0 else left


def target_of(did: int) -> dt.date | None:
    raw = plans().get(str(did))
    try:
        return dt.date.fromisoformat(raw) if raw else None
    except (TypeError, ValueError):
        return None


def per_day_for(did: int, target: dt.date) -> tuple[int, int, int]:
    """(new a day, new questions left, study days left)"""
    left = new_left(did)
    days = study_days_until(target)
    return needed_per_day(left, days), left, days


def apply_plan(did: int, background: bool = True, on_done: Any = None) -> int | None:
    target = target_of(did)
    if target is None or target < _today():
        return None
    per, _left, _days = per_day_for(did, target)
    per = max(1, per) if _left else 0
    from . import presets

    if presets.current_config(did).new_per_day == per:
        if on_done:
            on_done(None)
        return per
    shared = bool(presets.sharing_decks(did))
    name = "תוכנית – " + _mw().col.decks.name(did).split("::")[-1]

    def change(conf: Any) -> None:
        conf.new_per_day = per

    presets.update(_mw(), did, change, own_preset=shared, own_name=name, background=background, on_done=on_done)
    return per


def daily() -> None:
    """At start-up: keep every plan's new-a-day right (and drop plans whose date passed)."""
    p = plans()
    changed = False
    for did, raw in list(p.items()):
        try:
            if not _mw().col.decks.name_if_exists(int(did)):
                p.pop(did)
                changed = True
                continue
            if dt.date.fromisoformat(raw) < _today():
                p.pop(did)
                changed = True
                continue
            apply_plan(int(did), background=False)
        except Exception:
            log_error("study plan")
    if changed:
        _save(p)


def plan_line(did: int) -> str:
    target = target_of(did)
    if target is None:
        return ""
    from ..core.hebcal import hebrew_text

    per, left, days = per_day_for(did, target)
    when = hebrew_text(target)
    if not left:
        return f"יעד: {when} · כל השאלות החדשות כבר נלמדו"
    return f"יעד: {when} · עוד {days} ימי לימוד · {per} חדשות ביום"


def open_plan(parent: Any = None, did: int | None = None) -> None:
    from aqt.utils import tooltip

    from ..core.dates_ui import DateGoalDialog, pick_deck

    mw = _mw()
    if did is None:
        did = pick_deck(parent or mw, "לאיזו חפיסה תוכנית לפי יעד?")
        if did is None:
            return
    name = mw.col.decks.name(did).replace("::", " › ")
    cur = target_of(did)

    class PlanDialog(DateGoalDialog):
        def update(self, *_a: Any) -> None:
            per, left, days = per_day_for(did, self.date.date())
            if not left:
                self.result.setText("אין שאלות חדשות בחפיסה – הכול כבר נלמד.")
            elif not days:
                self.result.setText("התאריך כבר עבר – בחרו תאריך מאוחר יותר.")
            else:
                self.result.setText(f"{left} שאלות חדשות ב-{days} ימי לימוד ← {per} שאלות חדשות ביום")

        def save(self) -> None:
            p = plans()
            p[str(did)] = self.date.date().isoformat()
            _save(p)
            self.accept()

            def done(_out: Any) -> None:
                from ..core import events

                events.emit("schedule_changed")

            per = apply_plan(did, on_done=done)
            tooltip(f"התוכנית נשמרה – {per or 0} שאלות חדשות ביום. מתעדכן כל יום.", parent=mw)

        def remove(self) -> None:
            p = plans()
            p.pop(str(did), None)
            _save(p)
            self.accept()
            tooltip("התוכנית בוטלה (מספר החדשות ביום נשאר כפי שהוא)", parent=mw)
            from ..core import events

            events.emit("schedule_changed")

    start = cur or (_today() + dt.timedelta(days=60))
    dlg = PlanDialog(
        parent or mw, title="תוכנית לימוד לפי יעד", date_label="תאריך יעד:", start=start, existing=cur is not None,
        remove_text="ביטול התוכנית", save_text="שמירת התוכנית",
        explanation=f"עד מתי לסיים ללמוד את כל השאלות החדשות ב\"{name}\"?\n"
                    "התוסף יחשב כמה שאלות חדשות ביום צריך – לפי ימי הלימוד שלכם, בלי שבתות, ימים טובים וחופשות – "
                    "ויעדכן את זה כל יום. אם קבוצת ההגדרות של החפיסה משותפת לחפיסות אחרות, החפיסה תקבל קבוצה משלה.")
    dlg.exec()
