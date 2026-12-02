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


def stored(key: str) -> Any:
    """(2.0.54) A value as saved in the user's file – also an old key that is no longer a setting (None if absent)."""
    value = _load().get(key)
    return copy.deepcopy(value) if isinstance(value, (list, dict)) else value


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


# (2.0.47) the one bar: the ids of the old lists → the ids of home/bar.py
_TOPBAR_IDS = {"search": "spacer", "quick": "quick-list", "browse": "anki-browse", "menu": None}
_STRIP_IDS = {"home": "dash", "add": "anki-add", "browse": "anki-browse", "stats": "anki-stats", "quick": "quick-window"}
_PERSONAL_IDS = {"home": "dash", "add-question": "add", "quick-list": "quick-list", "quick-window": "quick-window",
                 "browse": "anki-browse", "stats": "anki-stats", "new-deck": "new-deck", "group-personal": None}
BAR_DEFAULT = ["study-all", "add", "add-mc", "new-deck", "exams", "study", "spacer", "look", "backup", "sync"]


def _mapped(order: Any, ids: dict[str, Any]) -> list[str]:
    out: list[str] = []
    for k in order if isinstance(order, list) else []:
        if not isinstance(k, str) or k.startswith("group-"):
            continue
        k = ids.get(k, k)
        if k and (k in ("spacer", "separator") or k not in out):
            out.append(k)
    return out


def migrate_strip_order(order: Any) -> list[str]:
    """The old fixed menu's actions (command_strip_actions) as items of the one bar – for the editor's button."""
    return _mapped(order if isinstance(order, list) else ["home", "study-all", "add", "browse", "exams", "stats",
                                                          "sync", "settings"], _STRIP_IDS)


def _m6_one_bar(conf: dict[str, Any]) -> dict[str, Any]:
    # 2.0.47: one bar (home/bar.py) instead of the home screen's top row + the fixed menu (a Qt toolbar).
    # The order comes from the top row (or from 2.0.44–45's personal_bar_actions); who had the fixed menu gets the
    # bar on every screen, compact – what they saw. Nothing old is removed (the editor can load the fixed menu's order).
    if "bar_items" in conf:
        return conf
    if isinstance(conf.get("personal_bar_actions"), list):
        items = _mapped(conf["personal_bar_actions"], _PERSONAL_IDS)
    elif isinstance(conf.get("topbar_buttons"), list):
        items = _mapped(conf["topbar_buttons"], _TOPBAR_IDS)
    else:
        items = None
    if items is not None:
        conf["bar_items"] = items
    strip = conf.get("command_strip")
    fixed = conf.get("personal_bar_fixed")
    if strip in ("icons", "compact") or fixed is True:
        conf["bar_where"] = "all"
        conf["bar_style"] = "compact"
    if conf.get("personal_bar_style") in ("original", "compact"):
        conf["bar_style"] = conf["personal_bar_style"]
    return conf


def _m7_density(conf: dict[str, Any]) -> dict[str, Any]:
    # 2.0.48: "density" (no place to edit it for a long time) did what ui_style "compact" does. Who had it "compact"
    # gets ui_style "compact" (if the windows' style was the default); the old key stays in the file, unread.
    if conf.get("density") == "compact" and conf.get("ui_style", "elegant") == "elegant":
        conf["ui_style"] = "compact"
    return conf


MIGRATIONS: list[Callable[[dict[str, Any]], dict[str, Any]]] = [_m0_initial, _m1_backup_auto, _m2_editor_in_home,
                                                                _m3_one_anki_menu, _m4_backup_button, _m5_interface_layers,
                                                                _m6_one_bar, _m7_density]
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
