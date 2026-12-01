"""Questions: saving a field, adding, places, suspending, Anki's full editor."""

from __future__ import annotations

from typing import Any

from ...core import features
from ..bridge import command, mw, num, run, show
from .. import actions, pages, state


@command("save")
def save(c: dict) -> None:
    actions.save_field(num(c["nid"]), num(c["i"]), c.get("html", ""))


@command("drag")
def drag(c: dict) -> None:
    """Anki's web view ignores every drop unless allow_drops is set (and loading a page sets it back): allowed only
    while a question is being dragged in the sidebar – a file dropped on Anki's window stays Anki's."""
    web = getattr(mw(), "web", None)
    if web is not None:
        web.allow_drops = bool(c.get("on"))


@command("source")
def source(c: dict) -> None:
    """"📜 מקור" on a question's page: the source, by another add-on (מקורות מאוצריא – api.py)."""
    from ... import api

    api.open_source(mw().col.get_card(num(c["id"])).note(), beside=mw())


@command("add-source")
def add_source(c: dict) -> None:
    """📜 on the add page: the place written – and the question so far, as a note not yet added."""
    from aqt.utils import tooltip

    from ... import api
    from ...places import store
    from ...questions.notetypes import ensure_qa_model

    text = (c.get("place") or "").strip()
    hit = store.resolve(text) if text else None
    if not hit or not hit[1]:
        tooltip("כתבו קודם מקום שמזוהה (✓)" if not text else "המקום לא זוהה – תקנו אותו", parent=mw())
        return
    col = mw().col
    note = None
    try:
        model = col.models.get(num(c.get("type"))) if num(c.get("type")) else None
        note = col.new_note(model or ensure_qa_model() or col.models.current())
        for i, html in enumerate((c.get("fields") or [])[:len(note.fields)]):
            note.fields[i] = html or ""
    except Exception:
        from ...core.errors import log_error

        log_error("add page: note for the source")
    api.open_source(note, (hit[0], hit[1]), beside=mw())  # (the add page is in Anki's window: the source opens beside it)


@command("resolve")
def resolve(c: dict) -> None:
    from ...places import store

    text = c.get("text", "")
    hit = store.resolve(text) if text.strip() else None
    run(pages.js_call("placeResult", hit[2] if hit and hit[1] else "", bool(text.strip())))


@command("add-save")
def add_save(c: dict) -> None:
    from aqt.utils import tooltip

    from ...core.config import set_cfg
    from ...places import store, tags

    main = mw()
    did = num(c.get("deck")) or main.col.decks.get_current_id()
    ntid = num(c.get("type"))
    extra: list[str] = []
    text = (c.get("place") or "").strip()
    label = ""
    if text and features.is_active("places"):
        hit = store.resolve(text)
        if not hit or not hit[1]:
            tooltip("המקום לא זוהה – תקנו אותו או מחקו אותו", parent=main)
            return
        extra.append(tags.make_tag(hit[0], hit[1]))
        label = hit[2]
        store.learn_from(text)
    by_place = bool(c.get("bydeck"))
    set_cfg("place_decks", by_place)
    if by_place and extra:
        did = actions.deck_for_place(*tags.parse_tag(extra[0]))
    cid = actions.add_note(did, ntid, list(c.get("fields") or []), extra)
    if cid is None:
        tooltip("השדה הראשון ריק – כתבו את השאלה", parent=main)
        return
    keep = bool(c.get("keep"))
    state.put("add_keep", keep)
    state.put("add_place", [text, label] if keep else ["", ""])
    state.put("add_notetype", ntid)
    state.put("current_deck", did)
    count = int(state.get("added_count", 0)) + 1
    state.put("added_count", count)
    run(pages.js_call("added", count, keep))
    run(pages.js_call("fill", "sl2-decks", pages.deck_tree_html()))
    if features.is_active("places") and state.get("side_mode") == "books":
        run(pages.js_call("fill", "sl2-books", pages.books_html()))


