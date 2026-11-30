"""The Hebrew calendar: converting dates, writing them in Hebrew, and Yom Tov.

Standard fixed-day arithmetic (no outside packages); checked day by day against
pyluach for 1990–2060 by the tests. Nothing here depends on Anki.

Months are numbered as in the Torah: 1 = Nisan … 7 = Tishrei … 12 = Adar (Adar I
in a leap year), 13 = Adar II.
"""

from __future__ import annotations

import datetime as dt
from functools import lru_cache

EPOCH = -1373427  # fixed day number of 1 Tishrei, year 1

MONTHS = {1: "ניסן", 2: "אייר", 3: "סיון", 4: "תמוז", 5: "אב", 6: "אלול", 7: "תשרי",
          8: "חשון", 9: "כסלו", 10: "טבת", 11: "שבט", 12: "אדר", 13: "אדר ב׳"}


def is_leap(y: int) -> bool:
    return (7 * y + 1) % 19 < 7


def last_month(y: int) -> int:
    return 13 if is_leap(y) else 12


@lru_cache(maxsize=None)
def _elapsed(y: int) -> int:
    """Days from the epoch to the molad of Tishrei of year y, with the first postponement."""
    months = (235 * y - 234) // 19
    parts = 12084 + 13753 * months
    day = 29 * months + parts // 25920
    return day + 1 if (3 * (day + 1)) % 7 < 3 else day


def _delay(y: int) -> int:
    """The other postponements, so that no year has an impossible length."""
    before, this, after = _elapsed(y - 1), _elapsed(y), _elapsed(y + 1)
    if after - this == 356:
        return 2
    if this - before == 382:
        return 1
    return 0


@lru_cache(maxsize=None)
def new_year(y: int) -> int:
    return EPOCH + _elapsed(y) + _delay(y)


def year_length(y: int) -> int:
    return new_year(y + 1) - new_year(y)


def month_length(m: int, y: int) -> int:
    if m in (2, 4, 6, 10, 13):
        return 29
    if m == 12 and not is_leap(y):
        return 29
    if m == 8 and year_length(y) % 10 != 5:  # Cheshvan is long only in a "full" year (355/385)
        return 29
    if m == 9 and year_length(y) % 10 == 3:  # Kislev is short in a "lacking" year (353/383)
        return 29
    return 30


def to_fixed(y: int, m: int, d: int) -> int:
    day = new_year(y) + d - 1
    if m < 7:  # Nisan … Elul come after the months from Tishrei to the end of the year
        for mm in range(7, last_month(y) + 1):
            day += month_length(mm, y)
        for mm in range(1, m):
            day += month_length(mm, y)
    else:
        for mm in range(7, m):
            day += month_length(mm, y)
    return day


def from_fixed(fixed: int) -> tuple[int, int, int]:
    y = int((fixed - EPOCH) / (35975351 / 98496))  # mean year length → a year at or just before
    while new_year(y + 1) <= fixed:
        y += 1
    m = 7 if fixed < to_fixed(y, 1, 1) else 1
    while fixed > to_fixed(y, m, month_length(m, y)):
        m = m + 1 if m < last_month(y) else 1
    return y, m, fixed - to_fixed(y, m, 1) + 1


def from_date(date: dt.date) -> tuple[int, int, int]:
    return from_fixed(date.toordinal())


def to_date(y: int, m: int, d: int) -> dt.date:
    """A Hebrew date as a general date. Adar II in an ordinary year is Adar; a day
    past the end of the month (ל׳ of a 29-day month) is the month's last day."""
    if m == 13 and not is_leap(y):
        m = 12
    d = max(1, min(d, month_length(m, y)))
    return dt.date.fromordinal(to_fixed(y, m, d))


def months_of_year(y: int) -> list[tuple[int, str]]:
    """The months of a year in their order, Tishrei first."""
    order = [7, 8, 9, 10, 11, 12] + ([13] if is_leap(y) else []) + [1, 2, 3, 4, 5, 6]
    return [(m, month_name(m, y)) for m in order]


