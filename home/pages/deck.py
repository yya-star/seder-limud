"""A deck's page."""

from __future__ import annotations

from .. import data
from .common import E, _attrs, _stat, icon


def _tile(act: str, ic: str, text: str, tip: str = "", **attrs: object) -> str:
    return (f'<button class="tile" data-act="{act}" {_attrs(**attrs)} title="{E(tip, quote=True)}">'
            f'{icon(ic)} <span>{E(text)}</span></button>')


def deck_page(did: int) -> str:
    """The deck: its numbers, "start" – and the things to do with it as one grid of tiles (as in 1.x);
    the settings-like ones (date exam, memory, schedule) are small buttons next to the title."""
    from ...core import features

    from ...core.config import cfg

    d = data.deck_page(did)
    lines = "".join(f'<div class="note">{E(x)}</div>' for x in (d["exam"], d["memory"], d.get("plan")) if x)
    if d.get("extras") or d.get("hard"):
        hard = (f'<button class="link" data-act="leeches" {_attrs(id=did)}>{d["hard"]} שאלות שנשכחות שוב ושוב</button>'
                if d.get("hard") else "")
        lines += f'<div class="quiet">{E(d.get("extras") or "")}{" · " if d.get("extras") and hard else ""}{hard}</div>'
    exams = features.is_active("exams")
    small, tiles = "", []
    if not d["filtered"]:
        small = (f'<button class="small" data-act="deck-exam" {_attrs(id=did)}>📅 מבחן בתאריך</button>'
                 f'<button class="small" data-act="deck-memory" {_attrs(id=did)}>🧠 זכירה</button>'
                 f'<button class="small" data-act="deck-schedule" {_attrs(id=did)}>🎯 תזמון</button>')
        if features.is_active("schedule") and cfg("deck_extras"):
            small += f'<button class="small" data-act="deck-plan" {_attrs(id=did)} title="לסיים את השאלות החדשות עד תאריך">🏁 יעד</button>'
        tiles = [_tile("add", "plus", "הוספת שאלה", deck=did),
                 _tile("add-type", "list", "שאלת רב ברירה", deck=did, id="new:mc"),
                 _tile("quick", "bolt", "הוספה מהירה מרשימה", deck=did)]
        if exams:
            tiles += [_tile("study", "spark", "לימוד מותאם אישית", "לימוד על חלק מהחפיסה – נספר בלוח החזרות", deck=did),
                      _tile("quick-practice", "repeat", "תרגול מהיר",
                            "שאלות אקראיות מהחפיסה, בלי טופס – לא משנה את לוח החזרות", id=did)]
    tiles += [_tile("browse-deck", "search", "כל השאלות בדפדפן", id=did),
              _tile("new-subdeck", "plus", "תת-חפיסה", id=did)]
    if not d["filtered"] and features.is_active("places"):  # (2.0.52) also here, not only in ⋯
        tiles.append(_tile("deck-assign", "place", "שיוך למקום בעץ",
                           "שיוך השאלות של החפיסה למקום בעץ הספרים – לפי שדה או לפי שם החפיסה", id=did))
    if not d["filtered"] and features.is_active("data"):
        tiles.append(_tile("deck-export", "download", "ייצוא ל-Word / PDF", id=did))
    forecast = (_stat(d["tomorrow"], "מחר", "soft") + _stat(d["week"], "השבוע", "soft")
                if cfg("show_forecast") and not d["filtered"] else "")
    kids = "".join(f'<button class="chip" data-act="deck" {_attrs(id=c["id"])}>{E(c["name"])}</button>'
                   for c in d["children"])
    exam_btn = (f'<button class="primary big-exam" data-act="exams" {_attrs(deck=did, new=1)} '
                f'title="מבחן או תרגול על החפיסה הזו – בלי לשנות את לוח החזרות">{icon("check")} מבחן ותרגול</button>'
                if exams else "")
    main = (f'<div class="mainacts"><button class="primary wide" data-act="study-deck" {_attrs(id=did)} '
            f'title="לימוד החפיסה הזו בלבד (עם תתי-החפיסות)">{icon("play")} לימוד החפיסה</button>{exam_btn}</div>')
    tiles_html = f'<div class="tiles">{"".join(tiles)}</div>'
    stats = (f'<div class="stats">{_stat(d["new"], "חדשות", "blue")}{_stat(d["learn"], "בלמידה", "orange")}'
             f'{_stat(d["review"], "לחזרה", "green")}{forecast}{_stat(d["total"], "סה״כ שאלות")}</div>')
    from .. import state
    from .layouts import button, deck_workspace
    pin = button("pin-deck", "הסר מהשמורות" if did in state.get("pinned_decks", []) else "שמור להמשך", id=did) if cfg("start_view") == "daily" else ""
    mode = cfg("deck_view")
    if mode in ("desk", "notebook"):
        return (f'<section class="page"><h1>{E(d["name"])}</h1>{main}{pin}'
                f'<details><summary>פעולות ונתוני חפיסה</summary>{lines}{stats}{tiles_html}{small}</details>{kids}'
                f'<div class="ws-tools"><label class="lib-search">{icon("search")}<input id="sl2-wsearch" data-deck="{did}" '
                f'placeholder="חיפוש בשאלות של החפיסה…" aria-label="חיפוש בשאלות"></label>'
                f'<button class="small" data-act="add" {_attrs(deck=did)}>{icon("plus")} שאלה חדשה</button></div>'
                f'<div id="sl2-work">{deck_workspace(did, mode)}</div></section>')
    # (2.0.53) the path: each deck above is a button back to it – in the library, to its level of shelves
    lib = cfg("start_view") == "library"
    steps = (['<button class="small" data-act="library">כל החפיסות</button>'] if lib else []) + [
        f'<button class="small" data-act="{"library" if lib else "deck"}" {_attrs(id=pid)}>{E(pname)}</button>'
        for pname, pid in d.get("path", []) if pid]
    crumbs = (f'<nav class="crumbs deck-path" aria-label="הדרך לחפיסה">{" ‹ ".join(steps)}</nav>' if steps
              else f'<div class="crumbs">{E(d["crumbs"])}</div>')
    return f"""
<div class="page deckpage">
 {crumbs}
 <div class="titlerow"><h1>{E(d["name"])}</h1><span class="grow"></span>{small}{pin}
  <button class="small" data-act="deck-menu" {_attrs(id=did)} aria-label="עוד">⋯</button></div>
 {(main + lines + tiles_html + stats) if cfg("deck_page_buttons_top") else (lines + stats + main + tiles_html)}
 {f'<h2>תתי-חפיסות</h2><div class="chips">{kids}</div>' if kids else ''}
</div>"""
