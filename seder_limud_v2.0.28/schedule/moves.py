"""Moving reviews off days off, spreading a backlog, and "as if the day didn't exist".

Only due dates move – with Anki's own "set due date" without "!", so the interval
and the FSRS memory state stay as they are. Each action is one undo step
(עריכה ← בטל). Only review cards move: a card still in learning steps simply
waits for the next study day.

The planning functions (plan_*) are pure, so they can be tested without Anki.
Collection keys are the ones "סדר לימוד" 1.x used, so nothing is lost on upgrade.
"""

from __future__ import annotations

from ..core import undo  # one undo step that never fails the action (core/undo.py)

import datetime as dt
import math
from typing import Any, Callable

from ..core.config import cfg
from ..core.errors import log_error
from ..core.qt import mw as _mw

FREEZE_KEY = "sederLimudFreezeLast"
MOVED_KEY = "sederLimudMovedDay"
REVIEW_SEARCH = "is:review -is:suspended -is:buried"


# ---------------------------------------------------------------- pure planning


def plan_moves(due_offsets: list[int], is_off: Callable[[int], bool], mode: str) -> list[tuple[int, int]]:
    """For each day offset that has reviews and is a day off: (from, to).
    mode "before": the nearest study day before it (not before today), else after.
    mode "after": the next study day."""
    out = []
    for off in sorted(set(due_offsets)):
        if not is_off(off):
            continue
        target = None
        if mode != "after":
            for back in range(1, 15):
                t = off - back
                if t < 0:
                    break
                if not is_off(t):
                    target = t
                    break
        if target is None:
            for fwd in range(1, 30):
                if not is_off(off + fwd):
                    target = off + fwd
                    break
        if target is not None:
            out.append((off, target))
    return out


def plan_spread(rows: list[tuple[int, int, int]], today_num: int, offsets: list[int],
                existing: dict[int, int]) -> tuple[list[tuple[int, list[int]]], int]:
    """Spread overdue reviews over study days. rows: (card id, due, interval).
    The ones most at risk first (days overdue relative to the interval); no day gets
    more than an even share together with what is already due on it.
    Returns ([(offset, [card ids])], the daily target)."""
    if not rows or not offsets:
        return [], 0
    urgent = sorted(rows, key=lambda r: (-((today_num - r[1]) / max(1, r[2] or 1)), r[0]))
    ids = [r[0] for r in urgent]
    target = math.ceil((len(ids) + sum(existing.get(o, 0) for o in offsets)) / len(offsets))
    groups: list[tuple[int, list[int]]] = []
    pos = 0
    for i, o in enumerate(offsets):
        slots = max(0, target - existing.get(o, 0))
        if i == len(offsets) - 1:
            slots = len(ids) - pos
        chunk = ids[pos:pos + slots]
        pos += len(chunk)
        if chunk:
            groups.append((o, chunk))
    return groups, target


def plan_freeze(rows: list[tuple[int, int]], today_num: int, days_off: int) -> dict[int, list[int]]:
    """Every review due from the first passed day off onward moves forward by the
    number of days off. rows: (card id, due). Returns {new offset: [card ids]}."""
    groups: dict[int, list[int]] = {}
    for cid, due in rows:
        groups.setdefault(max(0, due - today_num + days_off), []).append(cid)
    return groups


# ---------------------------------------------------------------- Anki


def _days() -> Any:
    from . import offdays

    return offdays.current()


def _today() -> dt.date:
    from ..core.day import today

    return today()


def _set_due_groups(col: Any, groups: list[tuple[int, list[int]]], label: str) -> Any:
    """Several set_due_date calls as one undo step."""
    pos = col.add_custom_undo_entry(label)
    last = None
    for off, ids in groups:
        if ids:
            last = col.sched.set_due_date(ids, str(off))
    if last is None:
        from anki.collection import OpChanges

        last = OpChanges()
    return undo.finish(col, pos, fallback=last)


def _run(parent: Any, label: str, groups: list[tuple[int, list[int]]], done: Callable[[], None] | None,
         background: bool) -> None:
    from ..core import events

    def finished(_: Any = None) -> None:
        events.emit("schedule_changed")
        if done:
            done()

    if not background:
        _set_due_groups(_mw().col, groups, label)
        finished()
        return
    from aqt.operations import CollectionOp

    CollectionOp(parent, lambda col: _set_due_groups(col, groups, label)).success(finished).run_in_background()


def off_day_moves(horizon: int = 14) -> list[tuple[int, int, list[int]]]:
    """[(from offset, to offset, card ids)] for reviews due on coming days off."""
    col = _mw().col
    days, today = _days(), _today()

    def is_off(o: int) -> bool:
        return days.is_off(today + dt.timedelta(days=o))

    found = {}
    for off in range(0, horizon + 1):
        if is_off(off):
            ids = list(col.find_cards(f"{REVIEW_SEARCH} prop:due={off}"))
            if ids:
                found[off] = ids
    plan = plan_moves(list(found), is_off, cfg("off_day_mode") or "before")
    return [(frm, to, found[frm]) for frm, to in plan]


