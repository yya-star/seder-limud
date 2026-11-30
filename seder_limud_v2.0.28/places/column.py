"""A "מקום" column in Anki's browser: where each question is in the books."""

from __future__ import annotations

from typing import Any, Sequence

KEY = "sederLimudPlace"


def on_columns(columns: dict) -> None:
    from anki.collection import BrowserColumns

    columns[KEY] = BrowserColumns.Column(
        key=KEY, cards_mode_label="מקום", notes_mode_label="מקום",
        cards_mode_tooltip="המקום בספר (סדר לימוד)", notes_mode_tooltip="המקום בספר (סדר לימוד)")


def label_for_tags(tag_text: str) -> str:
    from . import store, tags
    from .library import short_label

    places = tags.places_of((tag_text or "").split())
    if not places:
        return ""
    lib = store.library()
    first = short_label(lib, *places[0]) or store.place_label(*places[0])
    return first + (f" (+{len(places) - 1})" if len(places) > 1 else "")


def on_row(item: Any, is_note: bool, row: Any, columns: Sequence[str]) -> None:
    if KEY not in columns:
        return
    from aqt import mw

    i = list(columns).index(KEY)
    if is_note:
        t = mw.col.db.scalar("select tags from notes where id = ?", item)
    else:
        t = mw.col.db.scalar("select n.tags from cards c join notes n on n.id = c.nid where c.id = ?", item)
    try:
        row.cells[i].text = label_for_tags(t or "")
    except Exception:
        from ..core.errors import log_error

        log_error("browser place column")
