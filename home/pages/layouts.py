"""Optional home and deck layouts: the library (start_view = library), the deck table (start_view = table),
the daily page, and the deck page as a desk / notebook. The numbers come from data.py; actions are the usual
commands (data-act), so every layout keeps the same behaviour."""
from __future__ import annotations

import datetime as dt

from .. import data, state
from .common import E, _attrs, icon
from ...core.text import plain


def button(action, label, **attrs):
    return f'<button class="small" data-act="{action}" {_attrs(**attrs)}>{E(label)}</button>'


def _when(stamp: int) -> str:
    return dt.datetime.fromtimestamp(stamp / 1000).strftime("%d/%m/%Y") if stamp else "טרם נלמדה"


def _deck_icon(n: dict) -> str:
    from .sidebar import ICON_CHOICES

    st = n.get("style") or {}
    return st.get("icon") if st.get("icon") in ICON_CHOICES else ("folder" if n["children"] else "deck")


def _color(n: dict) -> str:
    c = (n.get("style") or {}).get("color", "")
    return f' style="--deck-color:{E(c, quote=True)}" data-color="1"' if c.startswith("#") and len(c) in (4, 7) else ""


def _shelf(n: dict, pinned: set, done: dict) -> str:
    """A deck as a tile: its icon and colour, what waits today, when it was last studied (2.0.52: no bar),
    and ★ to keep it in "מועדפים". The tile opens the deck (or its level, if it has sub-decks)."""
    due = n["new"] + n["learn"] + n["review"]
    act = "library" if n["children"] else "deck"
    on = n["id"] in pinned
    extra = f" · {n['new']} חדשות" if n["new"] else ""
    return (f'<div class="tile shelf" data-name="{E(n["full"].lower(), quote=True)}"{_color(n)}>'
            f'<button class="shelf-open" data-act="{act}" {_attrs(id=n["id"])} title="{E(n["full"], quote=True)}">'
            f'{icon(_deck_icon(n))}<b>{E(n["name"])}</b>'
            f'<span>{due} ממתינות היום{extra}</span>'
            f'<small>{_when(n.get("last_review", 0))}</small></button>'
            f'<button class="shelf-star{" on" if on else ""}" data-act="lib-pin" {_attrs(id=n["id"])} '
            f'aria-pressed="{str(on).lower()}" title="{"הוצאה מהמועדפים" if on else "הוספה למועדפים"}">★</button></div>')


def _find(nodes: list[dict], did: int) -> list[dict]:
    """The chain of decks from the top to did (empty if not found)."""
    for n in nodes:
        if n["id"] == did:
            return [n]
        chain = _find(n["children"], did)
        if chain:
            return [n] + chain
    return []


def library(parent=0, tab="decks"):
    """(2.0.35) The library: a search over every deck, "המשך ללמוד" (recent), "מועדפים" (★), and the shelves of the
    current level with a path back; a second shelf of the books (questions by place in the books)."""
    from ...core.features import is_active

    places = is_active("places")
    tabs = (f'<nav class="lib-tabs" role="tablist">'
            f'<button role="tab" class="{"on" if tab != "books" else ""}" data-act="library" data-tab="decks">חפיסות</button>'
            f'<button role="tab" class="{"on" if tab == "books" else ""}" data-act="library" data-tab="books">ספרים</button>'
            f'</nav>' if places else "")
    search = ('<label class="lib-search">' + icon("search") +
              '<input id="sl2-lsearch" placeholder="חיפוש חפיסה בכל הרמות…" aria-label="חיפוש חפיסה"></label>')
    head = (f'<div class="library-heading"><h1>ספרייה</h1>{tabs}<span class="grow"></span>'
            f'{button("dash", "סקירת לימוד", detail=1)}</div>{search}<div id="sl2-lresults" class="shelves" hidden></div>')
    if tab == "books" and places:
        return f'<section class="page library-page" id="sl2-library">{head}{_books()}</section>'
    roots, filtered = data.deck_tree()
    nodes = roots + filtered
    data.with_last_review(nodes)
    pinned = set(state.get("pinned_decks", []) or [])
    done = data.done_today_by_deck()
    path = _find(nodes, parent) if parent else []
    level = path[-1]["children"] if path else nodes
    crumbs = [button("library", "כל החפיסות")] + [button("library", n["name"], id=n["id"]) for n in path]
    parts = []
    if not path:
        by_id: dict[int, dict] = {}

        def index(ns: list[dict]) -> None:
            for n in ns:
                by_id[n["id"]] = n
                index(n["children"])

        index(nodes)
        recent = [by_id[i] for i in (state.get("recent_decks", []) or []) if i in by_id][:6]
        favs = [by_id[i] for i in pinned if i in by_id]
        if recent:
            parts.append(f'<h2>המשך ללמוד</h2><div class="shelves recent">{"".join(_shelf(n, pinned, done) for n in recent)}</div>')
        if favs:
            parts.append(f'<h2>מועדפים</h2><div class="shelves favs">{"".join(_shelf(n, pinned, done) for n in favs)}</div>')
        parts.append("<h2>כל החפיסות</h2>")
    else:
        top = path[-1]
        # (2.0.53) the deck's actions in a box of their own, apart from the decks under it (a heading of their own)
        parts.append(f'<div class="lib-level"><b>{E(top["name"])}</b>'
                     f'<div class="lib-actions" role="group" aria-label="פעולות">'
                     f'{button("deck", "פתיחת החפיסה", id=top["id"])}{button("study-deck", "לימוד החפיסה", id=top["id"])}'
                     f'</div></div><h2 class="lib-sub">החפיסות שבתוכה</h2>')
    shelves = "".join(_shelf(n, pinned, done) for n in level) or '<p class="muted">אין חפיסות כאן.</p>'
    return (f'<section class="page library-page" id="sl2-library">{head}<nav class="lib-path">{" ‹ ".join(crumbs)}</nav>'
            f'{"".join(parts)}<div class="shelves">{shelves}</div></section>')


