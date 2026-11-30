"""Places in the collection: the library with personal books, which questions are
where, and changing places (each change is one undo step).

Collection keys are the ones "בור סוד" used (aliases, custom books, order inside a
place), so data made with it keeps working and syncs.
"""

from __future__ import annotations

from ..core import undo  # one undo step that never fails the action (core/undo.py)

import os
from typing import Any, Callable

from ..core import events
from ..core.config import cfg, set_cfg
from ..core.errors import log_error
from . import custom, tags
from .library import Library
from ..core.qt import mw as _mw

ALIAS_KEY = "bor_sod_aliases"
ORDER_KEY = "bor_sod_order"
TREES_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "web", "trees")

_lib: Library | None = None
_lib_for: Any = None  # the collection the library was built for


# ---------------------------------------------------------------- the library


def custom_books() -> list[dict]:
    try:
        return list(_mw().col.get_config(custom.CONFIG_KEY, []) or [])
    except Exception:
        return []


def save_custom_books(books: list[dict]) -> None:
    _mw().col.set_config(custom.CONFIG_KEY, books)
    reset()


def library() -> Library:
    """The library with this collection's personal books and learned abbreviations."""
    global _lib, _lib_for
    col = _mw().col
    if _lib is None or _lib_for is not col:
        lib = Library(TREES_DIR)
        try:
            lib.add_custom([(custom.index_entry(b), b.get("tree", [])) for b in custom_books()])
            for alias, book in (col.get_config(ALIAS_KEY, {}) or {}).items():
                lib.learn(alias, book)
        except Exception:
            log_error("library personal data")
        _lib, _lib_for = lib, col
    return _lib


def reset() -> None:
    global _lib
    _lib = None


def resolve(text: str) -> tuple | None:
    """A typed place → (book, key, label). Also ranges ("יו״ד כ״ג–ע״ד") and the usual ways of
    writing a Mishnah (library.resolve_loose)."""
    return library().resolve_loose(text)


def learn_from(text: str) -> None:
    """After a place read from an unknown abbreviation was used, remember the abbreviation."""
    lib = library()
    lib.resolve(text)
    fz = lib.last_fuzzy
    if not fz:
        return
    alias, book = fz
    col = _mw().col
    al = dict(col.get_config(ALIAS_KEY, {}) or {})
    if al.get(alias) != book:
        al[alias] = book
        col.set_config(ALIAS_KEY, al)
        lib.learn(alias, book)


def place_label(book: str, key: str) -> str:
    return library().place_label(book, key)


def known_place(book: str, key: str) -> bool:
    lib = library()
    return book in lib.books and (not key or lib.describe(book, key) is not None)


# ---------------------------------------------------------------- questions by place


def place_rows() -> list[tuple[int, str]]:
    """(card id, tags) of every card with a place."""
    return _mw().col.db.all("select c.id, n.tags from cards c join notes n on n.id = c.nid where n.tags like ?",
                            f"%{tags.PREFIX}%")


def cids_for_place(book: str, key: str = "", rows: list[tuple[int, str]] | None = None) -> list[int]:
    """Cards whose place is inside the node (a range counts in each place it covers).
    key "" = the whole book; key may be a range ("23..74")."""
    lib = library()
    rows = rows if rows is not None else _mw().col.db.all(
        "select c.id, n.tags from cards c join notes n on n.id = c.nid where n.tags like ?",
        f"%{tags.PREFIX}{book}::%")
    if not key:
        return [cid for cid, t in rows if any(b == book for b, _k in tags.places_of((t or "").split()))]
    keys: set[str] = set()
    for k in lib.expand(book, key):  # a range: every place from the first to the last, with what is inside
        keys |= lib.keys_under(book, k)
    out = []
    for cid, t in rows:
        for b, k in tags.places_of((t or "").split()):
            if b == book and any(x in keys for x in lib.expand(book, k)):
                out.append(cid)
                break
    return out


def counts() -> dict[str, dict[str, int]]:
    """{book: {key: questions}} – each question once per place (notes, not cards)."""
    out: dict[str, dict[str, int]] = {}
    for t, in _mw().col.db.all("select tags from notes where tags like ?", f"%{tags.PREFIX}%"):
        for b, k in tags.places_of(t.split()):
            out.setdefault(b, {})
            out[b][k] = out[b].get(k, 0) + 1
    return out


