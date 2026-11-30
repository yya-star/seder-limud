"""Simple lists: search results, "מה למדתי", questions forgotten again and again."""

from __future__ import annotations

from .. import data
from .common import E, _attrs


def search_page(text: str) -> str:
    items = data.search(text)
    body = "".join(f'<button class="qline" data-act="card" {_attrs(id=x["id"])}>{E(x["q"])}'
                   f'<small>{E(x["deck"])}</small></button>' for x in items)
    return (f'<div class="page"><h1>חיפוש: {E(text)}</h1>'
            + (body or '<p class="muted">לא נמצאו שאלות.</p>') + "</div>")


def studied_page(date: str = "") -> str:
    import datetime as dt

    d = data.studied(dt.date.fromisoformat(date) if date else None)
    day = dt.date.fromisoformat(d["date"])
    prev, nxt = (day - dt.timedelta(days=1)).isoformat(), (day + dt.timedelta(days=1)).isoformat()
    learnt = "".join(f'<button class="qline" data-act="card" {_attrs(id=x["id"])}>{E(x["q"])}'
                     f'<small>{E(x["ease"])}</small></button>' for x in d["learnt"])
    planned = "".join(f'<button class="qline" data-act="card" {_attrs(id=x["id"])}>{E(x["q"])}</button>'
                      for x in d["planned"])
    return f"""
<div class="page">
 <div class="titlerow"><h1>מה למדתי · {E(d["title"])}</h1><span class="grow"></span>
  <button class="small" data-act="studied" {_attrs(date=prev)}>› יום קודם</button>
  <button class="small" data-act="studied" {_attrs(date=nxt)}>יום הבא ‹</button></div>
 <p class="muted">לעיון בלבד – בלי דירוג, ולכן בלי שינוי בתזמון.</p>
 <h2>נלמדו ({len(d["learnt"])})</h2>{learnt or '<p class="muted">לא נלמדו שאלות ביום הזה.</p>'}
 {f'<h2>מתוכננות ({len(d["planned"])})</h2>' + planned if planned else ''}
</div>"""


def leeches_page(did: int) -> str:
    """A deck's questions forgotten again and again (from 1.x), each with "edit" and "suspend"."""
    from ...core.decks import pretty

    items = data.leeches(did)
    name = pretty(data._col().decks.name(did))
    rows = "".join(
        f'<li><span class="n">נשכחה {x["lapses"]} פעמים</span>'
        f'<button class="link" data-act="card" {_attrs(id=x["id"])}>{E(x["q"])}</button>'
        f'<button class="small" data-act="leech-suspend" {_attrs(id=x["id"], deck=did)}>השהיה</button></li>'
        for x in items)
    ids = ",".join(str(x["id"]) for x in items)
    return f"""
<div class="page">
 <div class="titlerow"><h1>שאלות שנשכחות שוב ושוב</h1><span class="grow"></span>
  {f'<button class="small" data-act="browse" {_attrs(search="cid:" + ids)}>כולן בדפדפן</button>' if ids else ''}
  <button class="small" data-act="deck" {_attrs(id=did)}>חזרה לחפיסה</button></div>
 <p class="muted">{E(name)} · נשכחו לפחות {data.leech_lapses()} פעמים. שאלה שנשכחת הרבה היא בדרך כלל ארוכה מדי או לא ברורה –
  כדאי לנסח אותה מחדש, לפרק אותה לכמה שאלות קטנות, או להוסיף רמז.</p>
 {f'<ul class="leechlist">{rows}</ul>' if rows else '<p class="muted">אין שאלות כאלה. ישר כוח!</p>'}
</div>"""