@command("add-option")
def add_option(c: dict) -> None:
    """The add form's check boxes are remembered as soon as they change (not only on adding)."""
    on = bool(c.get("on"))
    if c.get("key") == "bydeck":
        from ...core.config import set_cfg

        set_cfg("place_decks", on)
    elif c.get("key") == "keep":
        state.put("add_keep", on)


@command("add-type")
def add_type(c: dict) -> None:
    tid = str(c.get("id") or "")
    if tid.startswith("new:"):
        from ...questions.notetypes import addon_types

        for key, _name, ensure in addon_types():
            if key == tid[4:]:
                model = ensure()
                tid = str(model["id"]) if model else ""
    state.put("add_notetype", num(tid))
    show(pages.add_page(num(c.get("deck")) or mw().col.decks.get_current_id(), c.get("place", ""), ""), "add")


@command("move-place")
def move_place(c: dict) -> None:
    if features.is_active("places"):
        from ...places.dialogs import pick_place

        pick_place(mw(), [num(c["id"])], "move")


@command("move")
def move(c: dict) -> None:
    if not features.is_active("places"):
        return
    from aqt.utils import tooltip

    from ...places import store

    cids = [num(x) for x in (c.get("ids") or [c["id"]]) if num(x)]
    if store.move_to(cids, c["book"], c["key"]):
        what = "השאלה הועברה" if len(cids) == 1 else f"{len(cids)} שאלות הועברו"
        tooltip(what + " ל" + store.place_label(c["book"], c["key"]) + " (אפשר לבטל: עריכה ← בטל)", parent=mw())


@command("move-deck")
def move_deck(c: dict) -> None:
    """A question dragged onto a deck in the tree: the whole question (every card of it) moves to that deck.
    Through Anki's own operation – one step, undo with Ctrl+Z."""
    from aqt.operations.card import set_card_deck
    from aqt.utils import tooltip

    from ...core import events
    from ...core.decks import pretty

    main = mw()
    did = num(c.get("deck"))
    picked = [num(x) for x in (c.get("ids") or [c.get("id")]) if num(x)]
    if not did or not picked or main.col.decks.is_filtered(did):
        return
    cids = _note_cards(picked)
    if not cids or all((main.col.get_card(x).odid or main.col.get_card(x).did) == did for x in cids):
        return  # already there
    name = pretty(main.col.decks.name(did))
    n_notes = len({main.col.get_card(x).nid for x in cids})

    def done(_out: Any) -> None:
        what = "השאלה הועברה" if n_notes == 1 else f"{n_notes} שאלות הועברו"
        tooltip(f"{what} ל{name} (אפשר לבטל: Ctrl+Z)", parent=main)
        run(pages.js_call("fill", "sl2-decks", pages.deck_tree_html()))
        events.emit("decks_changed")

    set_card_deck(parent=main, card_ids=cids, deck_id=did).success(done).run_in_background()


def _note_cards(cids: list[int]) -> list[int]:
    """Every card of the notes of these cards (a question moves whole)."""
    col = mw().col
    nids: list[int] = []
    for cid in cids:
        try:
            nid = col.get_card(cid).nid
        except Exception:
            continue
        if nid not in nids:
            nids.append(nid)
    return [x for nid in nids for x in col.card_ids_of_note(nid)]


def _pick_deck(title: str) -> int | None:
    from aqt.qt import QInputDialog

    from ...core.decks import pretty

    col = mw().col
    decks = [d for d in sorted(col.decks.all_names_and_ids(include_filtered=False), key=lambda d: d.name)]
    names = [pretty(d.name) for d in decks]
    name, ok = QInputDialog.getItem(mw(), "העברה לחפיסה", title, names, 0, False)
    return decks[names.index(name)].id if ok and name in names else None


