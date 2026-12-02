"""Anki's own bars – the top toolbar and the bottom bars – in the chosen look: our
style sheet, and the look as <html data-sl-look>. Colours only."""

from __future__ import annotations

from typing import Any


from ..core.qt import addon_url as _url  # noqa: E402


def on_content(web_content: Any, context: Any) -> None:
    import aqt.deckbrowser
    import aqt.overview
    import aqt.reviewer
    import aqt.toolbar

    from .looks import look_class

    # the web contexts of Anki's bars (looked up by name: not every version has all of them)
    bars = tuple(c for c in (getattr(aqt.toolbar, "TopToolbar", None), getattr(aqt.toolbar, "BottomToolbar", None),
                             getattr(aqt.reviewer, "ReviewerBottomBar", None),
                             getattr(aqt.deckbrowser, "DeckBrowserBottomBar", None),
                             getattr(aqt.overview, "OverviewBottomBar", None)) if isinstance(c, type))
    if not isinstance(context, bars):
        return
    from ..core import features

    if not (features.is_active("home") or features.is_active("review")):
        return  # the add-on's screens are off: leave Anki's bars as they are
    web_content.css.append(_url("theme/web/chrome.css"))
    from .palettes import style

    web_content.head += style("chrome")  # (2.0.51) the looks written in theme/palettes.py
    web_content.head += f"<script>document.documentElement.dataset.slLook={look_class()!r};</script>"