def apply_moves(parent: Any = None, horizon: int = 14, quiet: bool = False, background: bool = True) -> int:
    """Move reviews off the coming days off. Returns how many will move."""
    from aqt.utils import tooltip

    parent = parent or _mw()
    if cfg("off_day_mode") == "freeze":
        if not quiet:
            tooltip("במצב \"כאילו היום לא קיים\" החזרות מסתדרות לבד אחרי ימי החופש", parent=parent)
        return 0
    moves = off_day_moves(horizon)
    total = sum(len(ids) for _f, _t, ids in moves)
    if not moves:
        if not quiet:
            tooltip("אין חזרות שנופלות על ימי חופש", parent=parent)
        return 0
    groups = [(to, ids) for _f, to, ids in moves]
    word = "הוקדמו" if (cfg("off_day_mode") or "before") == "before" else "נדחו"

    def done() -> None:
        if not quiet:
            tooltip(f"{total} חזרות {word} מימי חופש ליום לימוד סמוך", parent=parent, period=3000)

    _run(parent, "סידור חזרות מימי חופש", groups, done, background)
    return total


def daily_capacity() -> int:
    """How many reviews you usually do on a day you study (last 30 days)."""
    col = _mw().col
    cut = col.sched.day_cutoff
    rows = col.db.all(
        "select (? - id/1000)/86400 as d, count() from revlog where id > ? and type in (1,2) and ease > 0 group by d",
        cut, (cut - 30 * 86400) * 1000,
    )
    days = [n for _d, n in rows if n]
    return max(20, int(sum(days) / len(days))) if days else 50


def backlog() -> list[tuple[int, int, int]]:
    col = _mw().col
    return col.db.all("select id, due, ivl from cards where queue = 2 and odid = 0 and due < ?", col.sched.today)


def spread_backlog_plan(n_days: int) -> tuple[list[tuple[int, list[int]]], int, int]:
    """(groups, daily target, number of study days) for spreading over n_days study days."""
    col = _mw().col
    days, today = _days(), _today()
    offsets: list[int] = []
    off = 0
    while len(offsets) < n_days and off < 180:
        if not days.is_off(today + dt.timedelta(days=off)):
            offsets.append(off)
        off += 1
    existing = {o: col.db.scalar("select count() from cards where queue = 2 and due = ?", col.sched.today + o) or 0
                for o in offsets}
    groups, target = plan_spread(backlog(), col.sched.today, offsets, existing)
    return groups, target, len(offsets)


def spread_backlog(parent: Any = None) -> None:
    """Menu: spread reviews that piled up after a break."""
    from aqt.utils import getText, showInfo, tooltip

    parent = parent or _mw()
    rows = backlog()
    if not rows:
        showInfo("אין חזרות שהצטברו. ישר כוח!", parent=parent, title="פיזור חזרות")
        return
    cap = daily_capacity()
    suggested = max(2, min(30, math.ceil(len(rows) / cap) + 1))
    text, ok = getText(
        f"הצטברו {len(rows)} חזרות.\nבקצב הרגיל שלך (כ-{cap} ביום) מומלץ לפזר אותן על {suggested} ימי לימוד.\n\n"
        "על כמה ימי לימוד לפזר?",
        parent=parent, default=str(suggested), title="פיזור חזרות שהצטברו",
    )
    if not ok:
        return
    try:
        n_days = max(1, min(60, int(text)))
    except ValueError:
        return
    groups, target, n = spread_backlog_plan(n_days)
    moved = sum(len(ids) for _o, ids in groups)

    def done() -> None:
        tooltip(f"{moved} החזרות פוזרו על {n} ימי לימוד – עד כ-{target} ביום, הדחופות קודם",
                parent=parent, period=4000)

    _run(parent, "פיזור חזרות שהצטברו", groups, done, True)


# ---------------------------------------------------------------- "as if it didn't exist"


def reset_freeze_marker() -> None:
    try:
        _mw().col.set_config(FREEZE_KEY, _today().isoformat())
    except Exception:
        log_error("freeze marker")


def freeze_on_open(background: bool = True) -> int:
    """Days off that passed since the last check are taken out of the calendar:
    reviews due from the first of them onward move forward by their number."""
    from aqt.utils import tooltip

    col = _mw().col
    today = _today()
    last = col.get_config(FREEZE_KEY, "")
    try:
        start = dt.date.fromisoformat(last) + dt.timedelta(days=1)
    except Exception:
        reset_freeze_marker()
        return 0
    reset_freeze_marker()
    start = max(start, today - dt.timedelta(days=60))
    days = _days()
    off = [start + dt.timedelta(days=i) for i in range((today - start).days)
           if days.is_off(start + dt.timedelta(days=i))]
    if not off:
        return 0
    k = len(off)
    first = (off[0] - today).days  # negative
    rows = col.db.all("select id, due from cards where queue = 2 and odid = 0 and due >= ?", col.sched.today + first)
    groups = plan_freeze(rows, col.sched.today, k)
    if not groups:
        return 0

    def done() -> None:
        tooltip(f"{k} ימי חופש נחשבו כאילו לא היו – {len(rows)} חזרות זזו {k} ימים קדימה", period=4000)

    _run(_mw(), "ימי חופש – כאילו לא היו", sorted(groups.items()), done, background)
    return len(rows)


def auto_on_open() -> None:
    """Once a day, on opening: handle days off by the chosen mode."""
    if cfg("off_day_mode") == "freeze":
        freeze_on_open()
        return
    if not cfg("auto_move_off_days"):
        return
    col = _mw().col
    today = _today().isoformat()
    if col.get_config(MOVED_KEY, "") == today:
        return
    col.set_config(MOVED_KEY, today)
    apply_moves(_mw(), 10, quiet=True)