@command("multi")
def multi(c: dict) -> None:
    """Several questions picked in the sidebar (Ctrl / Shift + click) – one action on all of them, each one
    undo step: move to a deck, a tag, a place, suspend, an exam / practice, delete (asks first)."""
    from aqt.operations.note import remove_notes
    from aqt.operations.scheduling import suspend_cards, unsuspend_cards
    from aqt.operations.tag import add_tags_to_notes
    from aqt.utils import askUser, getOnlyText, tooltip

    from ...core import events

    main = mw()
    col = main.col
    picked = [num(x) for x in (c.get("ids") or []) if num(x)]
    if not picked:
        return
    op = c.get("op")
    cids = _note_cards(picked)
    nids = list({col.get_card(x).nid for x in cids})
    n = len(nids)
    word = "שאלה אחת" if n == 1 else f"{n} שאלות"

    def after(text: str) -> Any:
        def done(_out: Any = None) -> None:
            tooltip(text, parent=main)
            run("SL2.handlers['multi-done'] && SL2.handlers['multi-done']();")
            events.emit("decks_changed")
        return done

    if op == "move":
        did = _pick_deck(f"לאיזו חפיסה להעביר {word}?")
        if did:
            move_deck({"deck": did, "ids": picked})
            run("SL2.handlers['multi-done'] && SL2.handlers['multi-done']();")
    elif op == "tag":
        tag = getOnlyText(f"איזו תגית להוסיף ל{word}? (כמה תגיות – ברווח)", parent=main, title="הוספת תגית").strip()
        if tag:
            add_tags_to_notes(parent=main, note_ids=nids, space_separated_tags=tag).success(
                after(f"נוספה התגית ל{word} (אפשר לבטל: Ctrl+Z)")).run_in_background()
    elif op == "place" and features.is_active("places"):
        from ...places.dialogs import pick_place

        pick_place(main, picked, "move")
    elif op == "suspend":
        all_suspended = all(col.get_card(x).queue == -1 for x in cids)
        fn = unsuspend_cards if all_suspended else suspend_cards
        fn(parent=main, card_ids=cids).success(
            after(("ההשהיה בוטלה ל" if all_suspended else "הושהו ") + word)).run_in_background()
    elif op in ("exam", "practice"):
        from ..bridge import dispatch

        dispatch({"a": "exam-cids", "cids": picked, "mode": op})
    elif op == "delete":
        if askUser(f"למחוק {word}? (אפשר לבטל אחר כך: עריכה ← בטל / Ctrl+Z)", parent=main, title="מחיקת שאלות"):
            remove_notes(parent=main, note_ids=nids).success(after(f"נמחקו {word} (אפשר לבטל: Ctrl+Z)")).run_in_background()


@command("suspend")
def suspend(c: dict) -> None:
    actions.toggle_suspend(num(c["id"]))
    show(pages.card_page(num(c["id"])), "card")


@command("full-editor")
def full_editor(c: dict) -> None:
    actions.full_editor(num(c["id"]))


@command("full-add")
def full_add(c: dict) -> None:
    """Anki's own add window – with the deck chosen here (2.0.28 opened it on Anki's last deck)."""
    actions.open_anki_add(num(c.get("deck")) or state.get("current_deck"))


# ---------------------------------------------------------------- adding many at once


_existing: dict[str, Any] = {"set": None}  # the collection's questions, read when the page opens


def _read(c: dict) -> tuple[list[dict], list[dict]]:
    from ...questions.quickadd import existing_questions, read

    if _existing["set"] is None:
        _existing["set"] = existing_questions(mw().col)
    return read(c.get("text", ""), c.get("sep") or "auto", _existing["set"], _resolver())


def _resolver():
    if features.is_active("places"):
        from ...places import store

        return store.resolve
    return None


def _analyzed(c: dict) -> list[dict]:
    return _read(c)[0]


def _remember(c: dict) -> None:
    """The choices of the form stay for the next time (separator, tags, type, exam)."""
    state.put("quick_prefs", {"sep": c.get("sep") or "auto", "tags": c.get("tags") or "",
                              "type": c.get("type") or "", "exam": bool(c.get("exam"))})


def _set_text(text: str, c: dict) -> None:
    """Write the text back into the box and redraw the preview."""
    import json

    run(f"var t=document.getElementById('sl2-qtext'); if(t){{t.value={json.dumps(text, ensure_ascii=False)};}}")
    quick_preview({**c, "text": text})


