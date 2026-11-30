"""Decks meant only for exams ("מרכז המבחנים").

They live under one parent deck (by default "מבחנים בלבד") with an options preset of
0 new questions and 0 reviews a day, so they never come up in daily study – here or on
a phone – while exams can still use them. Moving a deck in and out is one undo step.
"""

from __future__ import annotations

from ..core import undo  # one undo step that never fails the action (core/undo.py)

from typing import Any

from ..core.qt import mw as _mw

PRESET = "מבחנים בלבד (סדר לימוד)"
PREV_KEY = "sederLimudPrevConf"  # kept in the deck, so moving out restores its options


def root_name() -> str:
    from ..core.config import DEFAULTS, cfg

    return ((cfg("exam_root") if "exam_root" in DEFAULTS else "") or "מבחנים בלבד").strip()


def is_exam(name: str) -> bool:
    r = root_name()
    return name == r or name.startswith(r + "::")


def preset_id() -> int:
    col = _mw().col
    for c in col.decks.all_config():
        if c["name"] == PRESET:
            conf = c
            break
    else:
        conf = col.decks.get_config(col.decks.add_config_returning_id(PRESET))
    if conf["new"]["perDay"] != 0 or conf["rev"]["perDay"] != 0:
        conf["new"]["perDay"] = 0
        conf["rev"]["perDay"] = 0
        col.decks.update_config(conf)
    return int(conf["id"])


def _set_preset(did: int, conf_id: int, remember: bool) -> None:
    col = _mw().col
    for d_id in [did, *[c for _n, c in col.decks.children(did)]]:
        deck = col.decks.get(d_id)
        if not deck or deck.get("dyn"):
            continue
        if remember and PREV_KEY not in deck:
            deck[PREV_KEY] = deck.get("conf", 1)
        if deck.get("conf") != conf_id or remember:
            deck["conf"] = conf_id
            col.decks.update_dict(deck)  # (undoable, unlike decks.save)


def ensure_root() -> int:
    """The exams deck with its preset. Call before an undo step starts: making a preset
    can't be undone and would wipe the step."""
    col = _mw().col
    conf = preset_id()
    did = col.decks.add_normal_deck_with_name(root_name()).id
    _set_preset(did, conf, remember=False)
    return int(did)


def exam_decks() -> list[tuple[int, str, int]]:
    """(id, name below the root, questions) – the root's own sub-decks, as a flat list."""
    col = _mw().col
    root = col.decks.id_for_name(root_name())
    if not root:
        return []
    out = []
    for name, did in sorted(col.decks.children(root)):
        out.append((int(did), name[len(root_name()) + 2:], col.decks.card_count(did, include_subdecks=True)))
    return out


def _step(title: str, fn: Any) -> Any:
    col = _mw().col
    pos = col.add_custom_undo_entry(title)
    out = fn()
    undo.finish(col, pos)
    return out


def new_deck(name: str) -> int:
    ensure_root()
    conf = preset_id()

    def run() -> int:
        did = _mw().col.decks.add_normal_deck_with_name(f"{root_name()}::{name.strip()}").id
        _set_preset(did, conf, remember=False)
        return int(did)

    return _step("חפיסת מבחן חדשה", run)


def move_in(did: int) -> str:
    """The deck (with its sub-decks) goes under the exams deck. → its new name."""
    col = _mw().col
    name = col.decks.name(did)
    if is_exam(name):
        return name
    new = f"{root_name()}::{name}"
    ensure_root()
    conf = preset_id()

    def run() -> str:
        col.decks.rename(did, new)
        _set_preset(did, conf, remember=True)
        return new

    return _step("העברה למבחנים בלבד", run)


def move_out(did: int) -> str:
    """Back to daily study, with the options it had before. → its new name."""
    col = _mw().col
    name = col.decks.name(did)
    if not is_exam(name) or name == root_name():
        return name
    new = name[len(root_name()) + 2:]

    def run() -> str:
        col.decks.rename(did, new)
        for d_id in [did, *[c for _n, c in col.decks.children(did)]]:
            deck = col.decks.get(d_id)
            if deck and not deck.get("dyn"):
                prev = deck.pop(PREV_KEY, 1)
                deck["conf"] = prev if col.decks.get_config(prev) else 1
                col.decks.update_dict(deck)
        return new

    return _step("החזרה ללימוד", run)


def exam_deck_for(did: int) -> int:
    """The exams-only twin of a deck ("משנה::ברכות" → "מבחנים בלבד::משנה::ברכות"), made if needed."""
    col = _mw().col
    name = col.decks.name_if_exists(did) or ""
    if not name or is_exam(name):
        return did
    ensure_root()
    conf = preset_id()
    new = col.decks.add_normal_deck_with_name(f"{root_name()}::{name}").id
    _set_preset(new, conf, remember=False)
    return int(new)
