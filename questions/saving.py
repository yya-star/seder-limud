"""Saving a question, and the deck of a place – used by the add windows (this part) and by the home screen.
(2.0.36: moved here from home/actions.py, so this part doesn't import the home part; home/actions.py re-exports them.)"""

from __future__ import annotations

from ..core.qt import mw as _mw

def add_note(did: int, ntid: int, fields: list[str], tags: list[str]) -> int | None:
    """Add a question; returns its first card's id (None if the fields are empty)."""
    col = _mw().col
    model = col.models.get(ntid) or col.models.current()
    note = col.new_note(model)
    for i, html in enumerate(fields[:len(note.fields)]):
        note.fields[i] = html
    if not note.fields[0].strip():
        return None
    note.tags = [t for t in tags if t]
    col.add_note(note, did)
    return note.cards()[0].id


def place_deck_name(book: str, key: str, detail: str | None = None) -> str:
    """A deck path for a place. detail "full" (the setting place_decks_detail, default): section ›
    book › the level above the siman / daf / chapter (הלכות…, פרק…, פרשת…) › siman / daf / chapter, e.g.
    "שולחן ערוך::יורה דעה::הלכות בשר בחלב::סימן פ״ז"; "group": without that level
    ("שולחן ערוך::יורה דעה::סימן פ״ז")."""
    from ..core.config import cfg
    from ..places import store

    detail = detail or cfg("place_decks_detail") or "full"
    lib = store.library()
    b = lib.books.get(book, {})
    parts = [b.get("sec_he") or "ספרים", b.get("he") or book]
    if key:
        first = key.split("..")[0]
        gkey, group = lib.group_of(book, first)
        if detail == "full":
            path = lib.path(book, first) or []
            keys = [n.get("k") for n in path]
            if gkey in keys and keys.index(gkey) > 0:
                parts.append(path[keys.index(gkey) - 1].get("f", ""))
        if group:
            parts.append(group)
    return "::".join(p.replace("::", " ") for p in parts if p)


def deck_for_place(book: str, key: str) -> int:
    """The deck for a place (made if it doesn't exist yet)."""
    col = _mw().col
    name = place_deck_name(book, key)
    did = col.decks.id_for_name(name)
    if not did:
        did = col.decks.id(name)
    return int(did)
