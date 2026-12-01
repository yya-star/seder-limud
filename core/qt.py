"""Small shared helpers for the parts that use Qt."""

from __future__ import annotations

import importlib
from typing import Any, Callable

from .config import cfg

PACKAGE = __name__.split(".")[0]


def lazy(module: str, func: str) -> Callable[..., Any]:
    """A function from another part of the add-on, imported only when called
    (keeps start-up light and avoids import cycles). module is relative to the
    add-on, e.g. lazy("schedule.vacations", "open")."""

    def call(*args: Any, **kwargs: Any) -> Any:
        mod = importlib.import_module(f"{PACKAGE}.{module}")
        return getattr(mod, func)(*args, **kwargs)

    return call


def later(ms: int, fn: Callable[[], Any], where: str = "") -> None:
    """fn() in ms – only if the same profile is still open (Synapse's "profile generation"): a timer of a profile
    that was closed, or switched to another, does nothing instead of acting on the wrong collection."""
    from aqt.qt import QTimer

    from . import features
    from .errors import log_error

    gen = features.generation()

    def run() -> None:
        if features.generation() != gen or mw().col is None:
            return
        try:
            fn()
        except Exception:
            log_error(where or "later")

    QTimer.singleShot(int(ms), run)


def mw() -> Any:
    """Anki's main window (imported when called: at the add-on's import it doesn't exist yet). The parts use it as
    `from ..core.qt import mw as _mw`."""
    from aqt import mw as main

    return main


def rtl() -> Any:
    from aqt.qt import Qt

    return Qt.LayoutDirection.RightToLeft if cfg("rtl") else Qt.LayoutDirection.LeftToRight
