"""Study days and days off: the weekly study days, Yom Tov and vacations.

OffDays is a plain object built from the settings (testable without Anki);
current() returns the one for the current settings, rebuilt when they change.

Vacations are kept as {"start", "end", "yearly", "name"} (ISO dates). A yearly
one is remembered by its Hebrew dates and comes back every year on the same days.
The older form [start, end] is still read.
"""

from __future__ import annotations

import datetime as dt
from typing import Any, Iterable

from ..core import hebcal as H

DAY_NAMES = ["ראשון", "שני", "שלישי", "רביעי", "חמישי", "שישי", "שבת"]
DAY_PY = [6, 0, 1, 2, 3, 4, 5]  # python weekday() of each name above (Monday = 0)
DEFAULT_DAYS = [0, 1, 2, 3, 4, 6]  # all but Shabbat


def parse_vacation(raw: Any) -> dict | None:
    try:
        if isinstance(raw, dict):
            a, b = dt.date.fromisoformat(raw["start"]), dt.date.fromisoformat(raw["end"])
            return dict(start=a, end=b, yearly=bool(raw.get("yearly")), name=str(raw.get("name") or ""))
        a, b = dt.date.fromisoformat(raw[0]), dt.date.fromisoformat(raw[1])
        return dict(start=a, end=b, yearly=False, name="")
    except Exception:
        return None


def vacation_to_cfg(v: dict) -> dict:
    return dict(start=v["start"].isoformat(), end=v["end"].isoformat(), yearly=bool(v["yearly"]), name=v["name"])


def occurrences(v: dict, around: dt.date) -> list[tuple[dt.date, dt.date]]:
    """The general-calendar ranges of a vacation. A yearly one: last year, this year
    and the next two, by the Hebrew calendar."""
    if not v["yearly"]:
        return [(v["start"], v["end"])]
    y0, m0, d0 = H.from_date(v["start"])
    y1, m1, d1 = H.from_date(v["end"])
    span = y1 - y0  # 0, or 1 when it crosses Rosh Hashana
    cur = H.from_date(around)[0]
    out = []
    for y in range(cur - 1, cur + 3):
        a = H.to_date(*H.project(y0, m0, d0, y))
        b = H.to_date(*H.project(y1, m1, d1, y + span))
        if b < a:
            b = H.to_date(*H.project(y1, m1, d1, y + span + 1))
        out.append((a, b))
    return out


class OffDays:
    def __init__(self, study_days: Iterable[int], skip_yomtov: bool, diaspora: bool,
                 vacations: Iterable[Any], today: dt.date) -> None:
        days = {int(x) for x in study_days if 0 <= int(x) <= 6}
        self.study_days = days or set(DEFAULT_DAYS)
        self.skip_yomtov = bool(skip_yomtov)
        self.diaspora = bool(diaspora)
        self.vacation_list = [v for v in (parse_vacation(x) for x in vacations) if v]
        # (start, end, vacation) for every occurrence
        self.ranges = [(a, b, v) for v in self.vacation_list for a, b in occurrences(v, today)]
        self._memo: dict[dt.date, str] = {}

    def reason(self, date: dt.date) -> str:
        """Why the date is a day off ("" = a study day)."""
        hit = self._memo.get(date)
        if hit is None:
            hit = self._reason(date)
            self._memo[date] = hit
        return hit

    def _reason(self, date: dt.date) -> str:
        if self.skip_yomtov:
            yt = H.yom_tov(date, self.diaspora)
            if yt:
                return yt[1]
        if date.weekday() not in self.study_days:
            return "שבת" if date.weekday() == 5 else "יום ללא לימוד"
        for a, b, v in self.ranges:
            if a <= date <= b:
                return v["name"] or "חופשה"
        return ""

    def is_off(self, date: dt.date) -> bool:
        return bool(self.reason(date))

    def easy_days(self) -> list[float]:
        """For Anki's Easy Days (a list starting on Monday): 0 = keep reviews off this day."""
        return [1.0 if wd in self.study_days else 0.0 for wd in range(7)]

    def study_offsets(self, today: dt.date, first: int, last: int) -> list[int]:
        """Day offsets first … last (inclusive) that are study days."""
        return [o for o in range(first, last + 1) if not self.is_off(today + dt.timedelta(days=o))]


# ---------------------------------------------------------------- the current settings

_current: OffDays | None = None
_built_for: dt.date | None = None


def current() -> OffDays:
    global _current, _built_for
    from ..core.config import cfg
    from ..core.day import today

    t = today()
    if _current is None or _built_for != t:
        _current = OffDays(cfg("study_days") or DEFAULT_DAYS, cfg("skip_yomtov"), cfg("diaspora"),
                           cfg("vacations") or [], t)
        _built_for = t
    return _current


def reset() -> None:
    """Forget the cached settings (called when they change)."""
    global _current
    _current = None


def is_off_day(date: dt.date) -> bool:
    return current().is_off(date)