# ---------------------------------------------------------------- changing places


def _notes_of(cids: list[int]) -> list[Any]:
    col = _mw().col
    seen: set[int] = set()
    out = []
    for cid in cids:
        try:
            note = col.get_card(int(cid)).note()
        except Exception:
            continue
        if note.id not in seen:
            seen.add(note.id)
            out.append(note)
    return out


def _save(notes: list[Any], label: str, parent: Any, done: Callable[[], None] | None, background: bool) -> None:
    def finished(_: Any = None) -> None:
        events.emit("places_changed")
        if done:
            done()

    if not notes:
        return
    if not background:
        col = _mw().col
        pos = col.add_custom_undo_entry(label)
        col.update_notes(notes)
        undo.finish(col, pos)
        finished()
        return
    from aqt.operations import CollectionOp

    def op(col: Any) -> Any:
        pos = col.add_custom_undo_entry(label)
        changes = col.update_notes(notes)
        return undo.finish(col, pos, fallback=changes)

    CollectionOp(parent or _mw(), op).success(finished).run_in_background()


def move_to(cids: list[int], book: str, key: str, parent: Any = None, done: Callable[[], None] | None = None,
            background: bool = True) -> int:
    """Questions get this place instead of the places they had. Returns how many questions."""
    if not known_place(book, key):
        return 0
    tag = tags.make_tag(book, key)
    notes = _notes_of(cids)
    for n in notes:
        n.tags = tags.without_places(n.tags) + [tag]
    _save(notes, "העברה למקום בעץ", parent, done, background)
    return len(notes)


def add_place(cids: list[int], book: str, key: str, parent: Any = None, done: Callable[[], None] | None = None,
              background: bool = True) -> int:
    """Questions get this place in addition to theirs (they show in both)."""
    if not known_place(book, key):
        return 0
    tag = tags.make_tag(book, key)
    notes = [n for n in _notes_of(cids) if tag not in n.tags]
    for n in notes:
        n.tags = list(n.tags) + [tag]
    _save(notes, "שיוך למקום נוסף", parent, done, background)
    return len(notes)


def remove_place(cids: list[int], book: str, key: str, parent: Any = None, background: bool = True) -> int:
    """Take questions out of one place (only those that have another place too).
    Returns how many were changed."""
    tag = tags.make_tag(book, key)
    notes = [n for n in _notes_of(cids) if tag in n.tags and len(tags.places_of(n.tags)) > 1]
    for n in notes:
        n.tags = [t for t in n.tags if t != tag]
    _save(notes, "הסרה ממקום", parent, None, background)
    return len(notes)


# ---------------------------------------------------------------- recent places and order


def remember(book: str, key: str, label: str) -> None:
    recent = [[book, key, label]] + [x for x in (cfg("recent_places") or []) if list(x)[:2] != [book, key]]
    set_cfg("recent_places", recent[:6])


def recent() -> list[tuple[str, str, str]]:
    return [tuple(x) for x in (cfg("recent_places") or []) if isinstance(x, (list, tuple)) and len(x) == 3]


def place_order(book: str, key: str) -> list[int]:
    try:
        return list((_mw().col.get_config(ORDER_KEY, {}) or {}).get(f"{book}|{key}", []))
    except Exception:
        return []


def set_place_order(book: str, key: str, cids: list[int]) -> None:
    col = _mw().col
    allo = dict(col.get_config(ORDER_KEY, {}) or {})
    allo[f"{book}|{key}"] = [int(c) for c in cids]
    col.set_config(ORDER_KEY, allo)


def sort_by_order(book: str, key: str, cids: list[int]) -> list[int]:
    order = place_order(book, key)
    if not order:
        return list(cids)
    pos = {c: i for i, c in enumerate(order)}
    return sorted(cids, key=lambda c: (pos.get(c, 10 ** 9), c))


def move_in_order(book: str, key: str, cid: int, before: int | None) -> None:
    """Put a question before another one in its place (or last)."""
    lst = sort_by_order(book, key, cids_for_place(book, key))
    if cid not in lst:
        return
    lst.remove(cid)
    if before and before in lst:
        lst.insert(lst.index(before), cid)
    else:
        lst.append(cid)
    set_place_order(book, key, lst)
