"""The sidebar: the deck tree (with each deck's questions) and the books tree."""

from __future__ import annotations

from .. import data
from .common import E, _attrs, _badges, icon

# the guide line on the right of every open branch: a click on it closes that level
LEVEL = '<span class="lvl" data-act="collapse-level" title="סגירת הרמה הזו"></span>'

# what a deck can wear (the "צבע וסמל" window): colours, and icons from core/icons.py
COLOR_CHOICES = [("#c0392b", "אדום"), ("#d35400", "כתום"), ("#b7950b", "חרדל"), ("#27ae60", "ירוק"),
                 ("#16a085", "טורקיז"), ("#2980b9", "כחול"), ("#1f3a5f", "כחול כהה"), ("#8e44ad", "סגול"),
                 ("#a0522d", "חום"), ("#7f8c8d", "אפור")]
ICON_CHOICES = ["torah", "tablets", "gemara", "book", "scroll", "magen", "menorah", "candle", "kos", "shofar",
                "lulav", "yad", "temple", "crown", "pen", "tower", "star", "moon", "sun", "flame", "leaf", "flag",
                "place", "calendar"]


MANY_DECKS = 80  # with more decks than this, the tree starts closed (and remembers what was opened)
LAZY_DECK_TREE_THRESHOLD = 2000


def _count(nodes: list) -> int:
    return sum(1 + _count(n["children"]) for n in nodes)


def deck_tree_html(branch: int | None = None) -> str:
    from ..state import get

    closed = set(get("closed_decks", []))
    opened = set(get("open_decks", []))
    normal, filtered = data.deck_tree()
    from ...core.config import cfg

    lazy = cfg("lazy_deck_tree") and data._col().note_count() > LAZY_DECK_TREE_THRESHOLD
    open_by_default = not lazy and _count(normal) <= MANY_DECKS

    def contents(n: dict, depth: int, shown: bool) -> str:
        kids = "".join(node(c, depth + 1, shown) for c in n["children"])
        if not n["own"]:
            return kids
        return (f'{kids}<div class="cards" id="sl2-cards-{n["id"]}" {_attrs(own=n["own"])}>'
                f'{deck_cards_html(n["id"], n["own"]) if shown else ""}</div>')

    def node(n: dict, depth: int, shown: bool = True) -> str:
        has = bool(n["children"] or n["own"])
        key = str(n["id"])
        is_open = has and (key in opened or (open_by_default and key not in closed))
        deferred = lazy and has and not is_open
        kids = "" if deferred else contents(n, depth, shown and is_open)
        due = n["review"] + n["learn"]
        caret = (f'<button class="caret" data-act="toggle-deck" {_attrs(id=n["id"])} aria-label="פתיחה/סגירה">'
                 f'{"▾" if is_open else "▸"}</button>' if has else '<span class="caret"></span>')
        kind = "folder" if n["children"] else "deck"
        # a deck row takes questions dropped on it (moved to this deck); ＋ is always shown, ⋯ on hover.
        # Its own colour / icon (deck_colors), or its parent's
        st = n.get("style") or {}
        color = st.get("color", "")
        colored = (f' style="--deck-color:{E(color, quote=True)}" data-color="1"'
                   if color and color.startswith("#") and len(color) in (4, 7) else "")
        ic = st.get("icon") if st.get("icon") in ICON_CHOICES else kind
        row = (f'<div class="row deck {kind} dropdeck lvl{min(depth, 2)}" {_attrs(id=n["id"])}{colored}>{caret}'
               f'<button class="name" data-act="deck" {_attrs(id=n["id"])}>{icon(ic)}<span>{E(n["name"])}</span></button>'
               f'{_badges(due, n["new"])}'
               # three small numbers (new · learning · review) – shown by the "נקי" style instead of the badges
               f'<span class="nums"><i class="n" title="חדשות">{n["new"]}</i><i class="l" title="בלמידה">{n["learn"]}</i>'
               f'<i class="r" title="לחזרה">{n["review"]}</i></span>'
               f'<button class="mini add" data-act="add" {_attrs(deck=n["id"])} title="שאלה חדשה בחפיסה הזו" '
               f'aria-label="שאלה חדשה">{icon("plus")}</button>'
               f'<span class="hover"><button class="mini" data-act="deck-menu" {_attrs(id=n["id"])} title="עוד" aria-label="עוד">'
               f'{icon("more")}</button></span></div>')
        pending = f' id="sl2-deck-children-{key}" data-deferred="1"' if deferred else ""
        return (f'<div class="node {"open" if is_open else ""}" style="--d:{depth}">{row}'
                f'<div class="kids"{pending}>{LEVEL if has else ""}{kids}</div></div>')

    if branch is not None:
        pending_nodes = [(n, 0) for n in normal]
        while pending_nodes:
            n, depth = pending_nodes.pop()
            if n["id"] == branch:
                return contents(n, depth, True)
            pending_nodes.extend((child, depth + 1) for child in n["children"])
        return ""

    if not normal and not filtered:
        return '<p class="empty">אין עדיין חפיסות. "＋ חפיסה" למטה יוצר אחת.</p>'
    out = "".join(node(n, 0) for n in normal)
    if filtered:
        f_open = "filtered" not in closed and get("filtered_open", False)
        items = "".join(
            f'<div class="row deck filt" {_attrs(id=f["id"])}><span class="caret"></span>'
            f'<button class="name" data-act="deck" {_attrs(id=f["id"])}>{icon("filter")}<span>{E(f["name"])}</span></button>'
            f'{_badges(f["review"] + f["learn"], f["new"])}'
            f'<span class="hover"><button class="mini" data-act="deck-menu" {_attrs(id=f["id"])} aria-label="עוד">'
            f'{icon("more")}</button></span></div>' for f in filtered)
        out += (f'<div class="node fgroup {"open" if f_open else ""}" style="--d:0"><div class="row group">'
                f'<button class="caret" data-act="toggle-filtered">{"▾" if f_open else "▸"}</button>'
                f'<button class="name" data-act="toggle-filtered">חפיסות מסוננות <span class="muted">({len(filtered)})</span>'
                f'</button></div><div class="kids">{items}</div></div>')
    return out


