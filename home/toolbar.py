"""Anki's top toolbar (חפיסות, הוסף, דפדוף, סטטיסטיקה, סינכרון).

(2.0.47) What it shows is decided in home/bar.py: Anki's buttons as usual, nothing (our bar is in the home page),
our bar instead of Anki's buttons, or Anki's buttons and our bar under them (the bar on every screen).

The bar is never hidden with Qt (Anki shows it again on every screen change, and hiding / showing moved the
window): its page is drawn differently, and Anki sizes it to fit.
"""

from __future__ import annotations

from typing import Any


def wanted() -> bool:
    """Anki's own buttons are off the screen (ours instead, or nothing)."""
    from .bar import toolbar_host

    return toolbar_host() in ("empty", "ours")


def on_content(web_content: Any, context: Any) -> None:
    from .bar import on_toolbar_content

    on_toolbar_content(web_content, context)


def apply(*_a: Any) -> None:
    """Redraw the toolbar after a setting changed."""
    from .bar import redraw_toolbar

    redraw_toolbar()
