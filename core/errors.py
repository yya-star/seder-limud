"""The error log.

Code that must never break Anki catches its errors – but instead of hiding them it
writes them here: user_files/errors.log, each place at most once per session.

    log_error("where")            inside an `except` block
    @guard("where")               a function whose errors are logged (returns None on error)
    @guard("where", notify=True)  the same, and the user sees a short message (menu actions)
    with guarded("where"): ...    a block whose errors are logged

This module imports nothing from the add-on, and nothing from Anki at import time.
"""

from __future__ import annotations

import functools
import os
import time
import traceback
from contextlib import contextmanager
from typing import Any, Callable, Iterator, TypeVar

F = TypeVar("F", bound=Callable[..., Any])

LOG_NAME = "errors.log"
LOG_KEEP = 300  # lines
_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_seen: set[str] = set()
_count = 0


def user_dir() -> str:
    """The add-on's user_files folder (Anki keeps it when the add-on is updated)."""
    path = os.path.join(_ROOT, "user_files")
    os.makedirs(path, exist_ok=True)
    return path


def log_path() -> str:
    return os.path.join(user_dir(), LOG_NAME)


def log_error(where: str = "") -> None:
    """Write the current exception to the log. Call inside `except`. Never raises."""
    global _count
    try:
        frame = traceback.extract_stack(limit=3)[0]
        place = where or f"{os.path.basename(frame.filename)}:{frame.lineno}"
        lines = traceback.format_exc().strip().splitlines()
        last = lines[-1] if lines else "?"
        key = place + "|" + last
        if key in _seen:
            return
        _seen.add(key)
        _count += 1
        head = f"{time.strftime('%Y-%m-%d %H:%M:%S')}  {place}  {last}"
        print("seder_limud:", head)
        detail = ["    " + x for x in lines[-7:-1]]
        _append([head] + detail)
    except Exception:
        pass


def log_note(where: str, text: str) -> None:
    """A line in the log without an exception (e.g. a hook this Anki version lacks)."""
    try:
        key = where + "|" + text
        if key in _seen:
            return
        _seen.add(key)
        _append([f"{time.strftime('%Y-%m-%d %H:%M:%S')}  {where}  {text}"])
    except Exception:
        pass


def _append(new: list[str]) -> None:
    path = log_path()
    old: list[str] = []
    if os.path.exists(path):
        with open(path, encoding="utf-8") as f:
            old = f.read().splitlines()
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join((old + new)[-LOG_KEEP:]) + "\n")


def read_log() -> str:
    try:
        with open(log_path(), encoding="utf-8") as f:
            return f.read()
    except OSError:
        return ""


def clear_log() -> None:
    global _count
    try:
        os.remove(log_path())
    except OSError:
        pass
    _seen.clear()
    _count = 0


def session_count() -> int:
    """How many distinct problems were logged since Anki started."""
    return _count


def _notify() -> None:
    try:
        from aqt.utils import tooltip

        tooltip("משהו לא הצליח. הפרטים נרשמו ביומן התקלות (סדר לימוד ← אבחון).", period=4000)
    except Exception:
        pass


def guard(where: str = "", notify: bool = False, default: Any = None) -> Callable[[F], F]:
    """Decorator: errors are logged instead of reaching Anki; the call returns `default`."""

    def deco(fn: F) -> F:
        place = where or getattr(fn, "__qualname__", "?")

        @functools.wraps(fn)
        def wrapper(*args: Any, **kwargs: Any) -> Any:
            try:
                return fn(*args, **kwargs)
            except Exception:
                log_error(place)
                if notify:
                    _notify()
                return default

        return wrapper  # type: ignore[return-value]

    return deco


@contextmanager
def guarded(where: str, notify: bool = False) -> Iterator[None]:
    try:
        yield
    except Exception:
        log_error(where)
        if notify:
            _notify()
