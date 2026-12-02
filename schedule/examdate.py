"""An exam on a date, for a deck.

"I have a test on this deck on <date>": every question of the deck that would come
back only on or after the exam is brought forward and spread over the study days
that are left (no Shabbat, Yom Tov or vacation). A question answered in those days
whose next review would fall after the exam comes back once more in the last days
before it.

Only due dates move (set due date without "!"), so FSRS / SM-2 go on as usual. New
questions are not touched. The plan is kept in the collection (so it syncs) under
the key "סדר לימוד" 1.x used, and removes itself after the exam day.
"""

from __future__ import annotations

from ..core import undo  # one undo step that never fails the action (core/undo.py)

import datetime as dt
import random
from typing import Any

from ..core.decks import deck_search, pretty
from ..core.errors import log_error
from ..core.qt import mw as _mw

KEY = "sederLimudExamDates"
LAST_DAYS = 3  # a question answered during the run-up comes back in the last N days


def _today() -> dt.date:
    from ..core.day import today

    return today()


# ---------------------------------------------------------------- data


def exams() -> dict[str, str]:
    """{deck id: ISO date}."""
    try:
        return dict(_mw().col.get_config(KEY, {}) or {})
    except Exception:
        return {}


def _save(d: dict[str, str]) -> None:
    _mw().col.set_config(KEY, d)


def exam_date(did: int) -> dt.date | None:
    v = exams().get(str(did))
    try:
        return dt.date.fromisoformat(v) if v else None
    except Exception:
        return None


def set_exam(did: int, date: dt.date | None) -> None:
    ex = exams()
    if date is None:
        ex.pop(str(did), None)
    else:
        ex[str(did)] = date.isoformat()
    _save(ex)


def days_left(date: dt.date) -> int:
    return (date - _today()).days


def study_offsets(date: dt.date, start: int = 0) -> list[int]:
    """Offsets from today (start … the day before the exam) that are study days.
    If none is a study day, the latest possible day."""
    from .offdays import current

    last = days_left(date) - 1
    out = current().study_offsets(_today(), max(0, start), last)
    if not out and last >= 0:
        out = [max(0, min(start, last))]
    return out


def late_cards(did: int, date: dt.date) -> list[int]:
    """Review questions of the deck (and its sub-decks) that would come back only on
    or after the exam day."""
    left = days_left(date)
    name = _mw().col.decks.name_if_exists(did)
    if left < 1 or not name:
        return []
    return list(_mw().col.find_cards(
        f"{deck_search(name)} is:review -is:suspended -is:buried -is:learn prop:due>{left - 1}"))


