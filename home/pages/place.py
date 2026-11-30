"""A place in the books: its questions, studying it, adding a question there."""

from __future__ import annotations

from .. import data
from .common import E, _attrs, _stat, icon


def place_page(book: str, key: str) -> str:
    from ...core import features
    from ...core.config import cfg
    from ...places import store

    lib = store.library()
    b = lib.books.get(book, {})
    cids = store.cids_for_place(book, key)
    col = data._col()
    ids = ",".join(map(str, cids)) or "0"
    new = col.db.scalar(f"select count() from cards where id in ({ids}) and queue = 0") or 0
    due = col.db.scalar(f"select count() from cards where id in ({ids}) and queue = 2 and due <= ?",
                        col.sched.today) or 0
    crumbs = [b.get("sec_he", "")] + ([b["grp"]] if b.get("grp") else [])
    if key:
        crumbs.append(b.get("full", ""))
        crumbs += [n["f"] for n in (lib.path(book, key.split("..")[0]) or [])[:-1]]
    rows = dict(col.db.all(f"select c.id, n.flds from cards c join notes n on n.id = c.nid where c.id in ({ids})"))
    qs = "".join(
        f'<button class="qline" data-act="card" {_attrs(id=cid)}>{E(data.plain((rows.get(cid) or "").split(chr(31))[0], 140) or "(ללא שאלה)")}</button>'
        for cid in store.sort_by_order(book, key, cids)[:200])
    title = store.place_label(book, key) if key else b.get("full", book)
    return f"""
<div class="page placepage">
 <div class="crumbs">{E(" › ".join(x for x in crumbs if x))}</div>
 <h1>{E(title)}</h1>
 <div class="stats">{_stat(new, "חדשות", "blue")}{_stat(due, "לחזרה היום", "green")}{_stat(len(cids), "סה״כ שאלות")}</div>
 <div class="actions">
  <button class="primary" data-act="study-place" {_attrs(book=book, key=key)} {'disabled' if not cids else ''}>{icon("play")} למד את המקום הזה</button>
  {f'<button class="ghost" data-act="add" {_attrs(book=book, key=key)}>{icon("plus")} הוספת שאלה כאן</button>' if key else ''}
  {f'<button class="ghost" data-act="exams" {_attrs(book=book, key=key, new=1)}>{icon("check")} מבחן על המקום</button>'
    f'<button class="ghost" data-act="study" {_attrs(book=book, key=key)}>{icon("spark")} לימוד מותאם</button>'
    if cids and features.is_active("exams") else ''}
  {f'<button class="ghost" data-act="place-read" {_attrs(book=book, key=key)} title="עיון בכל השאלות והתשובות לפי סדר הספר – בלי דירוג">{icon("book")} כל השאלות כאן</button>' if cids and cfg("place_reader") else ''}
  <button class="ghost" data-act="browse" {_attrs(search="cid:" + ids)} {'disabled' if not cids else ''}>{icon("search")} בדפדפן</button>
 </div>
 {'<h2>השאלות במקום הזה</h2>' + qs if qs else '<p class="muted">אין עדיין שאלות במקום הזה. "הוספת שאלה כאן" יוסיף שאלה ישר עם המקום.</p>'}
</div>"""

