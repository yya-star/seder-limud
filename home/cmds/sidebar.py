"""The sidebar: decks / books, opening branches, and the look."""

from __future__ import annotations

from ...core.ui import menu as styled_menu
from ..bridge import command, mw, num, run
from .. import pages, state




@command("side")
def side(c: dict) -> None:
    mode = "books" if c.get("mode") == "books" else "decks"
    state.put("side_mode", mode)
    if mode == "books":
        run(pages.js_call("fill", "sl2-books", pages.books_html()))
    run(pages.js_call("sideMode", mode))


@command("deck-cards")
def deck_cards(c: dict) -> None:
    run(pages.js_call("fill", f"sl2-cards-{num(c['id'])}", pages.deck_cards_html(num(c["id"]), num(c.get("own")) or None)))


@command("deck-branch")
def deck_branch(c: dict) -> None:
    did = num(c.get("id"))
    run(pages.js_call("fillDeckBranch", did, pages.deck_tree_html(branch=did)))


@command("open-book")
def open_book(c: dict) -> None:
    target = c.get("target") or f"sl2-book-mine-{c['book']}"
    run(pages.js_call("fill", target, pages.book_children_html(c["book"], full=str(c.get("full")) == "1")))


@command("fav")
def fav(c: dict) -> None:
    from ..pages import sidebar as sb

    if c.get("book"):
        sb.set_favorite(str(c["book"]), str(c.get("key") or ""), bool(c.get("on")))
        run(pages.js_call("fill", "sl2-favs", sb.favorites_html()))


@command("open-part")
def open_part(c: dict) -> None:
    """The seifim of a siman of the Shulchan Aruch, the first time it opens."""
    from ..pages.sidebar import part_children_html

    if c.get("target") and c.get("book") and c.get("key"):
        run(pages.js_call("fill", c["target"], part_children_html(c["book"], c["key"])))


@command("place-find")
def place_find(c: dict) -> None:
    """A place (or range) typed in the books tree → its page."""
    from aqt.utils import tooltip

    from ...places import store
    from ..bridge import dispatch

    hit = store.resolve(c.get("text", "")) if (c.get("text") or "").strip() else None
    if not hit:
        tooltip("המקום לא זוהה. אפשר לכתוב למשל: יו״ד כ״ג–ע״ד, משנה ברכות א ב, ברכות ב.", parent=mw())
        return
    dispatch({"a": "place", "book": hit[0], "key": hit[1] or ""})


@command("toggle-deck")
def toggle_deck(c: dict) -> None:
    closed = set(state.get("closed_decks", []))
    closed.symmetric_difference_update({str(c["id"])})
    state.put("closed_decks", sorted(closed))


@command("deck-open")
def deck_open(c: dict) -> None:
    """Remember which decks were explicitly opened or closed."""
    key = str(c["id"])
    closed = set(state.get("closed_decks", []))
    opened = set(state.get("open_decks", []))
    if c.get("open"):
        closed.discard(key)
        opened.add(key)
    else:
        closed.add(key)
        opened.discard(key)
    state.put("closed_decks", sorted(closed))
    state.put("open_decks", sorted(opened))


@command("collapse-decks")
def collapse_decks(c: dict) -> None:
    """⊟: the whole deck tree closed (remembered, like closing each one)."""
    ids = {str(x) for x in (c.get("ids") or [])}
    state.put("closed_decks", sorted(set(state.get("closed_decks", [])) | ids))
    state.put("open_decks", [])
    state.put("filtered_open", False)


@command("side-sort")
def side_sort(c: dict) -> None:
    """⇅: how the questions under each deck are sorted – by adding, newest, א–ב, or by a field chosen
    from the fields of the question types in use."""
    from aqt.qt import QCursor

    from ..pages.frame import SORTS

    if c.get("sort"):
        _set_sort(str(c["sort"]))
        return
    col = mw().col
    cur = state.get("side_sort", "added") or "added"
    m = styled_menu(mw())
    for key, text in SORTS:
        a = m.addAction(("✓  " if key == cur else "     ") + text)
        a.triggered.connect(lambda _c=False, k=key: _set_sort(k))
    used = {mid for mid, in col.db.all("select distinct mid from notes")}
    names: list[str] = []
    for mid in used:
        for f in (col.models.get(mid) or {}).get("flds", []):
            if f["name"] not in names:
                names.append(f["name"])
    if names:
        sub = m.addMenu("לפי שדה…")
        for name in names[:60]:
            key = "field:" + name
            a = sub.addAction(("✓  " if key == cur else "     ") + name)
            a.triggered.connect(lambda _c=False, k=key: _set_sort(k))
    m.exec(QCursor.pos())


def _set_sort(key: str) -> None:
    state.put("side_sort", key)
    run(pages.js_call("fill", "sl2-decks", pages.deck_tree_html()))


@command("side-width")
def side_width(c: dict) -> None:
    from ..pages.frame import SIDE_MAX, SIDE_MIN

    w = num(c.get("w"))
    state.put("side_width", max(SIDE_MIN, min(SIDE_MAX, w)) if w else 0)


@command("toggle-filtered")
def toggle_filtered(c: dict) -> None:
    state.put("filtered_open", bool(c.get("open")))


@command("look")
def look(c: dict) -> None:
    from aqt.qt import QCursor

    from ...theme.looks import apply_look
    from .. import theme_class

    cur = theme_class()
    m = styled_menu(mw())
    from ...theme.looks import NAMES

    for key, name, desc in NAMES:
        text = f"{name} – {desc}"
        act = m.addAction(("✓  " if key == cur else "     ") + text)
        act.triggered.connect(lambda _c=False, k=key: apply_look(k))
    from ...core.config import DEFAULTS, cfg, set_cfg

    if "home_style" in DEFAULTS:
        from ...theme import HOME_STYLES

        m.addSeparator()
        sub = m.addMenu("סגנון דף הבית")
        cur_style = cfg("home_style") or "default"

        def set_style(k: str) -> None:
            set_cfg("home_style", k)
            if mw().state == "deckBrowser":
                mw().deckBrowser.refresh()

        for key, text in HOME_STYLES:
            a = sub.addAction(("✓  " if key == cur_style else "     ") + text)
            a.triggered.connect(lambda _c=False, k=key: set_style(k))
    m.exec(QCursor.pos())
