"""The frame around everything: the top bar, the sidebar and the main area."""

from __future__ import annotations

from .. import data
from .common import E, icon
from .dashboard import dashboard
from .sidebar import books_html, deck_tree_html


# the buttons the top bar can have: key → (label in the settings, kind, HTML builder)
def _buttons(total: int) -> dict:
    from ...core import features

    def ghost(act: str, ic: str, text: str, tip: str) -> str:
        return f'<button class="ghost" data-act="{act}" title="{E(tip, quote=True)}">{icon(ic)} {E(text)}</button>'

    def small(act: str, ic: str, label: str, tip: str) -> str:
        return f'<button class="icon" data-act="{act}" aria-label="{E(label, quote=True)}" title="{E(tip, quote=True)}">{icon(ic)}</button>'

    exams = features.is_active("exams")
    return {
        "study-all": ("לימוד יומי", f'<button class="primary big" data-act="study-all" title="כל מה שממתין היום, מכל החפיסות">'
                                     f'{icon("play")} לימוד יומי <span class="sub" id="sl2-total">{total} ממתינות</span></button>'),
        "add": ("שאלה חדשה", ghost("add", "plus", "שאלה חדשה", "שאלה חדשה – המקום בספר מזוהה לבד")),
        "quick": ("הוספה מהירה מרשימה", ghost("quick", "bolt", "הוספה מהירה", "הוספה מהירה מרשימה")),
        "add-mc": ("שאלת רב ברירה", f'<button class="ghost" data-act="add-type" data-id="new:mc" '
                                    f'title="שאלה חדשה עם תשובה נכונה ומסיחים">{icon("list")} רב ברירה</button>'),
        "new-deck": ("חפיסה חדשה", ghost("new-deck", "plus", "חפיסה", "חפיסה חדשה (תת-חפיסה – בסרגל הצד)")),
        "exams": ("מבחן ותרגול", ghost("exams", "check", "מבחן ותרגול",
                                       "מבחן או תרגול על חפיסה, מקום או תגית – בלי לשנות את לוח החזרות") if exams else ""),
        "study": ("לימוד מותאם", ghost("study", "spark", "לימוד מותאם",
                                       "לימוד על חפיסה, מקום או תגית שבחרתם – נספר בלוח החזרות") if exams else ""),
        "dash": ("דף הבית (הסקירה)", small("dash", "home", "דף הבית", "הסקירה: יעד, רצף, לוח עברי")),
        # the question search lives above the decks in the sidebar (as in 1.x); in the top bar it only keeps
        # its place as the gap that pushes the small buttons to the far side
        "search": ("חיפוש שאלה (בסרגל הצד)", '<span class="grow"></span>'),
        "anki": ("אנקי (הכפתורים של אנקי)", small("anki", "deck", "אנקי",
                                                    "אנקי: הכפתורים של אנקי עצמו – דפדוף, סטטיסטיקה, ייבוא, חפיסות משותפות…")),
        "browse": ("דפדוף", small("anki-browse", "search", "דפדוף", "הדפדפן של אנקי")),
        "look": ("מראה", small("look", "look", "מראה", "מראה – לכל התוסף")),
        "backup": ("גיבוי מלא עכשיו", small("backup", "download", "גיבוי", "גיבוי מלא עכשיו – האוסף, ההגדרות ונתוני התוסף")
                   if features.is_active("data") else ""),
        "sync": ("סינכרון", small("sync", "sync", "סנכרון", "סנכרון")),
        "settings": ("הגדרות", small("settings", "gear", "הגדרות", "הגדרות התוסף")),
        "menu": ("עוד (תפריט)", small("menu", "more", "עוד", "עוד: סיור, הגדרות, מרכז המבחנים…")),
    }


DEFAULT_TOPBAR = ["study-all", "add", "add-mc", "new-deck", "exams", "study", "search", "anki", "look", "backup", "sync", "menu"]


def side_toggle_style() -> str:
    """corner (default) / bar / edge – the setting side_toggle."""
    from ...core.config import cfg

    v = cfg("side_toggle")
    return v if v in ("corner", "bar", "edge") else "corner"


def topbar_choices() -> list[tuple[str, str]]:
    return [(k, v[0]) for k, v in _buttons(0).items()]


def topbar_html(total: int) -> str:
    """The top bar's buttons, in the order chosen in the settings; the search box (or a gap) pushes
    what comes after it to the far side."""
    from ...core.config import cfg

    order = [k for k in (cfg("topbar_buttons") or DEFAULT_TOPBAR)]
    btns = _buttons(total)
    if cfg("command_strip") == "compact":
        from ..command_strip import compact_ready, selected, available
        if compact_ready():
            pinned = {k for k in selected() if available(k)}
            equivalents = {"study-all": "study-all", "browse": "browse", "exams": "exams",
                           "study": "study", "backup": "backup", "sync": "sync", "settings": "settings"}
            order = [k for k in order if equivalents.get(k) not in pinned]
    parts, gap, wide = [], False, False
    for k in order:
        html = btns[k][1] if k in btns else ""
        if not html:
            continue
        is_icon = html.startswith('<button class="icon"')
        # the gap: before the search box, or (without it) before the first small button after a big one
        if k == "search":
            if not gap:
                parts.append(html)  # the gap
                gap = True
            continue
        if not gap and ("search" not in order and is_icon and wide):
            parts.append('<span class="grow"></span>')
            gap = True
        wide = wide or not is_icon
        parts.append(html)
    if "menu" not in order:  # the "more" menu holds the settings and the tour – never lose it
        parts.append(btns["menu"][1])
    return "\n  ".join(parts)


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