def project(y0: int, m: int, d: int, y: int) -> tuple[int, int, int]:
    """The same Hebrew day in year y, for something that repeats every year.
    Adar follows Purim: plain Adar falls on Adar II in a leap year, and Adar I /
    Adar II fall on plain Adar in an ordinary year."""
    if m == 13 and not is_leap(y):
        m = 12
    elif m == 12 and not is_leap(y0) and is_leap(y):
        m = 13
    return y, m, max(1, min(d, month_length(m, y)))


# ---------------------------------------------------------------- text

_ONES = "אבגדהוזחט"
_TENS = "יכלמנסעפצ"
_HUNDREDS = ["", "ק", "ר", "ש", "ת", "תק", "תר", "תש", "תת", "תתק"]
_WEEKDAY_LETTERS = "בגדהוזא"  # python weekday(): Monday=0 … Sunday=6


def gematria(n: int) -> str:
    """A number in Hebrew letters with geresh / gershayim (thousands dropped: תשפ״ז)."""
    n %= 1000
    out = _HUNDREDS[n // 100]
    rest = n % 100
    if rest == 15:
        out += "טו"
    elif rest == 16:
        out += "טז"
    else:
        if rest >= 10:
            out += _TENS[rest // 10 - 1]
        if rest % 10:
            out += _ONES[rest % 10 - 1]
    if len(out) == 1:
        return out + "׳"
    return out[:-1] + "״" + out[-1]


def month_name(m: int, y: int) -> str:
    if m == 12 and is_leap(y):
        return "אדר א׳"
    return MONTHS[m]


def year_text(y: int) -> str:
    return gematria(y)


def weekday_letter(date: dt.date) -> str:
    """א for Sunday … ז for Shabbat."""
    return _WEEKDAY_LETTERS[date.weekday()]


def hebrew_text(date: dt.date | None = None, with_year: bool = True, weekday: bool = False) -> str:
    """ד׳ כסלו תשפ״ז (optionally with "יום ה׳, " or "שבת, " before it)."""
    date = date or dt.date.today()
    y, m, d = from_date(date)
    s = f"{gematria(d)} {month_name(m, y)}" + (f" {gematria(y)}" if with_year else "")
    if not weekday:
        return s
    return ("שבת, " if date.weekday() == 5 else f"יום {weekday_letter(date)}׳, ") + s


def both_text(date: dt.date, with_year: bool = True) -> str:
    """The Hebrew date with the general one after it: ד׳ כסלו תשפ״ז (24/11/2026)."""
    return f"{hebrew_text(date, with_year)} ({date:%d/%m/%Y})"


# ---------------------------------------------------------------- Yom Tov

# (month, day): (short, full name)
_YT: dict[tuple[int, int], tuple[str, str]] = {
    (7, 1): ("ר״ה", "ראש השנה"), (7, 2): ("ר״ה", "ראש השנה – יום שני"),
    (7, 10): ("יו״כ", "יום הכיפורים"), (7, 15): ("יו״ט", "סוכות"),
    (7, 22): ("יו״ט", "שמיני עצרת"), (1, 15): ("יו״ט", "פסח"),
    (1, 21): ("יו״ט", "שביעי של פסח"), (3, 6): ("יו״ט", "שבועות"),
}
_YT_DIASPORA: dict[tuple[int, int], tuple[str, str]] = {
    (7, 16): ("יו״ט", "סוכות – יו״ט שני"), (7, 23): ("יו״ט", "שמחת תורה"),
    (1, 16): ("יו״ט", "פסח – יו״ט שני"), (1, 22): ("יו״ט", "אחרון של פסח"),
    (3, 7): ("יו״ט", "שבועות – יו״ט שני"),
}


def yom_tov(date: dt.date, diaspora: bool = False) -> tuple[str, str] | None:
    """(short, full name) when the date is Yom Tov, else None."""
    _y, m, d = from_date(date)
    hit = _YT.get((m, d))
    if hit is None and diaspora:
        hit = _YT_DIASPORA.get((m, d))
    if hit and not diaspora and (m, d) == (7, 22):
        return (hit[0], "שמיני עצרת – שמחת תורה")
    return hit


def is_yom_tov(date: dt.date, diaspora: bool = False) -> bool:
    return yom_tov(date, diaspora) is not None
