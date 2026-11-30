"""Optional home and deck layouts."""
from __future__ import annotations

import datetime as dt

from .. import data, state
from .common import E, _attrs
from ...core.text import plain


def button(action, label, **attrs):
    return f'<button class="small" data-act="{action}" {_attrs(**attrs)}>{E(label)}</button>'


def library(parent=0):
    roots, filtered = data.deck_tree()
    last_review = dict(data._col().db.all(
        f"select {data.HOME_DID}, max(r.id) from revlog r join cards c on c.id = r.cid "
        f"where r.ease > 0 group by {data.HOME_DID}"))
    def latest(node):
        result = max([last_review.get(node["id"], 0)] + [latest(child) for child in node["children"]])
        node["last_review"] = result
        return result
    nodes = roots + filtered
    for node in nodes:
        latest(node)
    path = []
    def locate(items, chain):
        for node in items:
            branch = chain + [node]
            if node["id"] == parent:
                return branch
            found = locate(node["children"], branch)
            if found:
                return found
        return []
    if parent:
        path = locate(nodes, [])
        if path:
            nodes = path[-1]["children"]
    crumbs = [button("library", "כל החפיסות")]
    crumbs.extend(button("library", n["name"], id=n["id"]) for n in path)
    tiles = []
    for n in nodes:
        due = n["new"] + n["learn"] + n["review"]
        act = "library" if n["children"] else "deck"
        stamp = n["last_review"]
        last = dt.datetime.fromtimestamp(stamp / 1000).strftime("%d/%m/%Y") if stamp else "טרם נלמדה"
        tiles.append(f'<button class="tile shelf" data-act="{act}" {_attrs(id=n["id"])}>'
                     f'<b>{E(n["name"])}</b><span>{due} ממתינות היום</span><small>{last}</small></button>')
    current = button("deck", "פתיחת החפיסה", id=parent) if path else ""
    return (f'<section class="page"><h1>ספריית חפיסות</h1><nav>{" ‹ ".join(crumbs)}</nav>{current}'
            f'<div class="shelves">{"".join(tiles)}</div></section>')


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


def deck_workspace(did, mode, page=0):
    from .reader import sides
    from .card import card_page
    col = data._col()
    size = 24
    where = "c.did = ?" if col.decks.is_filtered(did) else "((c.did = ? and c.odid = 0) or c.odid = ?)"
    args = [did] if col.decks.is_filtered(did) else [did, did]
    rows = col.db.all(f"select min(c.id), c.nid from cards c where {where} group by c.nid order by c.nid limit ? offset ?",
                      *args, size + 1, page * size)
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
        paging.append(button("workspace-page", "הקודמות", id=did, page=page-1))
    if len(rows) > size:
        paging.append(button("workspace-page", "הבאות", id=did, page=page+1))
    return (f'<section class="workspace {mode}" data-deck="{did}"><nav class="workindex">{"".join(index)}</nav>'
            f'<div class="workdetail"><button class="small workback" data-act="workspace-back">חזרה לרשימה</button>'
            f'<div id="sl2-detail">{"".join(entries) or "אין שאלות בחפיסה זו"}</div></div></section>{" ".join(paging)}')
