"""The four looks shared by the home screen and the study screen."""

from __future__ import annotations

from .palettes import LOOKS as _NEW  # (2.0.51) looks written in one place – theme/palettes.py

LOOKS = ("quiet", "borsod", "parchment", "dark", "olive", "bordeaux", "slate", "sky", *_NEW)


def look_class() -> str:
    """One of LOOKS – from home_look, else from the windows' colour preset."""
    from ..core.config import DEFAULTS, cfg

    look = (cfg("home_look") if "home_look" in DEFAULTS else "") or ""
    if look in LOOKS:
        return look
    preset = cfg("theme_preset")
    return next((k for k, (p, _m) in QT.items() if p == preset and k != "dark"), "quiet")


# the Qt windows' colours for each look: (theme_preset, color_mode)
QT = {"quiet": ("navy_gold", "auto"), "borsod": ("bor_sod", "auto"), "parchment": ("parchment", "auto"),
      "dark": ("navy_gold", "dark"), "olive": ("olive", "auto"), "bordeaux": ("bordeaux", "auto"),
      "slate": ("slate", "auto"), "sky": ("sky", "auto"), **{k: (k, "auto") for k in _NEW}}
NAMES = [("quiet", "שקט", "כחול וזהב, נקי ושקט"), ("borsod", "בור סוד", "קלף וזהב על כחול עמוק"),
         ("parchment", "קלף", "חם ובהיר, כמו דף של ספר"), ("dark", "כהה", "לעבודה בלילה"),
         ("olive", "זית", "ירוק זית וזהב על שמנת"), ("bordeaux", "בורדו", "אדום יין וזהב, חם"),
         ("slate", "צפחה", "אפור-כחול שקט ומודרני"), ("sky", "תכלת", "בהיר ואוורירי"),
         *[(k, p["name"], p["desc"]) for k, p in _NEW.items()]]


def apply_look(look: str) -> None:
    """Choose a look for everything: the home screen, the study screen, Anki's bars and
    the add-on's windows. Redraws what is on screen."""
    from ..core.config import set_many

    if look not in LOOKS:
        return
    preset, _mode = QT[look]
    set_many({"home_look": look, "theme_preset": preset, "color_mode": mode_after(look)})
    redraw()


def mode_after(look: str) -> str:
    """(2.0.48) light / dark after choosing this look: the user's own choice stays – only the dark look turns it dark,
    and leaving the dark look undoes only that ("always light", "by the hour" or "like Anki" are kept)."""
    from ..core.config import cfg

    current = cfg("color_mode")
    if look == "dark":
        return "dark"
    if current == "dark" and look_class() == "dark":
        return QT[look][1]
    return current


def redraw() -> None:
    from aqt import mw

    from ..core.errors import log_error

    try:
        from .chrome import apply_chrome

        apply_chrome()
    except Exception:
        log_error("look: chrome")
    try:
        # (2.0.33) the look part doesn't import the home part: whoever cares (the command strip) listens
        from ..core import events

        events.emit("look_changed")
        mw.toolbar.draw()
        if mw.state == "review" and mw.reviewer.card is not None:
            mw.reviewer.bottom.web.eval(f"document.documentElement.dataset.slLook={look_class()!r};")
            mw.reviewer._redraw_current_card()
        elif mw.state == "deckBrowser":
            mw.deckBrowser.refresh()
        elif mw.state == "overview":
            mw.overview.refresh()
    except Exception:
        log_error("look: redraw")
