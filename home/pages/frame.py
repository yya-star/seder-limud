"""The frame around everything: the top bar, the sidebar and the main area."""

from __future__ import annotations

from .. import data
from .common import E, icon
from .dashboard import dashboard
from .sidebar import books_html, deck_tree_html


def topbar_html(total: int | None) -> str:
    """(2.0.47) The bar's buttons – home/bar.py (the one list of actions, the one bar)."""
    from ..bar import buttons_html

    return buttons_html(total)


def topbar_choices() -> list[tuple[str, str]]:
    from ..bar import choices

    return choices()


def side_toggle_style() -> str:
    """corner (default) / bar / edge – the setting side_toggle."""
    from ...core.config import cfg

    v = cfg("side_toggle")
    return v if v in ("corner", "bar", "edge") else "corner"


SIDE_MIN, SIDE_MAX = 200, 640

# how the questions under a deck are sorted (state "side_sort"): (key, label); "field:<name>" sorts by a field
SORTS = [("added", "לפי סדר ההוספה"), ("newest", "החדשות קודם"), ("abc", "א–ב לפי השאלה")]


def sort_label() -> str:
    from ..state import get

    s = get("side_sort", "added") or "added"
    if s.startswith("field:"):
        return "לפי השדה " + s[6:]
    return dict(SORTS).get(s, SORTS[0][1])


def side_width() -> int:
    """The sidebar's width, as last dragged (0 = the default)."""
    from ..state import get

    try:
        w = int(get("side_width", 0) or 0)
    except (TypeError, ValueError):
        return 0
    return max(SIDE_MIN, min(SIDE_MAX, w)) if w else 0


def multibar_html(places: bool) -> str:
    """The bar shown under the tree while questions are picked (Ctrl / Shift + click): what to do with all of them."""
    def b(op: str, label: str, tip: str, cls: str = "mini") -> str:
        return f'<button class="{cls}" data-act="multi" data-op="{op}" title="{E(tip, quote=True)}">{label}</button>'

    return ('<div class="multibar" id="sl2-multibar" hidden><b id="sl2-multicount"></b><span class="grow"></span>'
            + b("move", "⇄", "העברה לחפיסה אחרת") + b("tag", "#", "הוספת תגית")
            + (b("place", icon("place"), "שיוך למקום בעץ") if places else "")
            + b("suspend", icon("pause"), "השהיה / ביטול השהיה")
            + b("exam", icon("check"), "מבחן על השאלות שנבחרו") + b("practice", icon("repeat"), "תרגול על השאלות שנבחרו")
            + b("delete", "🗑", "מחיקה (יש אישור; אפשר לבטל ב-Ctrl+Z)", "mini danger")
            + '<button class="mini" data-act="multi-clear" title="ביטול הבחירה (Esc)">✕</button></div>')


def _top(hidden: bool, label: str) -> tuple[str, str, str]:
    """The bar at the top of the page (home/bar.py), with what the home style adds to it → (header, side_toggle, the
    layout class). (2.0.47) Nothing when the bar is on every screen – it is drawn inside Anki's toolbar."""
    from ...core.config import DEFAULTS, cfg
    from .. import bar

    in_page = not bar.everywhere()
    # (2.0.39) how the sidebar is closed / opened (side_toggle): a quiet corner on its edge (default), a small button
    # in the top row, or only a strip that shows on hover – the same command in all three
    how = side_toggle_style()
    if not in_page:
        return "", ("corner" if how == "bar" else how), ""
    total = data.due_totals(data.due_tree())["total"]  # (2.0.54: only when the bar is drawn here)
    header = topbar_html(total)
    style = (cfg("home_style") or "default") if "home_style" in DEFAULTS else "default"
    layout = bar.position()
    # the bar takes the home style's own top row (the "בית" button, focus folding) – not in the narrow side column
    if bar.style() == "home" and layout != "rail" and style in ("workspace", "dashboard", "library", "focus"):
        home = f'<button class="design-home small" data-act="dash" title="דף הבית">{icon("home")} בית</button>'
        if style == "focus":  # (2.0.36) a quiet top row: every button is still there, one click away
            header = (f'{home}<button class="small focus-more" data-act="focus-more" aria-expanded="false" '
                      f'aria-controls="sl2-focus-tools">{icon("more")} כל הפעולות</button>'
                      f'<div id="sl2-focus-tools" class="focus-tools" hidden>{header}</div>')
        else:
            header = home + header
    bar_toggle = (f'<button class="side-toggle-bar icon" data-act="sidebar-switch" aria-controls="sl2-aside" '
                  f'aria-expanded="{str(not hidden).lower()}" aria-label="{label}" title="{label}">{icon("panel")}</button>'
                  if how == "bar" else "")
    layout_cls = f" layout-{layout}" if layout in ("rail", "dock") else ""
    return f'<header class="top"{bar.header_attrs()}>\n  {bar_toggle}{header}\n </header>', how, layout_cls


