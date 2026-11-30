"""What the home screen's buttons do."""

from __future__ import annotations

from ..core import undo  # one undo step that never fails the action (core/undo.py)

from typing import Any, Callable

from ..core import events
from ..core.errors import log_error
from . import data
from ..core.qt import mw as _mw

DAILY_DECK = "לימוד יומי"


def _tooltip(text: str) -> None:
    from aqt.utils import tooltip

    tooltip(text, parent=_mw(), period=2500)


# ---------------------------------------------------------------- studying


def study_deck(did: int) -> None:
    mw = _mw()
    mw.col.decks.select(did)
    mw.moveToState("review")


def _filtered(name: str, terms: list[tuple[str, int]], done: Callable[[int], None], exclude_exams: bool = True,
              random_order: bool = False) -> None:
    """Build (or rebuild) a filtered deck from searches, then call done(deck id).
    Answers inside it are saved to the schedule as usual (reschedule on)."""
    from anki.decks_pb2 import Deck
    from aqt.operations.scheduling import add_or_update_filtered_deck

    col = _mw().col
    existing = col.decks.id_for_name(name)
    if existing and not col.decks.is_filtered(existing):
        name += " (מסונן)"
        existing = col.decks.id_for_name(name)
    deck = col.sched.get_or_create_filtered_deck(existing or 0)  # a deck id (0 = a new deck)
    deck.name = name
    deck.allow_empty = False
    deck.config.reschedule = True
    del deck.config.search_terms[:]
    root = data.exam_root()
    exclude = f' -"deck:{root}" -"deck:{root}::*"' if root and exclude_exams else ""
    order = Deck.Filtered.SearchTerm.Order.RANDOM if random_order else Deck.Filtered.SearchTerm.Order.DUE
    for search, limit in terms[:2]:
        deck.config.search_terms.append(
            Deck.Filtered.SearchTerm(search=f"({search}){exclude} -is:suspended -is:buried",
                                     limit=max(1, min(limit, 99999)), order=order))

    def ok(out: Any) -> None:
        did = getattr(out, "id", None) or col.decks.id_for_name(name)
        done(did)

    add_or_update_filtered_deck(parent=_mw(), deck=deck).success(ok).run_in_background()


def study_all() -> None:
    """Today's study from every deck: all reviews due today, and new questions up to
    each deck's own daily limit (their total, as Anki counts it)."""
    tree = data.due_tree()
    totals = data.due_totals(tree)
    if not totals["total"]:
        _tooltip("אין מה ללמוד היום. ישר כוח!")
        return
    terms = [("is:due", 9999)]
    if totals["new"]:
        new = new_by_deck(tree)
        if new:
            terms.append(("cid:" + ",".join(map(str, new)), len(new)))
    _filtered(DAILY_DECK, terms, study_deck)


def new_by_deck(tree: Any) -> list[int]:
    """Today's new questions, taken deck by deck within each deck's own limit (as Anki counts it in
    the deck list: a parent's limit also caps its sub-decks) – so one big deck can't take every place.
    Inside a deck: in Anki's order (due position)."""
    col = _mw().col
    out: list[int] = []

    def take(node: Any, path: str, budget: int) -> int:
        """Fill from the node's sub-decks first, then from its own cards; returns how many were taken."""
        name = f"{path}::{node.name}" if path else node.name
        if data.is_exam_deck(name) or col.decks.is_filtered(node.deck_id):
            return 0
        budget = min(budget, node.new_count)
        used = 0
        for ch in node.children:
            if used >= budget:
                break
            used += take(ch, name, budget - used)
        if used < budget:
            got = col.db.list("select id from cards where did = ? and queue = 0 order by due, ord limit ?",
                              node.deck_id, budget - used)
            out.extend(got)
            used += len(got)
        return used

    for top in tree.children:
        take(top, "", top.new_count)
    return out


def study_place(book: str, key: str) -> None:
    from ..places import store

    cids = store.cids_for_place(book, key)
    if not cids:
        _tooltip("אין שאלות במקום הזה")
        return
    name = ("מקום – " + store.place_label(book, key))[:80]
    _filtered(name, [("cid:" + ",".join(map(str, cids)), len(cids))], study_deck)


# ---------------------------------------------------------------- decks


def new_deck(parent_id: int | None = None) -> None:
    from aqt.operations.deck import add_deck
    from aqt.utils import getOnlyText

    mw = _mw()
    parent = mw.col.decks.name(parent_id) if parent_id else ""
    title = f"תת-חפיסה חדשה בתוך: {parent.split('::')[-1]}" if parent else "חפיסה חדשה"
    name = getOnlyText("שם החפיסה:", parent=mw, title=title).strip().replace("::", " ")
    if not name:
        return
    full = f"{parent}::{name}" if parent else name
    add_deck(parent=mw, name=full).success(lambda _o: events.emit("decks_changed")).run_in_background()


def rename_deck(did: int) -> None:
    from aqt.operations.deck import rename_deck as op
    from aqt.utils import getOnlyText

    mw = _mw()
    old = mw.col.decks.name(did)
    new = getOnlyText("שם חדש:", parent=mw, default=old, title="שינוי שם").strip()
    if new and new != old:
        op(parent=mw, deck_id=did, new_name=new).success(lambda _o: events.emit("decks_changed")).run_in_background()


