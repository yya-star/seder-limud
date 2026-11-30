"""Small things the home screen remembers between visits (open decks, the sidebar
mode, the note type last used for adding…), in user_files/home_state.json."""

from __future__ import annotations

import json
import os
from typing import Any

from ..core.errors import log_error, user_dir

NAME = "home_state.json"
_cache: dict | None = None


def _path() -> str:
    return os.path.join(user_dir(), NAME)


def _load() -> dict:
    global _cache
    if _cache is None:
        try:
            with open(_path(), encoding="utf-8") as f:
                _cache = json.load(f)
            if not isinstance(_cache, dict):
                _cache = {}
        except (OSError, ValueError):
            _cache = {}
    return _cache


def get(key: str, default: Any = None) -> Any:
    return _load().get(key, default)


def put(key: str, value: Any) -> None:
    data = _load()
    data[key] = value
    try:
        with open(_path(), "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=1)
    except OSError:
        log_error("home state")
