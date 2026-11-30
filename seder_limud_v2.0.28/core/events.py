"""A tiny message board between parts, so they don't import each other.

    events.listen("schedule_changed", fn)      e.g. the home screen redraws
    events.emit("schedule_changed")

Listeners' errors are logged; emit never raises.
"""

from __future__ import annotations

from typing import Any, Callable

from .errors import log_error

_listeners: dict[str, list[Callable[..., Any]]] = {}


def listen(name: str, fn: Callable[..., Any]) -> None:
    _listeners.setdefault(name, []).append(fn)


def emit(name: str, *args: Any) -> None:
    for fn in list(_listeners.get(name, [])):
        try:
            fn(*args)
        except Exception:
            log_error(f"event {name}")
