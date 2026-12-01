"""Opening pages."""

from __future__ import annotations

import time

from ..bridge import command, mw, num, run, show
from .. import pages, state


@command("dash")
def dash(c: dict) -> None:
    show(pages.dashboard(force_overview=c.get("detail") == "1"), "dash")


@command("deck")
def deck(c: dict) -> None:
    show(pages.deck_page(num(c["id"])), "deck")
    did = num(c["id"])
    state.put("current_deck", did)
    state.put("recent_decks", [did] + [i for i in state.get("recent_decks", []) if i != did][:7])
    # an exam / custom study opens on it – if it was chosen after the exam page was last opened
    state.put("focus", {"kind": "deck", "id": num(c["id"]), "at": time.time()})


@command("card")
def card(c: dict) -> None:
    show(pages.card_page(num(c["id"]), c.get("mode") or ""), "card")


@command("place")
def place(c: dict) -> None:
    show(pages.place_page(c["book"], c.get("key", "")), "place")
    state.put("focus", {"kind": "place", "book": c["book"], "key": c.get("key", ""), "at": time.time()})


def _blank_place(c: dict) -> bool:
    """A question added from a deck (its page, its ＋): no place carried over from last time."""
    from ...core.config import cfg

    return bool(c.get("deck")) and not c.get("book") and bool(cfg("add_from_deck_no_place"))


def _place_text(c: dict) -> tuple[str, str]:
    """The place the page was asked for ("add a question here" on a place), else the last one used."""
    if c.get("book") and c.get("key"):
        from ...places import store

        label = store.place_label(c["book"], c["key"])
        return label.replace("שולחן ערוך, ", ""), label
    if state.get("add_keep", True) and not _blank_place(c):
        text, label = state.get("add_place", ["", ""])
        return text, label
    return "", ""


@command("add")
def add(c: dict) -> None:
    """A new question: on the add-on's own page, in Anki's editor inside the home screen, or in
    Anki's editor in a window – by the setting add_open_with (a command can ask for the page)."""
    from ...core.config import cfg

    how = "page" if c.get("page") else (cfg("add_open_with") or "page")
    if how == "editor":
        add_editor(c)
        return
    did = num(c.get("deck")) or state.get("current_deck") or mw().col.decks.get_current_id()
    text, label = _place_text(c)
    if how == "window":
        from ...questions import addwindow

        addwindow.open_add_window(did, text, blank=_blank_place(c))
        return
    show(pages.add_page(did, text, label), "add")


@command("add-editor")
def add_editor(c: dict) -> None:
    """Anki's editor in place of the add page, inside the home screen."""
    from ...questions import addwindow

    did = num(c.get("deck")) or state.get("current_deck") or mw().col.decks.get_current_id()
    state.put("view", {"a": "add", "editor": 1, "deck": did})
    show(pages.embed_page(), "add-embed")
    addwindow.open_embedded(did, _place_text(c)[0], blank=_blank_place(c))


@command("place-read")
def place_read(c: dict) -> None:
    show(pages.reader_page(c["book"], c.get("key", "")), "place-read")


@command("qfrom")
def question_from(c: dict) -> None:
    """"שאלה מזה": a new question in the same place as the card, the marked text already in its answer."""
    from .. import actions

    actions.question_from(num(c.get("cid")), str(c.get("text") or ""))


@command("studied")
def studied(c: dict) -> None:
    show(pages.studied_page(c.get("date", "")), "studied")


@command("search")
def search(c: dict) -> None:
    show(pages.search_page(c.get("text", "")), "search")


@command("month")
def month(c: dict) -> None:
    run(pages.js_call("fill", "sl2-activity", pages.month_html(num(c.get("offset")))))


@command("activity-view")
def activity_view(c: dict) -> None:
    from ...core.config import cfg, set_cfg

    set_cfg("dash_activity_view", "calendar" if cfg("dash_activity_view") == "heatmap" else "heatmap")
    show(pages.dashboard(force_overview=(state.get("view") or {}).get("detail") == "1"), "dash")