SHOW = 40  # questions shown under a deck in the tree; the rest on the deck's page


def deck_cards_html(did: int, own: int | None = None) -> str:
    from ..state import get

    items = data.deck_cards(did, SHOW, get("side_sort", "added") or "added")
    if not items:
        return '<div class="q empty">אין שאלות ישירות בחפיסה הזו</div>'
    out = "".join(f'<button class="q" data-act="card" {_attrs(id=c["id"])} draggable="true">'
                  f'<span class="dot"></span>{E(c["q"])}</button>' for c in items)
    if own and own > len(items):
        out += (f'<button class="q more" data-act="deck" {_attrs(id=did)}>עוד {own - len(items)} שאלות – בדף החפיסה…</button>')
    return out


FAV_KEY = "sederLimudFavPlaces"  # in the collection (syncs): [[book, key], …] – key "" = the whole book


def favorites() -> list[tuple[str, str]]:
    from ...core.config import cfg

    if not cfg("books_favorites"):
        return []
    try:
        return [(str(b), str(k)) for b, k in (data._col().get_config(FAV_KEY, []) or [])]
    except Exception:
        return []


def set_favorite(book: str, key: str, on: bool) -> None:
    col = data._col()
    items = [[str(b), str(k)] for b, k in (col.get_config(FAV_KEY, []) or []) if (str(b), str(k)) != (book, key)]
    if on:
        items.append([book, key])
    col.set_config(FAV_KEY, items)


def star(book: str, key: str, favs: list) -> str:
    from ...core.config import cfg

    if not cfg("books_favorites"):
        return ""
    on = (book, key) in favs
    return (f'<button class="mini fav{" on" if on else ""}" data-act="fav" {_attrs(book=book, key=key)} '
            f'title="הספרים והמקומות שלי (בראש העץ)" aria-label="מועדף">{"★" if on else "☆"}</button>')


def favorites_html() -> str:
    """The starred books and places, at the top of the books tree."""
    from ...places import store

    lib = store.library()
    favs = favorites()
    rows = []
    for b, k in favs:
        if b not in lib.books or (k and lib.describe(b, k.split("..")[0]) is None):
            continue
        label = store.place_label(b, k) if k else lib.books[b].get("full", b)
        rows.append(f'<div class="row place drop" {_attrs(book=b, key=k)}><span class="caret"></span>'
                    f'<button class="name" data-act="place" {_attrs(book=b, key=k)} title="{E(label, quote=True)}">'
                    f'{E(label)}</button>{star(b, k, favs)}</div>')
    return '<div class="sec top">★ שלי</div>' + "".join(rows) if rows else ""


