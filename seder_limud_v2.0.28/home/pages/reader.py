""""כל השאלות כאן" (from בור סוד): every question of a place – a siman, a daf, a chapter – in the order of the
book, to read through: the question, "הצגת התשובה", ↑ ↓ between them. Reading only: no rating, nothing changes
in the schedule. All in the page (home.js): no state in Python."""

from __future__ import annotations

import re
from typing import Any

from ...core import htmlsafe
from .. import data
from .common import E, _attrs, icon

LIMIT = 200
_CLOZE = re.compile(r"\{\{c\d+::(.*?)(?:::(.*?))?\}\}", re.S)


def sides(note: Any) -> tuple[str, str]:
    """(question HTML, answer HTML) of a note, safe to show: the first field and the others; multiple choice –
    the correct option (and the explanation / source); a cloze – the gaps hidden, then shown."""
    from ...questions import notetypes as nt

    model = note.note_type()
    names = [f["name"] for f in model["flds"]]
    first = note.fields[0]
    rest = [(n, note.fields[i]) for i, n in enumerate(names) if i and note.fields[i].strip()]
    if model["name"] == nt.MC_NAME:
        rest = [(n, v) for n, v in rest if n in (nt.F_CORRECT, nt.F_EXPL, nt.F_SRC)]
    gaps = bool(_CLOZE.search(first))
    if gaps:
        question = _CLOZE.sub(lambda m: f'<b class="gap">[{m.group(2) or "…"}]</b>', first)
        rest = [("", _CLOZE.sub(lambda m: f'<b class="gap">{m.group(1)}</b>', first))] + rest
    else:
        question = first
    answer = "".join(
        (f'<div class="flabel">{E(n)}</div>' if n and len(rest) > 1 else "") + f'<div class="field">{htmlsafe.clean(v)}</div>'
        for n, v in rest)
    return htmlsafe.clean(question), answer


def ordered(book: str, key: str) -> list[tuple[int, str]]:
    """(card id, the place inside) – one card a note, by the order of the book (then the order set inside a place)."""
    from ...places import store, tags

    lib = store.library()
    col = data._col()
    cids = store.sort_by_order(book, key, store.cids_for_place(book, key))
    if not cids:
        return []
    rows = {cid: (nid, t) for cid, nid, t in col.db.all(
        f"select c.id, n.id, n.tags from cards c join notes n on n.id = c.nid where c.id in ({','.join(map(str, cids))})")}
    inside = lib.keys_under(book, key.split("..")[0]) if key and ".." not in key else None
    out: list[tuple[tuple, int, str]] = []
    seen: set[int] = set()
    for pos, cid in enumerate(cids):
        if cid not in rows or rows[cid][0] in seen:
            continue
        seen.add(rows[cid][0])
        places = [k for b, k in tags.places_of((rows[cid][1] or "").split()) if b == book]
        mine = next((k for k in places if inside is None or k in inside), places[0] if places else "")
        d = lib.describe(book, mine) if mine else None
        out.append(((d[1] if d else (), pos), cid, mine))
    try:
        out.sort(key=lambda x: x[0])
    except TypeError:  # places that can't be compared (a personal book): keep the order we have
        pass
    return [(cid, k) for _s, cid, k in out]


def reader_page(book: str, key: str) -> str:
    from ...places import store

    col = data._col()
    items = ordered(book, key)
    lib = store.library()
    title = store.place_label(book, key) if key else lib.books.get(book, {}).get("full", book)
    cards, last = [], None
    for n, (cid, k) in enumerate(items[:LIMIT]):
        q, a = sides(col.get_card(cid).note())
        if k != last:
            cards.append(f'<h2>{E(store.place_label(book, k) if k else title)}</h2>')
            last = k
        cards.append(
            f'<article class="paper readcard{" cur" if not n else ""}" data-cid="{cid}" tabindex="-1">'
            f'<div class="field q-side">{q}</div><div class="a-side" hidden><div class="sep"></div>{a}</div>'
            f'<div class="actions"><button class="small" data-act="read-reveal">הצגת התשובה</button><span class="grow"></span>'
            f'<button class="small" data-act="card" {_attrs(id=cid)}>{icon("edit")} פתיחת השאלה</button></div></article>')
    more = f'<p class="muted">מוצגות {LIMIT} מתוך {len(items)} השאלות.</p>' if len(items) > LIMIT else ""
    return f"""
<div class="page readpage">
 <div class="titlerow"><h1>{E(title)}</h1><span class="grow"></span>
  <button class="small" data-act="read-all">הצגת כל התשובות</button>
  <button class="small" data-act="place" {_attrs(book=book, key=key)}>חזרה למקום</button></div>
 <p class="muted">לעיון בלבד – בלי דירוג ובלי שינוי בתזמון. ↑ ↓ בין השאלות, רווח – התשובה.</p>
 {"".join(cards) or '<p class="muted">אין שאלות במקום הזה.</p>'}{more}
</div>"""
