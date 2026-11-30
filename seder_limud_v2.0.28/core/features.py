"""The parts of the add-on ("features") and turning each one on or off.

Each part is a package (schedule/, places/, home/ …) that ends with:

    FEATURE = Feature(key="places", title="מקומות בספרים", setting="places_enabled",
                      setup=_setup, on_profile=_on_profile)

The add-on's __init__ lists the parts; start() runs each one's setup separately,
so a part that fails is logged and marked, and the others keep working.
A part with a `setting` runs only when that setting is true (read at start-up).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable

from . import config
from .errors import log_error


@dataclass
class Feature:
    key: str
    title: str
    setting: str | None = None  # None = always on
    setup: Callable[[], None] | None = None  # at start-up, before a profile is open
    on_profile: Callable[[], None] | None = None  # every time a profile opens
    description: str = ""  # one line for the settings window
    status: str = field(default="", init=False)  # "on" / "off" / "failed"

    @property
    def active(self) -> bool:
        return self.status == "on"


FEATURES: list[Feature] = []


def start(features: list[Feature]) -> None:
    for f in features:
        FEATURES.append(f)
        if f.setting:
            config.register({f.setting: True})
            if not config.cfg(f.setting):
                f.status = "off"
                continue
        try:
            if f.setup:
                f.setup()
            f.status = "on"
        except Exception:
            f.status = "failed"
            log_error(f"setup {f.key}")


def profile_opened() -> None:
    for f in FEATURES:
        if f.active and f.on_profile:
            try:
                f.on_profile()
            except Exception:
                log_error(f"profile {f.key}")


def get(key: str) -> Feature | None:
    return next((f for f in FEATURES if f.key == key), None)


def is_active(key: str) -> bool:
    f = get(key)
    return bool(f and f.active)
