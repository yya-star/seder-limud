"""A question's page: clean view, or editing in place."""

from __future__ import annotations

from ...core import htmlsafe
from .. import data
from .common import E, _attrs, icon


def default_mode() -> str:
    """card_edit_direct (on by default): a question opens ready to edit – view and edit look the same."""
    from ...core.config import cfg

    return "edit" if cfg("card_edit_direct") else "view"


def card_page(cid: int, mode: str = "") -> str:
    c = data.card_page(cid)
    mode = mode or default_mode()
    editing = mode == "edit"
    direct = default_mode() == "edit"
    fields = []
    for i, f in enumerate(c["fields"]):
        if not editing and not f["html"].strip():
            continue
        shown = htmlsafe.clean(f["html"])  # a field can't run code or press buttons here (core/htmlsafe.py)
        if editing and htmlsafe.unsafe(f["html"]):
            # editing what is shown would delete what was taken out – this field is edited in Anki's editor
            body = (f'<div class="field">{shown}</div><div class="note">בשדה הזה יש קוד או עיצוב שלא מוצגים כאן. '
                    f'כדי לא למחוק אותם, עורכים אותו ב"עורך מלא".</div>')
        elif editing:
            body = (f'<div class="field edit" contenteditable="true" {_attrs(nid=c["nid"], i=i)} '
                    f'aria-label="{E(f["name"], quote=True)}">{shown if shown.strip() else ""}</div>')
        else:
            body = f'<div class="field">{shown}</div>'
        sep = '<div class="sep"></div>' if fields else ""
        fields.append(f'{sep}<div class="flabel">{E(f["name"])}</div>{body}')
    toolbar = ""
    if editing:
        toolbar = ('<div class="toolbar" role="toolbar" aria-label="עיצוב">'
                   '<button data-cmd="bold" aria-label="מודגש"><b>B</b></button>'
                   '<button data-cmd="italic" aria-label="נטוי"><i>I</i></button>'
                   '<button data-cmd="underline" aria-label="קו תחתון"><u>U</u></button>'
                   '<button data-cmd="hilite" aria-label="מרקר"><mark>ab</mark></button>'
                   '<button data-cmd="removeFormat" aria-label="ניקוי עיצוב">⌫</button>'
                   '<span class="grow"></span><span class="saved" id="sl2-saved">נשמר אוטומטית</span></div>')
    place = (f'<b class="placename">{icon("place")} {E(c["place"])}</b>' if c["place"] else "")
    study_place = ""
    if c["places"]:
        b, k = c["places"][0]
        study_place = f'<button class="small" data-act="study-place" {_attrs(book=b, key=k)}>{icon("play")} למד את המקום</button>'
    from ... import api

    source = (f'<button class="small" data-act="source" {_attrs(id=cid)} title="המקור באוצריא, לפי המקום של השאלה">'
              '📜 מקור</button>' if api.source_opener() else "")
    seg = "" if direct else (
        f'<div class="seg" role="group" aria-label="מצב">'
        f'<button class="{"" if editing else "on"}" data-act="card" {_attrs(id=cid, mode="view")}>תצוגה</button>'
        f'<button class="{"on" if editing else ""}" data-act="card" {_attrs(id=cid, mode="edit")}>עריכה</button></div>')
    return f"""
<div class="page cardpage">
 <div class="cardtop"><span class="crumbs">{E(c["deck"])} {place}</span>
  {seg}</div>
 <article class="paper {'editing' if editing else ''}" data-cid="{cid}">{''.join(fields)}{toolbar}</article>
 <div class="meta"><span>חוזרת: <b>{E(c["when"])}</b></span><span>חזרות: <b>{c["reps"]}</b></span>
  {f'<span>נשכחה: <b>{c["lapses"]}</b></span>' if c["lapses"] else ''}<span class="muted">{E(c["model"])}</span></div>
 <div class="actions">
  <button class="small" data-act="move-place" {_attrs(id=cid)}>{icon("place")} {'העבר למקום אחר' if c["place"] else 'שיוך למקום'}</button>
  {study_place}
  {source}
  <button class="small" data-act="full-editor" {_attrs(id=cid)}>{icon("edit")} עורך מלא</button>
  <span class="grow"></span>
  <button class="small warn" data-act="suspend" {_attrs(id=cid)}>{'ביטול השהיה' if c["suspended"] else 'השהיה'}</button>
 </div>
</div>"""