def plan_spread(rows: list[tuple[int, int]], days: list[int]) -> dict[int, list[int]]:
    """Pure: rows (card id, due) sorted by due → {offset: ids}, evenly over the days,
    the ones that were due soonest first."""
    groups: dict[int, list[int]] = {}
    for i, (cid, _due) in enumerate(rows):
        groups.setdefault(days[i * len(days) // len(rows)], []).append(cid)
    return groups


def spread(did: int, date: dt.date) -> int:
    """Bring every late question forward over the study days left. Returns how many moved."""
    col = _mw().col
    cids = late_cards(did, date)
    days = study_offsets(date)
    if not cids or not days:
        return 0
    rows = col.db.all(f"select id, due from cards where id in ({','.join(map(str, cids))}) order by due, id")
    pos = col.add_custom_undo_entry("מבחן בתאריך")
    for off, ids in plan_spread(rows, days).items():
        col.sched.set_due_date(ids, str(off))
    undo.finish(col, pos)
    return len(cids)


def _deck_and_parents(did: int) -> set[int]:
    out = {did}
    try:
        for p in _mw().col.decks.parents(did):
            out.add(p["id"])
    except Exception:
        log_error("exam parents")
    return out


def on_answer(_reviewer: Any, card: Any, _ease: int) -> None:
    """After an answer: if the question belongs to a deck with an exam coming up
    and its next review is after the exam, bring it to the last days before it."""
    ex = exams()
    if not ex:
        return
    col = _mw().col
    c = col.get_card(card.id)
    if c.queue != 2:
        return  # still learning – checked again at its next answer
    mine_decks = _deck_and_parents(c.odid or c.did)
    dates = [exam_date(int(d)) for d in ex if int(d) in mine_decks]
    dates = [d for d in dates if d and days_left(d) >= 2]
    if not dates:
        return
    date = min(dates)
    left = days_left(date)
    if c.due - col.sched.today <= left - 1:
        return
    days = [d for d in study_offsets(date, start=max(1, left - LAST_DAYS)) if d >= 1] or [max(1, left - 1)]
    col.sched.set_due_date([c.id], str(random.choice(days)))


def daily() -> None:
    """On opening: drop past exams (and exams of deleted decks), and bring forward
    questions that became late since yesterday (new ones, changes from the phone…)."""
    ex = exams()
    if not ex:
        return
    col = _mw().col
    changed = False
    for did, iso in list(ex.items()):
        try:
            date = dt.date.fromisoformat(iso)
        except Exception:
            date = None
        if date is None or days_left(date) < 0 or not col.decks.name_if_exists(int(did)):
            ex.pop(did)
            changed = True
            continue
        try:
            spread(int(did), date)
        except Exception:
            log_error("exam date spread")
    if changed:
        _save(ex)


def exam_line(did: int) -> str:
    """For the deck page: "📅 מבחן: כ״ח כסלו (עוד 12 ימים)"."""
    date = exam_date(did)
    if not date:
        return ""
    from ..core.hebcal import hebrew_text

    left = days_left(date)
    when = "היום" if left == 0 else ("מחר" if left == 1 else f"עוד {left} ימים")
    return f"📅 מבחן: {hebrew_text(date, with_year=False)} ({when})"


# ---------------------------------------------------------------- the window


def dialog_class() -> Any:
    from ..core.dates_ui import DateGoalDialog

    class ExamDateDialog(DateGoalDialog):
        def __init__(self, parent: Any, did: int) -> None:
            self.did = did
            name = pretty(_mw().col.decks.name(did))
            cur = exam_date(did)
            super().__init__(
                parent, title="מבחן בתאריך", date_label="תאריך המבחן:",
                start=cur or (_today() + dt.timedelta(days=14)),
                existing=bool(cur), remove_text="ביטול המבחן", save_text="שמירה", min_width=500,
                explanation=f"מתי המבחן על \"{name}\"?\n"
                            "כל שאלה שהייתה חוזרת רק אחרי המבחן תוקדם, ותתפזר על ימי הלימוד שנשארו "
                            "(בלי שבתות, חגים וחופשות). שאלה שעונים עליה בימים האלה תחזור שוב בימים האחרונים "
                            "שלפני המבחן. רק מועדי החזרה זזים – האלגוריתם ממשיך כרגיל, ואחרי המבחן התוכנית נמחקת לבד.",
                note="שאלות חדשות שעוד לא נלמדו לא נכנסות לכאן.",
            )

        def update(self, *_: Any) -> None:
            date = self.date.date()
            left = days_left(date)
            self.ok.setEnabled(left >= 1)
            if left < 1:
                self.result.setText("בחרו תאריך מאוחר יותר – לפחות מחר.")
                return
            n = len(late_cards(self.did, date))
            days = len(study_offsets(date))
            if not n:
                self.result.setText(f"עוד {left} ימים. כל השאלות שכבר נלמדו יחזרו ממילא לפני המבחן.")
            else:
                per = -(-n // days) if days else n
                self.result.setText(f"{n} שאלות יוקדמו ל-{days} ימי הלימוד שנשארו – בערך {per} ביום")

        def save(self) -> None:
            from aqt.utils import tooltip

            from ..core import events

            date = self.date.date()
            set_exam(self.did, date)
            moved = spread(self.did, date)
            self.accept()
            tooltip(f"המבחן נשמר – {moved} שאלות הוקדמו" if moved else "המבחן נשמר", parent=_mw())
            events.emit("schedule_changed")

        def remove(self) -> None:
            from aqt.utils import tooltip

            from ..core import events

            set_exam(self.did, None)
            self.accept()
            tooltip("המבחן בוטל (מועדי החזרה שכבר הוקדמו נשארים)", parent=_mw())
            events.emit("schedule_changed")

    return ExamDateDialog


def open_exam_date(parent: Any = None, did: int | None = None) -> Any:
    """The window for a deck; without a deck, first ask which one."""
    from ..core.dates_ui import pick_deck

    parent = parent or _mw()
    did = did or pick_deck(parent, "מבחן בתאריך – על איזו חפיסה?")
    if not did:
        return None
    d = dialog_class()(parent, did)
    d.show()
    return d