def delete_deck(did: int) -> None:
    from aqt.operations.deck import remove_decks
    from aqt.utils import askUser

    mw = _mw()
    name = mw.col.decks.name(did)
    n = len(mw.col.find_cards(f"did:{did}"))
    if askUser(f"למחוק את החפיסה \"{name}\"" + (f" ואת {n} השאלות שבה" if n else "") + "?\n(אפשר לבטל: עריכה ← בטל)",
               parent=mw, title="מחיקת חפיסה"):
        remove_decks(parent=mw, deck_ids=[did]).success(lambda _o: events.emit("decks_changed")).run_in_background()


# ---------------------------------------------------------------- questions


def save_field(nid: int, index: int, html: str) -> None:
    """A field edited in the question page (one undo step per save)."""
    col = _mw().col
    note = col.get_note(nid)
    if 0 <= index < len(note.fields) and note.fields[index] != html:
        note.fields[index] = html
        col.update_note(note)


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


def reorganize_place_decks() -> tuple[int, int]:
    """Move the questions that sit in a deck made by place (either way of naming) to the deck
    the current setting gives them, and remove the place decks left empty. Questions in any
    other deck are not touched. One undo step. → (questions moved, decks removed)."""
    from ..places import store, tags

    col = _mw().col
    rows = col.db.all("select c.id, c.did, n.tags from cards c join notes n on n.id = c.nid where n.tags like ? and c.odid = 0",
                      f"%{tags.PREFIX}%")
    names = {d.id: d.name for d in col.decks.all_names_and_ids()}
    lib = store.library()
    moves: dict[str, list[int]] = {}
    old_decks: set[int] = set()
    for cid, did, t in rows:
        pl = tags.first_place((t or "").split())
        if not pl or pl[0] not in lib.books:
            continue
        here = names.get(did, "")
        if here not in (place_deck_name(pl[0], pl[1], "group"), place_deck_name(pl[0], pl[1], "full")):
            continue  # not in a deck made by place
        target = place_deck_name(pl[0], pl[1])
        if target != here:
            moves.setdefault(target, []).append(cid)
            old_decks.add(did)
    if not moves:
        return 0, 0
    pos = col.add_custom_undo_entry("סידור החפיסות לפי המקום")
    moved = 0
    for target, cids in moves.items():
        col.set_deck(cids, col.decks.add_normal_deck_with_name(target).id)
        moved += len(cids)
    removed = 0
    for did in sorted(old_decks, key=lambda d: -names.get(d, "").count("::")):
        name = names.get(did, "")
        while name and "::" in name:
            d_id = col.decks.id_for_name(name)
            if not d_id or col.decks.card_count(d_id, include_subdecks=True):
                break
            col.decks.remove([d_id])
            removed += 1
            name = name.rsplit("::", 1)[0]
    undo.finish(col, pos)
    return moved, removed


def ensure_place_decks(places: list) -> None:
    """The decks for these places, made now – before an undo step starts (making a deck by id() would end it)."""
    col = _mw().col
    for book, key in places:
        name = place_deck_name(book, key)
        if not col.decks.id_for_name(name):
            col.decks.id(name)


def move_to_place_decks(payload: dict) -> None:
    """Inside the caller's undo step: every question of payload["groups"] {(book, key): [card ids]} – all the
    cards of its note – to the deck of its place. The count goes back in payload["result"]["moved"]."""
    col = _mw().col
    moved = 0
    for (book, key), cids in (payload.get("groups") or {}).items():
        did = col.decks.id_for_name(place_deck_name(book, key))
        if not did:
            continue
        nids = {col.get_card(c).nid for c in cids}
        all_cids = [x for nid in nids for x in col.card_ids_of_note(nid)]
        col.set_deck(all_cids, did)
        moved += len(nids)
    payload.setdefault("result", {})["moved"] = moved  # (the caller redraws after its undo step: decks_changed)


def reorganize_place_decks_ui() -> None:
    moved, removed = reorganize_place_decks()
    _tooltip(f"הועברו {moved} שאלות" + (f", הוסרו {removed} חפיסות ריקות" if removed else "") + " (אפשר לבטל: עריכה ← בטל)"
             if moved else "כל השאלות כבר בחפיסה של המקום שלהן")
    from ..core import events

    events.emit("decks_changed")


def question_from(cid: int, text: str) -> None:
    """Anki's editor in a window (so studying isn't left): the same deck and place as the card, the marked
    text in the answer."""
    import html

    from ..core import features
    from ..core.config import cfg
    from ..questions import addwindow

    text = text.strip()[:4000]
    if not cid or not text or not cfg("question_from_selection"):
        return
    col = _mw().col
    try:
        card = col.get_card(cid)
    except Exception:
        return
    place = ""
    if features.is_active("places"):
        from ..places import store, tags

        found = tags.places_of(card.note().tags)
        if found:
            place = store.place_label(*found[0]).replace("שולחן ערוך, ", "")
    addwindow.open_add_window(card.odid or card.did, place, html.escape(text).replace("\n", "<br>"))


def toggle_suspend(cid: int) -> None:
    col = _mw().col
    c = col.get_card(cid)
    if c.queue == -1:
        col.sched.unsuspend_cards([cid])
    else:
        col.sched.suspend_cards([cid])


def full_editor(cid: int) -> None:
    """Anki's own editor (for pictures, sounds and advanced formatting)."""
    import aqt

    try:
        b = aqt.dialogs.open("Browser", _mw())
        b.search_for(f"cid:{cid}")
    except Exception:
        log_error("full editor")


def browse(search: str) -> None:
    import aqt

    b = aqt.dialogs.open("Browser", _mw())
    b.search_for(search)