def library_results(text: str) -> str:
    """The search: every deck whose name (at any level) has the text, as tiles."""
    found = data.find_decks(text)
    if not found:
        return '<p class="muted">לא נמצאה חפיסה בשם הזה.</p>'
    data.with_last_review(found)
    pinned = set(state.get("pinned_decks", []) or [])
    done = data.done_today_by_deck()
    return "".join(_shelf(n, pinned, done) for n in found)


def _books() -> str:
    """The books that have questions (by how many), and the places marked ★ in the books tree."""
    from ...places import store
    from .sidebar import favorites

    lib = store.library()
    counts = data.book_counts()
    favs = favorites()
    tiles = []
    for b, key in favs:
        info = lib.books.get(b) or {}
        label = store.place_label(b, key) if key else info.get("he", b)
        tiles.append(f'<div class="tile shelf book fav"><button class="shelf-open" data-act="place" {_attrs(book=b, key=key)}>'
                     f'{icon("book")}<b>{E(label)}</b><span>★ מועדף</span></button></div>')
    for b, n in sorted(counts.items(), key=lambda x: -x[1]):
        info = lib.books.get(b) or {}
        tiles.append(f'<div class="tile shelf book" data-name="{E(info.get("he", b).lower(), quote=True)}">'
                     f'<button class="shelf-open" data-act="place" {_attrs(book=b, key="")}>{icon("book")}'
                     f'<b>{E(info.get("he", b))}</b><span>{n} שאלות</span></button></div>')
    return (f'<h2>ספרים</h2><div class="shelves books">{"".join(tiles)}</div>' if tiles else
            '<p class="muted">עוד אין שאלות עם מקום בספרים. מוסיפים מקום בשדה "מקור" בהוספת שאלה.</p>')


