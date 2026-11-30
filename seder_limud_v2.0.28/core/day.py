"""What "today" is, and counting answers by day – the only place that computes them.

Anki's day doesn't start at midnight but at the hour set in its preferences
("next day starts at"), so everything here works from Anki's day cutoff.
The *_at functions are pure (cutoff passed in) so they can be tested without Anki.
"""

from __future__ import annotations

import datetime as dt

DAY = 86400


# ---------------------------------------------------------------- pure


def today_at(cutoff: int) -> dt.date:
    """The study date whose day ends at `cutoff` (seconds). Noon avoids DST edges."""
    return dt.date.fromtimestamp(cutoff - DAY + 12 * 3600)


def bounds_at(cutoff: int, first: dt.date, last: dt.date | None = None) -> tuple[int, int]:
    """Review-log ids (milliseconds) from the start of `first` to the end of `last`."""
    t = today_at(cutoff)
    last = last or first
    start = (cutoff - ((t - first).days + 1) * DAY) * 1000
    end = (cutoff - (t - last).days * DAY) * 1000
    return start, end


# ---------------------------------------------------------------- Anki


def _col():
    from aqt import mw

    return mw.col


def cutoff() -> int:
    return int(_col().sched.day_cutoff)


def today() -> dt.date:
    try:
        return today_at(cutoff())
    except Exception:
        return dt.date.today()


def day_bounds(first: dt.date, last: dt.date | None = None) -> tuple[int, int]:
    return bounds_at(cutoff(), first, last)


def offset_of(date: dt.date) -> int:
    """Days from today (0 = today) – the unit of a review card's `due`."""
    return (date - today()).days


def date_of(offset: int) -> dt.date:
    return today() + dt.timedelta(days=offset)


def reviews_by_day(first: dt.date, last: dt.date) -> dict[dt.date, int]:
    """Answers given on each day. ease > 0: a manual reschedule writes a log row
    with ease 0, and it isn't a review."""
    t = today()
    if first > t:
        return {}
    cut = cutoff()
    start, end = bounds_at(cut, first, min(last, t))
    out: dict[dt.date, int] = {}
    for ago, count in _col().db.all(
        "select (? - id/1000) / 86400 as d, count() from revlog "
        "where id >= ? and id < ? and ease > 0 group by d",
        cut, start, end,
    ):
        out[t - dt.timedelta(days=int(ago))] = int(count)
    return out