@command("welcome-look")
def welcome_look(c: dict) -> None:
    from ...theme.looks import apply_look

    state.put("welcome_done", True)
    state.put("tour_pending", True)
    state.put("view", {"a": "dash"})
    apply_look(c.get("look") or "quiet")  # redraws the home screen; the tour starts after


@command("welcome-skip")
def welcome_skip(c: dict) -> None:
    state.put("welcome_done", True)
    show(pages.dashboard(), "dash")


@command("tour")
def tour(c: dict) -> None:
    run("SL2.tour && SL2.tour();")


@command("library")
def library_view(c: dict) -> None:
    from ..pages.layouts import library
    show(library(num(c.get("id")), c.get("tab") or "decks"), "library")


@command("palette")
def palette(c: dict) -> None:
    """(2.0.35) Ctrl+K: the decks and the actions, for the page to filter as one types (layouts.js)."""
    import json

    from ...core.config import cfg
    from ...core.features import is_active
    from .. import data

    if not cfg("command_palette"):
        return
    items = [{"a": "study-all", "t": "לימוד יומי", "k": "פעולה"}, {"a": "add", "t": "שאלה חדשה", "k": "פעולה"},
             {"a": "dash", "t": "דף הבית – הסקירה", "k": "פעולה", "detail": "1"},
             {"a": "library", "t": "ספרייה", "k": "פעולה"}, {"a": "anki-browse", "t": "הדפדפן של אנקי", "k": "פעולה"},
             {"a": "settings", "t": "הגדרות התוסף", "k": "פעולה"}, {"a": "sync", "t": "סנכרון", "k": "פעולה"}]
    if is_active("exams"):
        items += [{"a": "exams", "t": "מבחן ותרגול", "k": "פעולה"}, {"a": "study", "t": "לימוד מותאם", "k": "פעולה"}]
    if is_active("data"):
        items.append({"a": "backup", "t": "גיבוי מלא עכשיו", "k": "פעולה"})

    def walk(n: dict) -> None:
        items.append({"a": "deck", "id": n["id"], "t": n["full"].replace("::", " › "), "k": "חפיסה",
                      "due": n["new"] + n["learn"] + n["review"]})
        for ch in n["children"]:
            walk(ch)

    for n in data.deck_tree()[0]:
        walk(n)
    run(f"window.SL2 && SL2.palette && SL2.palette({json.dumps(items, ensure_ascii=False)});")


@command("library-search")
def library_search(c: dict) -> None:
    """(2.0.35) The library's search: the tiles of every deck whose name has the text."""
    from ..pages.layouts import library_results

    text = (c.get("q") or "").strip()
    run(pages.js_call("fill", "sl2-lresults", library_results(text) if len(text) >= 2 else ""))


@command("lib-pin")
def lib_pin(c: dict) -> None:
    """★ on a library tile: in / out of "מועדפים" (the same list as "שמור להמשך" on a deck page)."""
    from .. import views

    did = num(c["id"])
    pins = state.get("pinned_decks", []) or []
    state.put("pinned_decks", [i for i in pins if i != did] if did in pins else pins + [did])
    show(views.current_page([]), "library")


@command("workspace-page")
def workspace_page(c: dict) -> None:
    from ..pages.layouts import deck_workspace
    from ...core.config import cfg
    run(pages.js_call("fill", "sl2-work", deck_workspace(num(c["id"]), cfg("deck_view"), max(0, num(c.get("page"))),
                                                         c.get("q") or "")))


@command("workspace-detail")
def workspace_detail(c: dict) -> None:
    run(pages.js_call("fill", "sl2-detail", pages.card_page(num(c["id"]), "edit")))


@command("sidebar-hidden")
def sidebar_hidden(c: dict) -> None:
    state.put("sidebar_hidden", bool(c.get("hidden")))


@command("pin-deck")
def pin_deck(c: dict) -> None:
    did = num(c["id"])
    pins = state.get("pinned_decks", [])
    state.put("pinned_decks", [i for i in pins if i != did] if did in pins else pins + [did])
    show(pages.deck_page(did), "deck")
