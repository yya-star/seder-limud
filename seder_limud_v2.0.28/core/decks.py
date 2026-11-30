"""Small helpers about decks, shared by all parts."""

from __future__ import annotations


def leaf(name: str) -> str:
    """The last part of a deck name ("משנה::ברכות" → "ברכות")."""
    return name.split("::")[-1]


def pretty(name: str) -> str:
    return name.replace("::", " › ")


def deck_search(name: str, include_children: bool = True) -> str:
    """A search for a deck, quoted correctly by Anki itself."""
    from anki.collection import SearchNode
    from aqt import mw

    s = mw.col.build_search_string(SearchNode(deck=name))
    if not include_children:
        child = mw.col.build_search_string(SearchNode(deck=name + "::*"))
        s = f"{s} -{child}"
    return s


def is_normal(did: int | None) -> bool:
    """A real deck (not filtered / custom study, which has no options of its own)."""
    from aqt import mw

    try:
        return bool(did) and bool(mw.col.decks.name_if_exists(did)) and not mw.col.decks.is_filtered(did)
    except Exception:
        return False


def open_options(did: int) -> None:
    """Anki's own deck options screen."""
    from aqt import mw

    try:
        from aqt.deckoptions import display_options_for_deck_id

        display_options_for_deck_id(did)
    except Exception:
        mw.col.decks.select(did)
        mw.onDeckConf()
