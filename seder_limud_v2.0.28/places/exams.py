"""An exam on a range in a book: "יו״ד סימנים פ״ז–צ״ב on <date>".

Works like the deck exam of schedule/examdate.py (same rules, same study days):
every question in the range that would come back only on or after the exam is
brought forward and spread over the study days left; a question answered in the
run-up whose next review falls after the exam comes back once more in the last
days before it. Only due dates move ("set due date" without "!").

A range is between two groups (siman / daf / chapter) of the book, in the tree's
order. Kept in the collection (so it syncs); removes itself after the exam day.
"""

from __future__ import annotations

from ..core import undo  # one undo step that never fails the action (core/undo.py)

import datetime as dt
import random
import time
from typing import Any

from ..core import events
from ..core.errors import log_error
from ..schedule import examdate as E
from . import tags
from .store import library, place_rows
from ..core.qt import mw as _mw

KEY = "sederLimudPlaceExams"

_cache: dict[str, Any] = {}  # {"day": iso, "map": {card id: exam date}}


# ---------------------------------------------------------------- pure-ish (library + rows)


def book_groups(book: str, rows: list[tuple[int, str]]) -> list[tuple[str, str, int]]:
    """[(group key, name, questions)] of a book in the tree's order – only groups with questions."""
    lib = library()
    found: dict[str, list] = {}
    for _cid, t in rows:
        for b, k in tags.places_of((t or "").split()):
            if b != book:
                continue
            g, name = lib.group_of(book, k)
            d = lib.describe(book, k)
            ent = found.setdefault(g, [name, 0, d[1] if d else (999,)])
            ent[1] += 1
    items = sorted(found.items(), key=lambda kv: (kv[1][2], kv[0]))
    return [(g, v[0], v[1]) for g, v in items]


def books_with_questions(rows: list[tuple[int, str]]) -> list[tuple[str, str, int]]:
    """[(book id, display name, questions)] in the library's order."""
    from .library import book_display

    lib = library()
    count: dict[str, int] = {}
    for _cid, t in rows:
        for b in {b for b, _k in tags.places_of((t or "").split())}:
            count[b] = count.get(b, 0) + 1
    return [(b["id"], book_display(b)[1], count[b["id"]]) for b in lib.index if b["id"] in count]


def cids_in_range(book: str, gfrom: str, gto: str, rows: list[tuple[int, str]]) -> list[int]:
    lib = library()
    order = [g for g, _n, _c in book_groups(book, rows)]
    if gfrom not in order or gto not in order:
        return []
    a, b = sorted((order.index(gfrom), order.index(gto)))
    keep = set(order[a:b + 1])
    out = []
    for cid, t in rows:
        if any(bk == book and lib.group_of(book, k)[0] in keep for bk, k in tags.places_of((t or "").split())):
            out.append(cid)
    return out


def range_label(book: str, from_name: str, to_name: str) -> str:
    from .library import book_display

    b = library().books.get(book, {})
    name = book_display(b)[1] if b else book
    return f"{name} {from_name}" + (f" – {to_name}" if to_name != from_name else "")


# ---------------------------------------------------------------- data


def exams() -> list[dict]:
    try:
        return [e for e in (_mw().col.get_config(KEY, []) or []) if isinstance(e, dict) and e.get("book")]
    except Exception:
        return []


def _save(items: list[dict]) -> None:
    _mw().col.set_config(KEY, items)
    _cache.clear()


def exam_cids(e: dict, rows: list[tuple[int, str]] | None = None) -> list[int]:
    return cids_in_range(e["book"], e["from"], e["to"], rows if rows is not None else place_rows())


def _late(cids: list[int], date: dt.date) -> list[tuple[int, int]]:
    """(card id, due) of review cards due on or after the exam, soonest first."""
    if not cids:
        return []
    col = _mw().col
    left = E.days_left(date)
    ids = ",".join(str(int(c)) for c in cids)
    return col.db.all(f"select id, due from cards where id in ({ids}) and queue = 2 and odid = 0 "
                      f"and due >= ? order by due, id", col.sched.today + left)


def spread(e: dict, rows: list[tuple[int, str]] | None = None) -> int:
    date = dt.date.fromisoformat(e["date"])
    late = _late(exam_cids(e, rows), date)
    days = E.study_offsets(date)
    if not late or not days:
        return 0
    col = _mw().col
    pos = col.add_custom_undo_entry("מבחן על טווח בספר")
    for off, ids in E.plan_spread(late, days).items():
        col.sched.set_due_date(ids, str(off))
    undo.finish(col, pos)
    return len(late)


def create(book: str, gfrom: str, gto: str, date: dt.date, label: str) -> tuple[int, int]:
    """Returns (questions in the range, how many were brought forward)."""
    e = {"id": int(time.time() * 1000), "book": book, "from": gfrom, "to": gto, "date": date.isoformat(),
         "label": label}
    rows = place_rows()
    n = len(exam_cids(e, rows))
    _save(exams() + [e])
    moved = spread(e, rows)
    events.emit("schedule_changed")
    return n, moved


def delete(eid: int) -> None:
    _save([e for e in exams() if e.get("id") != eid])
    events.emit("schedule_changed")


def _date_map() -> dict[int, dt.date]:
    """{card id: the nearest exam it belongs to} – kept for the day."""
    today = E._today().isoformat()
    if _cache.get("day") != today:
        _cache.clear()
        m: dict[int, dt.date] = {}
        rows = None
        for e in exams():
            date = dt.date.fromisoformat(e["date"])
            if E.days_left(date) < 2:
                continue
            rows = rows if rows is not None else place_rows()
            for c in exam_cids(e, rows):
                if c not in m or date < m[c]:
                    m[c] = date
        _cache.update(day=today, map=m)
    return _cache["map"]


def on_answer(_reviewer: Any, card: Any, _ease: int) -> None:
    if not exams():
        return
    date = _date_map().get(card.id)
    if not date:
        return
    col = _mw().col
    c = col.get_card(card.id)
    if c.queue != 2:
        return
    left = E.days_left(date)
    if c.due - col.sched.today <= left - 1:
        return
    days = [d for d in E.study_offsets(date, start=max(1, left - E.LAST_DAYS)) if d >= 1] or [max(1, left - 1)]
    col.sched.set_due_date([c.id], str(random.choice(days)))


def daily() -> None:
    """On opening: drop past exams, and bring forward questions that became late."""
    items = exams()
    if not items:
        return
    live = [e for e in items if E.days_left(dt.date.fromisoformat(e["date"])) >= 0]
    if len(live) != len(items):
        _save(live)
    rows = place_rows() if live else []
    for e in live:
        try:
            spread(e, rows)
        except Exception:
            log_error("place exam spread")


def exam_lines() -> list[str]:
    """For the home screen: "📅 שו״ע יורה דעה סימן פ״ז – סימן צ״ב: כ״ח כסלו (עוד 12 ימים)"."""
    from ..schedule.hebcal import hebrew_text

    out = []
    for e in sorted(exams(), key=lambda x: x["date"]):
        date = dt.date.fromisoformat(e["date"])
        left = E.days_left(date)
        when = "היום" if left == 0 else ("מחר" if left == 1 else f"עוד {left} ימים")
        out.append(f"📅 {e['label']}: {hebrew_text(date, with_year=False)} ({when})")
    return out


def invalidate(*_a: Any) -> None:
    _cache.clear()
