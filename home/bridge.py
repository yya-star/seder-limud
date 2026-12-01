"""Commands from the home page's JavaScript: pycmd("sl2:{json}").

Each command is a small function registered by name with @command("name") in one of
the cmds/ modules (by topic). A command answers by updating part of the page
(SL2.setMain, SL2.fill…), so the page never reloads while you move around in it.
"""

from __future__ import annotations

import json
from typing import Any, Callable

from ..core.errors import log_error
from . import pages, state

PREFIX = "sl2:"
COMMANDS: dict[str, Callable[[dict], None]] = {}
_loaded = False
# commands that open a page: remembered, so the page comes back after Anki redraws
PAGES = ("library", "dash", "deck", "card", "place", "studied", "exams", "study", "anki", "leeches", "place-read")


def command(*names: str) -> Callable[[Callable[[dict], None]], Callable[[dict], None]]:
    def deco(fn: Callable[[dict], None]) -> Callable[[dict], None]:
        for n in names:
            if n in COMMANDS and COMMANDS[n] is not fn:
                raise ValueError(f"Duplicate home command: {n}")
        for n in names:
            COMMANDS[n] = fn
        return fn
    return deco


def mw() -> Any:
    from aqt import mw as main

    return main


def web() -> Any:
    return mw().deckBrowser.web


def run(js: str) -> None:
    web().eval(js)


def show(html_text: str, kind: str = "") -> None:
    if kind != "add-embed":
        from ..questions import addwindow

        addwindow.close_embedded()
    state.put("last_page", kind)
    run(pages.js_call("setMain", html_text))


def num(v: Any) -> int:
    try:
        return int(v)
    except (TypeError, ValueError):
        return 0


def handle(msg: str) -> None:
    try:
        cmd = json.loads(msg[len(PREFIX):])
    except ValueError:
        return
    try:
        dispatch(cmd)
    except Exception:
        log_error(f"home command {cmd.get('a')}")
        from aqt.utils import tooltip

        tooltip("משהו לא הצליח. הפרטים נרשמו ביומן התקלות.", parent=mw())


def dispatch(c: dict) -> None:
    _load()
    a = c.get("a", "")
    if a in PAGES:
        state.put("view", c)
    fn = COMMANDS.get(a)
    if fn is not None:
        fn(c)


def _load() -> None:
    """Import the command modules once (they register themselves)."""
    global _loaded
    if _loaded:
        return
    import importlib

    for name in ("navigate", "sidebar", "study", "decks", "cards", "exams"):
        importlib.import_module(f"{__package__}.cmds.{name}")
    _loaded = True