def books_html() -> str:
    """The books: a place search (also ranges), the books that have questions, and every book
    by section (closed) – so a question can be added in any book."""
    from ...places import store, tags

    lib = store.library()
    favs = favorites()
    count: dict[str, int] = {}
    for t, in data._col().db.all("select tags from notes where tags like ?", f"%{tags.PREFIX}%"):
        for b in {b for b, _k in tags.places_of(t.split())}:
            count[b] = count.get(b, 0) + 1

    def book_row(b: dict, n: int, where: str) -> str:
        add = (f'<button class="mini" data-act="add" {_attrs(book=b["id"], key="")} title="שאלה חדשה בספר הזה">＋</button>')
        target = "sl2-book-" + where + "-" + b["id"]
        return (f'<div class="node" style="--d:0"><div class="row place" {_attrs(book=b["id"], key="")}>'
                f'<button class="caret" data-act="open-book" {_attrs(book=b["id"], target=target, full=int(where == "all"))}>▸</button>'
                f'<button class="name" data-act="place" {_attrs(book=b["id"], key="")}>{E(b["he"])}</button>'
                f'{star(b["id"], "", favs)}{add}<span class="cnt">{n or ""}</span></div>'
                f'<div class="kids" id="sl2-book-{where}-{E(b["id"])}"></div></div>')
        # (the book's parts are loaded into its kids box when it opens: book_children_html, which starts with LEVEL)

    # the place search, with ⊟ (closing the whole books tree) beside it – as ⊟ sits in the decks' head
    out = ['<div class="bookshead"><label class="placefind">' + icon("search") +
           '<input id="sl2-pfind" placeholder="מקום או טווח: יו״ד כ״ג–ע״ד, משנה ברכות א ב" aria-label="חיפוש מקום"></label>'
           '<button class="mini collapse-all" data-act="collapse-all" title="סגירת כל העץ" aria-label="סגירת כל העץ">⊟</button></div>']
    out.append(f'<div id="sl2-favs">{favorites_html()}</div>')
    mine, sec, grp = [], None, None
    for b in lib.index:
        n = count.get(b["id"], 0)
        if not n:
            continue
        if b["sec_he"] != sec:
            sec, grp = b["sec_he"], None
            mine.append(f'<div class="sec">{E(sec)}</div>')
        if b.get("grp") and b["grp"] != grp:
            grp = b["grp"]
            mine.append(f'<div class="grp">{E(grp)}</div>')
        mine.append(book_row(b, n, "mine"))
    out.append('<div class="sec top">הספרים שלי</div>' + ("".join(mine) if mine else
               '<p class="empty">עדיין אין שאלות עם מקום. פתחו ספר למטה ולחצו ＋ כדי להוסיף בו שאלה.</p>'))
    out.append('<div class="sec top">כל הספרים</div>')
    sections: dict[str, list[dict]] = {}
    for b in lib.index:
        sections.setdefault(b["sec_he"], []).append(b)
    for name, books in sections.items():
        rows, grp = [], None
        for b in books:
            if b.get("grp") and b["grp"] != grp:
                grp = b["grp"]
                rows.append(f'<div class="grp">{E(grp)}</div>')
            rows.append(book_row(b, count.get(b["id"], 0), "all"))
        out.append(f'<div class="node section"><div class="row"><button class="caret" data-act="toggle">▸</button>'
                   f'<button class="name" data-act="toggle-sec">{E(name)}</button><span class="cnt">{len(books)}</span></div>'
                   f'<div class="kids">{LEVEL}{"".join(rows)}</div></div>')
    return "".join(out)


def seif_book(book: str) -> bool:
    """The Shulchan Aruch is shown down to the seifim (books_tree_seifim), the rest down to the siman / daf / perek."""
    from ...core.config import cfg

    return book.startswith("shulchan_arukh") and bool(cfg("books_tree_seifim"))


def part_children_html(book: str, key: str) -> str:
    """The seifim of one siman (loaded when it opens), each with ＋ and a place to drop a question."""
    from ...places import store

    lib = store.library()
    path = lib.path(book, key) or []
    if not path:
        return ""
    depth = len(path) + 1
    favs = favorites()
    out = [LEVEL]
    for c in path[-1].get("c", []):
        out.append(f'<div class="node" style="--d:{depth}"><div class="row place drop" {_attrs(book=book, key=c["k"])}>'
                   f'<button class="caret"></button>'
                   f'<button class="name" data-act="place" {_attrs(book=book, key=c["k"])} '
                   f'title="{E(lib.place_label(book, c["k"]), quote=True)}">{E(c["f"])}</button>'
                   f'{star(book, c["k"], favs)}'
                   f'<button class="mini" data-act="add" {_attrs(book=book, key=c["k"])} title="שאלה חדשה כאן">＋</button>'
                   f'</div></div>')
    return "".join(out)


