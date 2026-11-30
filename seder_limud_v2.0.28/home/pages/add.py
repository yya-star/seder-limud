"""Adding a question, as a card."""

from __future__ import annotations

from .. import data
from .common import E, _attrs, icon


SAVE_KEYS = {"ctrl_enter": "Ctrl+Enter", "shift_enter": "Shift+Enter", "enter": "Enter"}


def add_page(did: int, place_text: str = "", place_label: str = "") -> str:
    from aqt import mw

    from ...questions.notetypes import F_CORRECT, MC_NAME, addon_types, ensure_qa_model, open_fields
    from ..state import get

    col = mw.col
    ntid = get("add_notetype") or 0
    if not ntid or not col.models.get(ntid):
        qa = ensure_qa_model()
        ntid = qa["id"] if qa else col.models.current()["id"]
    model = col.models.get(ntid)
    decks = "".join(
        f'<option value="{d.id}" {"selected" if d.id == did else ""}>{E(d.name.replace("::", " › "))}</option>'
        for d in col.decks.all_names_and_ids(include_filtered=False) if not data.is_exam_deck(d.name))
    have = {m.name for m in col.models.all_names_and_ids()}
    def type_option(value, name, selected=False):
        short = name if len(name) <= 34 else name[:22] + "…" + name[-10:]
        return (f'<option value="{E(str(value), quote=True)}" title="{E(name, quote=True)}" '
                f'{"selected" if selected else ""}>{E(short)}</option>')

    types = "".join(type_option(m.id, m.name, m.id == ntid) for m in col.models.all_names_and_ids())
    types += "".join(type_option(f"new:{k}", name) for k, name, _f in addon_types() if name not in have)
    shown = open_fields(model)
    def field(i: int, f: dict) -> str:
        good = model["name"] == MC_NAME and f["name"] == F_CORRECT
        box = (f'<div class="flabel{" good" if good else ""}">{E(f["name"])}</div>'
               f'<div class="field edit" contenteditable="true" data-add="{i}" aria-label="{E(f["name"], quote=True)}"></div>')
        if i in shown:  # the question and the answer (by type) – always open
            return ('<div class="sep"></div>' if i != min(shown) else "") + box
        # the others (a hint, a source…) open on request
        return (f'<div class="extra" id="sl2-extra-{i}" hidden><div class="sep"></div>{box}</div>')

    # the first two open fields (the question and the answer) together – side by side in the "side" layout
    pair = sorted(shown)[:2]
    blocks = [field(i, f) for i, f in enumerate(model["flds"])]
    out = []
    for i, b in enumerate(blocks):
        if i == pair[0]:
            out.append('<div class="pair"><div class="fbox">' + b + "</div>" + ("" if len(pair) > 1 else "</div>"))
        elif len(pair) > 1 and i == pair[1]:
            out.append('<div class="fbox">' + b.replace('<div class="sep"></div>', "", 1) + "</div></div>")
        else:
            out.append(b)
    fields = "".join(out)
    more = "".join(f'<button class="link" data-act="show-extra" {_attrs(i=i)}>+ {E(f["name"])}</button>'
                   for i, f in enumerate(model["flds"]) if i not in shown)
    from ...core import features

    place = ""
    if features.is_active("places"):
        from ... import api

        source = ('<button class="mini" data-act="add-source" title="המקור באוצריא – לפי המקום שכתבתם (והשאלה עד עכשיו)">'
                  '📜</button>' if api.source_opener() else "")
        place = (f'<label class="pill placepill">{icon("place")} מקור <input id="sl2-place" value="{E(place_text, quote=True)}" '
                 f'placeholder="למשל: יו״ד פז א, משנה ברכות א ב"><span id="sl2-place-res" class="ok">{E(place_label)}</span>'
                 f'{source}</label>')
    from ...core.config import cfg as _cfg

    save_key = _cfg("add_save_key") or "ctrl_enter"
    layout = _cfg("add_layout") or "card"
    show_type, show_tools = bool(_cfg("add_show_type")), bool(_cfg("add_show_toolbar"))
    deck_pill = f'<label class="pill">חפיסה <select id="sl2-deck">{decks}</select></label>'
    keep = get("add_keep", True)
    by_place = ""
    if features.is_active("places"):
        from ...core.config import cfg

        on = bool(cfg("place_decks"))
        by_place = (f'<label class="check" title="למשל: שולחן ערוך › יורה דעה › סימן פ״ז – נוצרת לבד אם אין כזו">'
                    f'<input type="checkbox" id="sl2-bydeck" {"checked" if on else ""}> '
                    f'לשמור בחפיסה לפי המקום</label>'
                    f'<label class="pill deckpill{" quiet" if on else ""}" id="sl2-deckpill">'
                    f'<span class="on">אם אין מקום –</span><span class="off">חפיסה</span> <select id="sl2-deck">{decks}</select></label>')
    return f"""
<div class="page addpage layout-{E(layout)}{" notype" if not show_type else ""}{" notools" if not show_tools else ""}" {_attrs(savekey=save_key)}>
 <div class="titlerow"><h1>שאלה חדשה</h1><span class="grow"></span><span class="ok" id="sl2-added"></span>
  <button class="small" data-act="add-editor" title="העורך המלא של אנקי, כאן במקום הדף (כמו ב-1.x)">העורך של אנקי כאן</button>
  <button class="small" data-act="full-add">העורך של אנקי בחלון…</button>
  <button class="small" data-act="quick">הוספה מהירה מרשימה…</button></div>
 <div class="pills">
  {place}
  {'' if place else deck_pill}
  <label class="pill typepill">סוג <select id="sl2-type">{types}</select></label>
 </div>
 <article class="paper editing">{fields}
  <div class="toolbar" role="toolbar" aria-label="עיצוב">
   <span class="fmt">
   <button data-cmd="bold" aria-label="מודגש"><b>B</b></button>
   <button data-cmd="italic" aria-label="נטוי"><i>I</i></button>
   <button data-cmd="underline" aria-label="קו תחתון"><u>U</u></button>
   <button data-cmd="hilite" aria-label="מרקר"><mark>ab</mark></button>
   <button data-cmd="removeFormat" aria-label="ניקוי עיצוב">⌫</button>
   </span>
   <span class="grow"></span>{more}<button class="link" data-act="full-add" title="חלון ההוספה המקורי של אנקי">העורך של אנקי (תמונות…)</button></div>
 </article>
 <div class="actions">
  <label class="check"><input type="checkbox" id="sl2-keep" {"checked" if keep else ""}> לשמור חפיסה ומקום לשאלה הבאה</label>
  {by_place}
  <span class="grow"></span>
  <button class="ghost" data-act="add-clear">ניקוי</button>
  <button class="primary" data-act="add-save">הוספה <span class="sub">{E(SAVE_KEYS.get(save_key, "Ctrl+Enter"))}</span></button>
 </div>
</div>"""



def embed_page() -> str:
    """An empty frame; Anki's editor (a Qt widget) is laid over it by questions/addwindow."""
    return '<div class="page embedpage"><div id="sl2-embed"><span class="muted">העורך של אנקי נטען…</span></div></div>'