def _side(places: bool, side_mode: str) -> str:
    """The sidebar: the decks / books switch, the buttons and search above the tree, the trees, the multi-select bar."""
    from ...core.config import cfg

    switch = ""
    if not cfg("side_switch"):  # the decks / books switch hidden (to save room): the decks, and only ⊟ stays
        side_mode = "decks"
    elif places:
        switch = (
            '<div class="seg" role="group" aria-label="תצוגת הסרגל">'
            f'<button class="{"on" if side_mode != "books" else ""}" data-act="side" data-mode="decks">חפיסות</button>'
            f'<button class="{"on" if side_mode == "books" else ""}" data-act="side" data-mode="books">ספרים</button>'
            '</div>')
    # a small button that closes the whole tree (the one shown: decks or books)
    tools = ('<button class="mini collapse-all" data-act="collapse-all" title="סגירת כל העץ" aria-label="סגירת כל העץ">'
             '⊟</button>')
    w = side_width()
    side_style = f' style="width:{w}px"' if w else ""
    mc_btn = (f'<button class="small soft" data-act="add-type" data-id="new:mc" '
              f'title="שאלת רב ברירה חדשה (בחפיסה שנבחרה בעץ)">{icon("list")}<span class="lbl"> רב ברירה</span></button>'
              if cfg("side_mc_button") else "")
    multibar = multibar_html(places) if cfg("multi_select") else ""
    side_cls = "".join(c for on, c in ((cfg("side_search_compact"), " compact-search"), (cfg("deck_levels"), " deck-levels"),
                                       (cfg("deck_color_mode") == "row", " color-rows"),
                                       (cfg("side_wrap_names"), " wrap-names")) if on)  # (on the sidebar, not on #sl2)
    books = side_mode == "books" and places
    return f"""<aside id="sl2-aside" class="side{side_cls}"{side_style}>
   {f'<div class="side-head">{switch}</div>' if switch else ''}
   <div class="deckhead" id="sl2-deckbtns" {'hidden' if books else ''}>
    <div class="deckhead-row"><b>חפיסות</b>
     <button class="mini sort" data-act="side-sort" title="מיון השאלות שבעץ: {E(sort_label(), quote=True)}" aria-label="מיון">⇅</button>
     {tools}
     <span class="grow"></span>
     <button class="small soft" data-act="new-deck" title="חפיסה חדשה (תת-חפיסה – בתפריט ⋯ של חפיסה)">{icon("folder")}<span class="lbl"> חפיסה</span></button>
     <button class="small soft" data-act="add" title="שאלה חדשה (בחפיסה שנבחרה בעץ)">{icon("plus")}<span class="lbl"> שאלה</span></button>
     {mc_btn}</div>
    <label class="searchbox side-search">{icon("search")}<input id="sl2-search" placeholder="חיפוש שאלה…" aria-label="חיפוש שאלה"></label>
   </div>
   <div id="sl2-decks" class="tree" {'hidden' if books else ''}>{deck_tree_html()}</div>
   <div id="sl2-books" class="tree" {'' if books else 'hidden'}>{books_html() if books else ''}</div>
   {multibar}
   <p class="legend">ירוק = לחזרה היום · כחול = חדשות{' · Ctrl/Shift+לחיצה – כמה שאלות' if multibar else ''} · אפשר לגרור לחפיסה</p>
  </aside>"""


def frame(theme: str, places: bool, side_mode: str, main_html: str | None = None) -> str:
    """The whole home page: the bar, the sidebar, the main area. (2.0.54: in parts – _top, _side.)"""
    from ...core.config import DEFAULTS, cfg
    from ...theme.palette import attributes
    from ..state import get

    hidden = bool(get("sidebar_hidden", False))
    # (29-Astra) an arrow on the sidebar's edge closes / opens it – not a button in the top bar
    label = "הצג סרגל צד" if hidden else "הסתר סרגל צד"
    toggle = (f'<button class="side-toggle" data-act="sidebar-switch" aria-controls="sl2-aside" '
              f'aria-expanded="{str(not hidden).lower()}" aria-label="{label}" title="{label}">'
              '<svg viewBox="0 0 20 20" aria-hidden="true"><path d="m7 4 6 6-6 6"/></svg></button>')
    header_html, how, layout_cls = _top(hidden, label)
    style = (cfg("home_style") or "default") if "home_style" in DEFAULTS else "default"
    style_cls = (f" style-{E(style)}" if style != "default" else "") + layout_cls  # (the regular style adds nothing)
    # data attributes, not classes on #sl2: (2.0.46) narrow windows and compact menus
    attrs = "".join(a for key, a in (("question_from_selection", ' data-qfrom="1"'), ("fit_narrow_ui", ' data-fit-width="1"'),
                                     ("compact_menus", ' data-compact-menus="1"')) if cfg(key))
    return f"""
<div id="sl2" class="{E(theme)}{style_cls}{" side-hidden" if hidden else ""}" dir="rtl"{attrs}{attributes(theme)} data-sidetoggle="{how}">
 {header_html}
 <div class="body">
  {_side(places, side_mode)}
  <div class="side-resize" title="גרירה – רוחב הסרגל (לחיצה כפולה מחזירה)">{toggle}</div>
  <main id="sl2-main">{main_html if main_html is not None else dashboard()}</main>
 </div>
</div>"""