def frame(theme: str, places: bool, side_mode: str, main_html: str | None = None) -> str:
    from ...core.config import cfg as _c

    total = data.due_totals(data.due_tree())["total"]
    switch = ""
    if not _c("side_switch"):  # the decks / books switch hidden (to save room): the decks, and only ⊟ stays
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
    from ...core.config import cfg as _cfg

    mc_btn = (f'<button class="small soft" data-act="add-type" data-id="new:mc" '
              f'title="שאלת רב ברירה חדשה (בחפיסה שנבחרה בעץ)">{icon("list")}<span class="lbl"> רב ברירה</span></button>'
              if _cfg("side_mc_button") else "")
    multibar = multibar_html(places) if _cfg("multi_select") else ""
    from ..state import get
    hidden = bool(get("sidebar_hidden", False))
    # (29-Astra) an arrow on the sidebar's edge closes / opens it – not a button in the top bar
    label = "הצג סרגל צד" if hidden else "הסתר סרגל צד"
    toggle = (f'<button class="side-toggle" data-act="sidebar-switch" aria-controls="sl2-aside" '
              f'aria-expanded="{str(not hidden).lower()}" aria-label="{label}" title="{label}">'
              '<svg viewBox="0 0 20 20" aria-hidden="true"><path d="m7 4 6 6-6 6"/></svg></button>')
    header = topbar_html(total)
    # (2.0.39) how the sidebar is closed / opened (side_toggle): a quiet corner on its edge (default), a small button
    # in the top row, or only a strip that shows on hover – the same command in all three
    how = side_toggle_style()
    bar_toggle = (f'<button class="side-toggle-bar icon" data-act="sidebar-switch" aria-controls="sl2-aside" '
                  f'aria-expanded="{str(not hidden).lower()}" aria-label="{label}" title="{label}">{icon("panel")}</button>'
                  if how == "bar" else "")
    from ...theme.palette import attributes
    from ...core.config import DEFAULTS, cfg

    style = (cfg("home_style") or "default") if "home_style" in DEFAULTS else "default"
    style_cls = f" style-{E(style)}" if style != "default" else ""  # the regular style adds nothing
    layout = cfg("home_layout") if "home_layout" in DEFAULTS else "original"
    if style in ("workspace", "dashboard", "library", "focus"):
        header = f'<button class="design-home small" data-act="dash" title="דף הבית">{icon("home")} בית</button>' + topbar_html(total)
    if style == "focus":  # (2.0.36) a quiet top row: every button is still there, one click away
        header = (f'<button class="design-home small" data-act="dash" title="דף הבית">{icon("home")} בית</button>'
                  f'<button class="small focus-more" data-act="focus-more" aria-expanded="false" aria-controls="sl2-focus-tools">'
                  f'{icon("more")} כל הפעולות</button><div id="sl2-focus-tools" class="focus-tools" hidden>{topbar_html(total)}</div>')
    if layout in ("rail", "dock"):
        style_cls += f" layout-{layout}"
    if _cfg("command_strip") == "icons":
        style_cls += " command-icons"
    qfrom = ' data-qfrom="1"' if cfg("question_from_selection") else ""
    # (2.0.46, from 40) narrow windows and compact menus – data attributes, not classes on #sl2
    qfrom += ' data-fit-width="1"' if cfg("fit_narrow_ui") else ""
    qfrom += ' data-compact-menus="1"' if cfg("compact_menus") else ""
    side_cls = ""  # sidebar-only options sit on the sidebar itself
    if cfg("side_search_compact"):
        side_cls += " compact-search"
    if cfg("deck_levels"):
        side_cls += " deck-levels"
    if cfg("deck_color_mode") == "row":
        side_cls += " color-rows"
    return f"""
<div id="sl2" class="{E(theme)}{style_cls}{" side-hidden" if hidden else ""}" dir="rtl"{qfrom}{attributes(theme)} data-sidetoggle="{how}">
 <header class="top">
  {bar_toggle}{header}
 </header>
 <div class="body">
  <aside id="sl2-aside" class="side{side_cls}"{side_style}>
   {f'<div class="side-head">{switch}</div>' if switch else ''}
   <div class="deckhead" id="sl2-deckbtns" {'hidden' if side_mode == "books" and places else ''}>
    <div class="deckhead-row"><b>חפיסות</b>
     <button class="mini sort" data-act="side-sort" title="מיון השאלות שבעץ: {E(sort_label(), quote=True)}" aria-label="מיון">⇅</button>
     {tools}
     <span class="grow"></span>
     <button class="small soft" data-act="new-deck" title="חפיסה חדשה (תת-חפיסה – בתפריט ⋯ של חפיסה)">{icon("folder")}<span class="lbl"> חפיסה</span></button>
     <button class="small soft" data-act="add" title="שאלה חדשה (בחפיסה שנבחרה בעץ)">{icon("plus")}<span class="lbl"> שאלה</span></button>
     {mc_btn}</div>
    <label class="searchbox side-search">{icon("search")}<input id="sl2-search" placeholder="חיפוש שאלה…" aria-label="חיפוש שאלה"></label>
   </div>
   <div id="sl2-decks" class="tree" {'hidden' if side_mode == "books" and places else ''}>{deck_tree_html()}</div>
   <div id="sl2-books" class="tree" {'' if side_mode == "books" and places else 'hidden'}>{books_html() if places and side_mode == "books" else ''}</div>
   {multibar}
   <p class="legend">ירוק = לחזרה היום · כחול = חדשות{' · Ctrl/Shift+לחיצה – כמה שאלות' if multibar else ''} · אפשר לגרור לחפיסה</p>
  </aside>
  <div class="side-resize" title="גרירה – רוחב הסרגל (לחיצה כפולה מחזירה)">{toggle}</div>
  <main id="sl2-main">{main_html if main_html is not None else dashboard()}</main>
 </div>
</div>"""