@command("quick")
def quick(c: dict) -> None:
    from ..pages.quick import quick_page

    _existing["set"] = None
    did = num(c.get("deck")) or state.get("current_deck") or mw().col.decks.get_current_id()
    show(quick_page(did, state.get("quick_prefs") or {}), "quick")


@command("quick-preview")
def quick_preview(c: dict) -> None:
    from ..pages.quick import preview_html

    items, skipped = _read(c)
    table, count = preview_html(items, skipped)
    run(pages.js_call("fill", "sl2-qprev", table))
    run(pages.js_call("fill", "sl2-qcount", count))
    run(f"var g=document.getElementById('sl2-qgo'); if(g) g.disabled={'false' if any(not i['dup'] for i in items) else 'true'};")


@command("quick-edit")
def quick_edit(c: dict) -> None:
    """A cell of the table was changed (or its row taken out): the text on the left follows."""
    from ...questions.quickadd import edit

    _set_text(edit(c.get("text", ""), c.get("sep") or "auto", num(c.get("row")), c.get("field") or "",
                   c.get("value") or "", _existing["set"], _resolver()), c)


@command("quick-file")
def quick_file(c: dict) -> None:
    """A list from a file (txt, md, csv, tsv) – it joins the text in the box."""
    from aqt.qt import QFileDialog
    from aqt.utils import showWarning

    from ...questions.quickadd import from_file

    path, _f = QFileDialog.getOpenFileName(mw(), "בחירת קובץ שאלות", "", "קובצי טקסט (*.txt *.md *.csv *.tsv);;כל הקבצים (*)")
    if not path:
        return
    try:
        with open(path, "rb") as f:
            new = from_file(path, f.read())
    except OSError as e:
        showWarning(f"לא ניתן לקרוא את הקובץ: {e}", parent=mw())
        return
    old = (c.get("text") or "").rstrip()
    _set_text((old + "\n\n" if old else "") + new, c)


@command("quick-add")
def quick_add(c: dict) -> None:
    from anki.collection import AddNoteRequest
    from aqt.utils import tooltip

    from ...places import store
    from ...questions.quickadd import notes, without

    main = mw()
    items = _analyzed(c)
    skip = {int(x) for x in (c.get("skip") or []) if str(x).isdigit()}
    keep = c.get("keep_rows")
    if keep is not None:  # the boxes ticked in the preview
        chosen = {int(x) for x in keep if str(x).isdigit()}
        items = [it for n, it in enumerate(items) if n in chosen or n >= 300]
    else:
        items = [it for n, it in enumerate(items) if n not in skip and not it["dup"]]
    if not items:
        tooltip("אין שאלות להוספה (כולן כבר קיימות או שהסימון הורד).", parent=main)
        return
    did = num(c.get("deck")) or main.col.decks.get_current_id()
    tag_list = (c.get("tags") or "").split()
    text = (c.get("place") or "").strip()
    default_place = None
    if text and features.is_active("places"):
        hit = store.resolve(text)
        if not hit or not hit[1]:
            tooltip("המקום לא זוהה – תקנו אותו או מחקו אותו", parent=main)
            return
        default_place = (hit[0], hit[1])  # for the questions that have no place of their own
    if c.get("exam") and features.is_active("exams"):
        from ...exams import center

        did = center.exam_deck_for(did)
    model = main.col.models.get(num(c.get("type"))) if num(c.get("type")) else None
    reqs = [AddNoteRequest(note=n, deck_id=did) for n in notes(items, tag_list, model, default_place)]
    main.col.add_notes(reqs)  # one undo step ("הוספת רשומות")
    _existing["set"] = None
    _remember(c)
    try:
        main.update_undo_actions()
    except Exception:
        pass
    run(pages.js_call("fill", "sl2-qdone", f"נוספו {len(reqs)} שאלות ✓"))
    # what was added leaves the text; what wasn't (repeats, unread lines) stays for the person to fix
    _set_text(without(c.get("text", ""), items), c)
    run("var t=document.getElementById('sl2-qtext'); if(t) t.focus();")
