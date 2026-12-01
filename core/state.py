"""Small things the add-on remembers between visits (open decks, the sidebar mode, the note type last used for
adding, the quick add window…), in user_files/home_state.json. (2.0.36: moved here from home/ – the questions part uses
it too, and a part doesn't import the home part; home/state.py still answers to the old name.)"""

from __future__ import annotations

import json
import os
import tempfile
from typing import Any

from .errors import log_error, user_dir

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
    tmp = None
    try:
        path = _path()
        with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=os.path.dirname(path),
                                         prefix=".home_state-", suffix=".tmp", delete=False) as f:
            tmp = f.name
            json.dump(data, f, ensure_ascii=False, indent=1)
        os.replace(tmp, path)
    except (OSError, TypeError, ValueError):
        log_error("home state")
    finally:
        if tmp and os.path.exists(tmp):
            try:
                os.remove(tmp)
            except OSError:
                log_error("home state temporary file")