def deck_table() -> str:
    """(2.0.35) The deck table (start_view = table, "שולחן עבודה"): every deck in one dense table – the numbers,
    when it was last studied, and quick actions; sort by a column, filter by name, fold a branch (layouts.js)."""
    roots, _filtered = data.deck_tree()
    data.with_last_review(roots)
    rows = []

    def walk(n: dict, depth: int, parent: int) -> None:
        due = n["new"] + n["learn"] + n["review"]
        caret = (f'<button class="caret" data-act="table-fold" {_attrs(id=n["id"])} aria-label="קיפול">▾</button>'
                 if n["children"] else '<span class="caret"></span>')
        rows.append(
            f'<tr data-id="{n["id"]}" data-parent="{parent}" data-depth="{depth}" data-name="{E(n["full"].lower(), quote=True)}" '
            f'data-due="{due}" data-new="{n["new"]}" data-learn="{n["learn"]}" data-review="{n["review"]}" '
            f'data-total="{n["own"]}" data-last="{n["last_review"]}"{_color(n)}>'
            f'<td class="tname" style="--d:{depth}">{caret}<button class="name" data-act="deck" {_attrs(id=n["id"])} '
            f'title="{E(n["full"], quote=True)}">{icon(_deck_icon(n))}<span>{E(n["name"])}</span></button></td>'
            f'<td class="n">{n["new"] or ""}</td><td class="l">{n["learn"] or ""}</td><td class="r">{n["review"] or ""}</td>'
            f'<td class="t">{n["own"] or ""}</td><td class="d">{_when(n["last_review"]) if n["last_review"] else ""}</td>'
            f'<td class="acts"><button class="mini" data-act="study-deck" {_attrs(id=n["id"])} title="לימוד" '
            f'aria-label="לימוד">{icon("play")}</button><button class="mini" data-act="add" {_attrs(deck=n["id"])} '
            f'title="שאלה חדשה" aria-label="שאלה חדשה">{icon("plus")}</button>'
            f'<button class="mini" data-act="deck-menu" {_attrs(id=n["id"])} title="עוד" aria-label="עוד">{icon("more")}</button></td></tr>')
        for c in n["children"]:
            walk(c, depth + 1, n["id"])

    for n in roots:
        walk(n, 0, 0)
    totals = data.due_totals(data.due_tree())
    cols = (("name", "חפיסה"), ("new", "חדשות"), ("learn", "בלמידה"), ("review", "לחזרה"), ("total", "שאלות"),
            ("last", "נלמדה"))
    head = "".join(f'<th><button class="sortby" data-sort="{k}">{E(t)}</button></th>' for k, t in cols) + "<th></th>"
    return (f'<section class="page deck-table-page"><div class="ws-tools">'
            f'<button class="primary" data-act="study-all">{icon("play")} לימוד יומי · {totals["total"]}</button>'
            f'<label class="lib-search">{icon("search")}<input id="sl2-tfilter" placeholder="סינון לפי שם…" '
            f'aria-label="סינון חפיסות"></label>'
            f'<label class="check"><input type="checkbox" id="sl2-tdue"> רק עם ממתינות</label>'
            f'<span class="grow"></span><button class="small" data-act="table-order" title="חזרה לסדר העץ">סדר העץ</button>'
            f'{button("dash", "סקירה", detail=1)}</div>'
            f'<table class="deck-table"><thead><tr>{head}</tr></thead><tbody>{"".join(rows)}</tbody></table></section>')


def daily():
    col = data._col()
    recent = state.get("recent_decks", []) or []
    pinned = state.get("pinned_decks", []) or []
    def links(ids):
        return " ".join(button("deck", name, id=i) for i in ids if (name := col.decks.name_if_exists(i)))
    due = data.decks_due(data.due_tree())
    due_links = " ".join(button("study-deck", f'{d["name"]} · {d["new"]+d["learn"]+d["review"]}', id=d["id"]) for d in due)
    last = next((i for i in recent if col.decks.name_if_exists(i)), None)
    resume = button("deck", "המשך בחפיסה האחרונה", id=last) if last else button("study-all", "לימוד יומי")
    return (f'<section class="page daily"><h1>היום שלי</h1>{resume}'
            f'<section class="card"><h2>ממתינות היום</h2>{due_links or "אין שאלות ממתינות"}</section>'
            f'<section class="card"><h2>נפתחו לאחרונה</h2>{links(recent) or "כאן יופיעו חפיסות שפתחת"}</section>'
            f'<section class="card"><h2>שמורות להמשך</h2>{links(pinned) or "אפשר לשמור חפיסה מתוך דף החפיסה"}</section></section>')


def deck_workspace(did, mode, page=0, text=""):
    from .reader import sides
    from .card import card_page
    col = data._col()
    size = 24
    rows = data.workspace_rows(did, size + 1, page * size, text)
    index, entries = [], []
    for cid, nid in rows[:size]:
        note = col.get_note(nid)
        label = plain(note.fields[0], 100) or "שאלה"
        index.append(button("workspace-pick", label, id=cid))
        if mode == "notebook":
            question, answer = sides(note)
            entries.append(f'<article id="entry-{cid}" class="paper"><div>{question}</div>'
                           f'<details><summary>תשובה</summary>{answer}</details>{button("full-editor", "עריכה", id=cid)}</article>')
    if mode == "desk" and rows:
        entries.append(card_page(rows[0][0], "edit"))
    paging = []
    if page:
        paging.append(button("workspace-page", "הקודמות", id=did, page=page - 1, q=text))
    if len(rows) > size:
        paging.append(button("workspace-page", "הבאות", id=did, page=page + 1, q=text))
    return (f'<section class="workspace {mode}" data-deck="{did}"><nav class="workindex">{"".join(index)}</nav>'
            f'<div class="workdetail"><button class="small workback" data-act="workspace-back">חזרה לרשימה</button>'
            f'<div id="sl2-detail">{"".join(entries) or ("לא נמצאו שאלות" if text else "אין שאלות בחפיסה זו")}</div>'
            f'</div></section>{" ".join(paging)}')