def _unit_or_above(n: dict) -> bool:
    """A part shown in the books tree even without questions: the divisions above (הלכות…, פרשה, פרק of the
    Gemara – no number of their own) and the unit itself – siman / daf / perek. Below it (seif, amud, pasuk,
    mishna, halacha) only where there are questions."""
    import re

    if not n.get("s"):
        return True
    k = str(n.get("k", ""))
    return ":" not in k and not re.match(r"^\d+[ab]$", k)


def book_children_html(book: str, full: bool = False) -> str:
    """A book's tree with the questions inside: every division down to the siman / daf / perek
    (הלכות › סימן, פרק › דף, פרשה › פרק…), each with ＋, and below that only the parts that have
    questions. (full is kept for the callers; the whole structure is shown either way.)"""
    from ...places import store, tags

    lib = store.library()
    col = data._col()
    sets: dict[str, set[int]] = {}
    for nid, t in col.db.all("select id, tags from notes where tags like ?", f"%{tags.PREFIX}{book}::%"):
        for b, k in tags.places_of(t.split()):
            if b == book:
                for kk in lib.expand(book, k):
                    sets.setdefault(kk, set()).add(nid)
    questions: dict[int, tuple[int, str]] = {}
    if sets:
        all_nids = set().union(*sets.values())
        for cid, nid, flds in col.db.all(
                f"select c.id, n.id, n.flds from cards c join notes n on n.id = c.nid where c.ord = 0 and n.id in "
                f"({','.join(map(str, all_nids))})"):
            questions[nid] = (cid, data.plain((flds or "").split("\x1f")[0], 80) or "(ללא שאלה)")

    def under(n: dict) -> set[int]:
        s = set(sets.get(n["k"], ()))
        for c in n.get("c", []):
            s |= under(c)
        return s

    lazy_parts = seif_book(book)
    favs = favorites()

    def node(n: dict, depth: int, force: bool = False) -> str:
        """force: shown even without questions (the seifim of a Shulchan Aruch siman that has questions)."""
        found = under(n)
        if not found and not _unit_or_above(n) and not force:
            return ""
        if lazy_parts and n.get("c") and _unit_or_above(n) and n.get("s") and not found:
            # a siman of the Shulchan Aruch with no questions: its seifim load when it opens (open-part)
            box = f"sl2-part-{book}-{n['k']}"
            return (f'<div class="node" style="--d:{depth}"><div class="row place drop" {_attrs(book=book, key=n["k"])}>'
                    f'<button class="caret" data-act="open-part" {_attrs(book=book, key=n["k"], target=box)}>▸</button>'
                    f'<button class="name" data-act="place" {_attrs(book=book, key=n["k"])} '
                    f'title="{E(lib.place_label(book, n["k"]), quote=True)}">{E(n["f"])}</button>'
                    f'{star(book, n["k"], favs)}'
                    f'<button class="mini" data-act="add" {_attrs(book=book, key=n["k"])} title="שאלה חדשה כאן">＋</button>'
                    f'<span class="cnt"></span></div><div class="kids" id="{E(box, quote=True)}"></div></div>')
        all_kids = lazy_parts and bool(n.get("s")) and _unit_or_above(n)
        kids = "".join(node(c, depth + 1, all_kids) for c in n.get("c", []))
        own = sets.get(n["k"], set())
        qs = "".join(
            f'<button class="q" data-act="card" draggable="true" {_attrs(id=questions[nid][0], book=book, key=n["k"])}>'
            f'{E(questions[nid][1])}</button>' for nid in sorted(own) if nid in questions)
        has = bool(kids or qs)
        return (f'<div class="node" style="--d:{depth}"><div class="row place drop" {_attrs(book=book, key=n["k"])}>'
                f'<button class="caret" data-act="toggle">{"▸" if has else ""}</button>'
                f'<button class="name" data-act="place" {_attrs(book=book, key=n["k"])} '
                f'title="{E(lib.place_label(book, n["k"]), quote=True)}">{E(n["f"])}</button>'
                f'{star(book, n["k"], favs)}'
                f'<button class="mini" data-act="add" {_attrs(book=book, key=n["k"])} title="שאלה חדשה כאן">＋</button>'
                f'<span class="cnt">{len(found) or ""}</span></div>'
                f'<div class="kids">{LEVEL if has else ""}{kids}<div class="qs">{qs}</div></div></div>')

    return LEVEL + "".join(node(n, 1) for n in lib.tree(book))

