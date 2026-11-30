"""Connecting to Anki's hooks safely.

    hooks.on("state_did_change", fn)              an action hook
    hooks.filter("card_will_show", fn)            a filter hook: on error the input passes through

An error inside fn is logged and never reaches Anki. A hook that this Anki
version doesn't have is logged too (instead of being skipped silently), and both
lists are shown in the diagnostics window.
"""

from __future__ import annotations

from typing import Any, Callable

from .errors import log_error, log_note

connected: list[str] = []
missing: list[str] = []


def _hook(name: str) -> Any:
    from aqt import gui_hooks

    hook = getattr(gui_hooks, name, None)
    if hook is None:
        if name not in missing:
            missing.append(name)
        log_note("hooks", f"Anki has no hook '{name}'")
    return hook


def on(name: str, fn: Callable[..., Any], where: str = "") -> bool:
    hook = _hook(name)
    if hook is None:
        return False
    place = where or f"{name}:{getattr(fn, '__qualname__', '?')}"

    def call(*args: Any) -> None:
        try:
            fn(*args)
        except Exception:
            log_error(place)

    hook.append(call)
    connected.append(place)
    return True


def filter(name: str, fn: Callable[..., Any], where: str = "") -> bool:  # noqa: A001
    hook = _hook(name)
    if hook is None:
        return False
    place = where or f"{name}:{getattr(fn, '__qualname__', '?')}"

    def call(value: Any, *args: Any) -> Any:
        try:
            return fn(value, *args)
        except Exception:
            log_error(place)
            return value

    hook.append(call)
    connected.append(place)
    return True
