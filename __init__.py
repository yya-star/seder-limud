"""סדר לימוד – ממשק לימוד תורני לאנקי (גרסה 2: "סדר לימוד" ו"בור סוד" יחד).

How the add-on is organised:

  core/        settings, error log, safe hooks, the parts list, the menu, "today"
               (nothing in core depends on the parts)
  schedule/    Hebrew calendar, study days, vacations, exam dates, memory goal,
               and the "התזמון שלי" window
  places/      the books' tree, reading a place from text, places as tags,
               personal books, exams on a range, pausing a book
  theme/       colours, styles, menu bar and title bar
  home/        the home screen, "מה למדתי", "⌂ דף הבית" everywhere
  review/      the study screen (card look, buttons, info line, editing on the card, arrows, "why")
  exams/       exams and practice, decks for exams only (the screens are pages of home/)
  data/        backup, restore, import (folder, "קל לזכור"), export (Word / PDF), settings from בור סוד
  questions/   the add-on's note types (more in stage 6)
  web/         the card font, the books' structure (from Sefaria-Export)

Each part is a package that declares a FEATURE (see core/features.py) and is
listed in PARTS below. Parts start one by one: if one fails, it is logged and
the others still work. A part with a setting can be turned off.
"""

from __future__ import annotations

from .core import config, diagnostics, features, hooks, menu, settings, shortcuts
from .core.errors import log_error

# the parts, in start-up order (added stage by stage)
PARTS: list[str] = ["schedule", "places", "theme", "home", "review", "exams", "data"]


def _load_parts() -> list[features.Feature]:
    import importlib

    out = []
    for name in PARTS:
        try:
            mod = importlib.import_module(f"{__name__}.{name}")
            out.append(mod.FEATURE)
        except Exception:
            log_error(f"import {name}")
            out.append(features.Feature(key=name, title=name))
            out[-1].status = "failed"
    return out


def _start() -> None:
    from aqt import mw

    mw.addonManager.setWebExports(__name__, r"(web|home/web|review/web|theme/web)/.*\.(css|js|json|ttf)")
    config.register(shortcuts.DEFAULT_KEYS)
    config.install()
    config.migrate()
    diagnostics.install()
    settings.install()
    loaded = _load_parts()
    features.start([f for f in loaded if f.status != "failed"])
    features.FEATURES.extend(f for f in loaded if f.status == "failed")
    hooks.on("main_window_did_init", menu.build, "menu")
    hooks.on("profile_did_open", features.profile_opened, "profile")
    hooks.on("profile_will_close", features.profile_closing, "profile closing")  # (2.0.37)


try:
    _start()
except Exception:
    log_error("start")
