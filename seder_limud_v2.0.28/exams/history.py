"""The exams already taken (user_files/exam_history.json, the same list "סדר לימוד" 1.x kept)."""

from __future__ import annotations

import json
import os
import time

from ..core.errors import log_error, user_dir

FILE = "exam_history.json"
KEEP = 200


def _path() -> str:
    return os.path.join(user_dir(), FILE)


def load() -> list[dict]:
    try:
        with open(_path(), encoding="utf-8") as f:
            data = json.load(f)
        return data if isinstance(data, list) else []
    except FileNotFoundError:
        return []
    except Exception:
        log_error("exam history read")
        return []


def add(summary: dict, title: str) -> None:
    if summary.get("mode") != "exam" or not summary.get("total"):
        return
    entry = dict(date=time.strftime("%d/%m/%Y %H:%M"), deck=title, total=summary["total"], score=summary["score"],
                 knew=summary["knew"], half=summary["half"], bad=summary["bad"], missed=summary["missed"])
    hist = (load() + [entry])[-KEEP:]
    try:
        with open(_path(), "w", encoding="utf-8") as f:
            json.dump(hist, f, ensure_ascii=False)
    except Exception:
        log_error("exam history write")


def last_missed() -> list[int]:
    for e in reversed(load()):
        if e.get("missed"):
            return [int(c) for c in e["missed"]]
    return []


def recent(n: int = 8, deck: str | None = None) -> list[dict]:
    rows = [e for e in load() if deck is None or e.get("deck") == deck]
    return list(reversed(rows[-n:]))


def when(text: str) -> str:
    """'24/11/2026 21:30' → 'י״ד כסלו, 21:30' (the Hebrew date)."""
    import datetime as dt

    try:
        d = dt.datetime.strptime(text, "%d/%m/%Y %H:%M")
    except (TypeError, ValueError):
        return text or ""
    try:
        from ..schedule.hebcal import hebrew_text

        return f"{hebrew_text(d.date(), with_year=False)}, {d:%H:%M}"
    except Exception:
        return text
