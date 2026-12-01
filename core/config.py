"""Settings.

Every setting has a default in code. Each part of the add-on declares its own
settings with register(), next to the code that uses them:

    from ..core import config
    config.register({"daily_goal": 30})
    ...
    config.cfg("daily_goal")

The same keys must appear in config.json and be explained in config.md – a test
checks all three agree, so a setting can't be forgotten in one of them.

Anki reads two files on every getConfig(); here the result is kept in memory and
refreshed when the settings change (by us, or in Anki's config editor).
Asking for a key nobody registered is logged: it is almost always a typo.
"""

from __future__ import annotations

import copy
from typing import Any, Callable

from .errors import log_error, log_note

ADDON_MODULE = __name__.split(".")[0]

DEFAULTS: dict[str, Any] = {
    "rtl": True,
    "config_version": 0,  # internal: which migrations already ran
}

_cache: dict[str, Any] | None = None
_listeners: list[Callable[[], None]] = []
_overlay: dict[str, Any] = {}  # values seen by cfg() for a moment (preview), never saved


class preview:  # noqa: N801 – used as `with config.preview({...}):`
    """The design center draws the real page with choices not saved yet: inside the `with`, cfg() sees them."""

    def __init__(self, values: dict[str, Any]) -> None:
        self.values = dict(values)
        self.before: dict[str, Any] = {}

    def __enter__(self) -> "preview":
        self.before = dict(_overlay)
        _overlay.update(self.values)
        return self

    def __exit__(self, *_exc: Any) -> None:
        _overlay.clear()
        _overlay.update(self.before)


def register(defaults: dict[str, Any]) -> None:
    for key, value in defaults.items():
        if key in DEFAULTS and DEFAULTS[key] != value:
            log_note("config", f"setting '{key}' registered twice with different defaults")
        DEFAULTS[key] = value


def _mw() -> Any:
    from aqt import mw

    return mw


def _load() -> dict[str, Any]:
    global _cache
    if _cache is None:
        try:
            conf = _mw().addonManager.getConfig(ADDON_MODULE) or {}
        except Exception:
            log_error("config load")
            conf = {}
        _cache = conf
    return _cache


def cfg(key: str) -> Any:
    """The current value (a copy for lists and dicts, so callers can't change the cache)."""
    conf = _load()
    if key in _overlay:
        value = _overlay[key]
    elif key in conf:
        value = conf[key]
    elif key in DEFAULTS:
        value = DEFAULTS[key]
    else:
        log_note("config", f"unknown setting '{key}'")
        return None
    return copy.deepcopy(value) if isinstance(value, (list, dict)) else value


def set_cfg(key: str, value: Any) -> None:
    set_many({key: value})


def set_many(values: dict[str, Any]) -> None:
    conf = dict(DEFAULTS)
    conf.update(_load())
    conf.update(values)
    _mw().addonManager.writeConfig(ADDON_MODULE, conf)
    _changed()


def on_change(fn: Callable[[], None]) -> None:
    """fn() is called after the settings change."""
    _listeners.append(fn)


def _changed(*_args: Any) -> None:
    global _cache
    _cache = None
    for fn in list(_listeners):
        try:
            fn()
        except Exception:
            log_error("config listener")


def install() -> None:
    """Refresh the cache when the user saves in Anki's own config editor."""
    try:
        _mw().addonManager.setConfigUpdatedAction(ADDON_MODULE, _changed)
    except Exception:
        log_error("config install")


# ---------------------------------------------------------------- migrations
# MIGRATIONS[n] turns a version-n config into version n+1. Pure functions on a
# dict, so they can be tested without Anki. They run once, at start-up.


def _m0_initial(conf: dict[str, Any]) -> dict[str, Any]:
    # 1.x of "סדר לימוד" used the same keys; nothing to convert yet.
    return conf


def _m1_backup_auto(conf: dict[str, Any]) -> dict[str, Any]:
    # 1.x: backup_auto_weekly (true/false) → backup_auto: "off" / "daily" / "weekly"
    if conf.get("backup_auto_weekly") and not conf.get("backup_auto"):
        conf["backup_auto"] = "weekly"
    conf.pop("backup_auto_weekly", None)
    return conf


def _m2_editor_in_home(conf: dict[str, Any]) -> dict[str, Any]:
    # 2.0.6: add_open_with "side" (a docked panel) → "editor" (Anki's editor inside the home screen)
    if conf.get("add_open_with") == "side":
        conf["add_open_with"] = "editor"
    return conf


OLD_ANKI_TABS = ["anki-browse", "anki-stats", "sync", "anki-add"]
OLD_TOPBAR = ["study-all", "add", "new-deck", "exams", "study", "search", "look", "sync", "menu"]


def _m3_one_anki_menu(conf: dict[str, Any]) -> dict[str, Any]:
    # 2.0.10: Anki's buttons are one menu ("אנקי") with all of them; who kept the old four tabs gets them all.
    # The top bar gets "רב ברירה" next to "שאלה חדשה" – for who kept the old default row.
    # (Saving the settings writes every default into the file, so "kept the default" = equal to the old one.)
    if conf.get("anki_tabs") == OLD_ANKI_TABS:
        conf.pop("anki_tabs")
    if conf.get("topbar_buttons") == OLD_TOPBAR:
        conf.pop("topbar_buttons")
    return conf


TOPBAR_2_0_10 = ["study-all", "add", "add-mc", "new-deck", "exams", "study", "search", "look", "sync", "menu"]


def _m4_backup_button(conf: dict[str, Any]) -> dict[str, Any]:
    # 2.0.23: "גיבוי" in the top bar – for who kept the default row (a row the user chose stays as it is)
    if conf.get("topbar_buttons") == TOPBAR_2_0_10:
        conf.pop("topbar_buttons")
    return conf


def _m5_interface_layers(conf: dict[str, Any]) -> dict[str, Any]:
    # 2.0.34: the start screen is chosen only by start_view, the navigation only by home_layout (home_style is the
    # look of the parts). Who chose library / focus / dashboard in 2.0.30–2.0.33 keeps the same screen.
    style = conf.get("home_style", "default")
    if style in ("library", "focus") and conf.get("start_view", "original") == "original":
        conf["start_view"] = style
    if style == "dashboard" and conf.get("home_layout", "original") == "original":
        conf["home_layout"] = "rail"
    return conf


MIGRATIONS: list[Callable[[dict[str, Any]], dict[str, Any]]] = [_m0_initial, _m1_backup_auto, _m2_editor_in_home,
                                                                _m3_one_anki_menu, _m4_backup_button, _m5_interface_layers]
CONFIG_VERSION = len(MIGRATIONS)


def migrate_dict(conf: dict[str, Any]) -> dict[str, Any]:
    conf = dict(conf)
    start = int(conf.get("config_version") or 0)
    for step in MIGRATIONS[start:]:
        conf = step(conf)
    conf["config_version"] = CONFIG_VERSION
    return conf


NEW_INSTALL = False  # True when the add-on starts with no settings saved by the user (a first install)


def migrate() -> None:
    global NEW_INSTALL
    try:
        NEW_INSTALL = not (_mw().addonManager.addonMeta(ADDON_MODULE).get("config"))
    except Exception:
        NEW_INSTALL = False
    try:
        conf = _load()
        if int(conf.get("config_version") or 0) >= CONFIG_VERSION:
            return
        new = migrate_dict(conf)
        _mw().addonManager.writeConfig(ADDON_MODULE, new)
        _changed()
    except Exception:
        log_error("config migrate")
