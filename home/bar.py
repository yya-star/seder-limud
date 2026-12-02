"""(2.0.47) The one bar: the home screen's top row, which can also be shown on every screen.

One list of actions (ACTIONS), one HTML builder (html), one look (home.css / designs.css). The same bar is drawn
either inside the home page (pages.frame) or inside Anki's own top toolbar, which Anki shows on every screen –
so there is no second toolbar to keep in step. Settings:

  bar_items        the order: action ids, "spacer", "separator", "group:<id>"
  bar_groups       {id: {"title": str, "items": [action ids]}} – a button that opens a menu
  bar_style        home (like the home style; on the regular style this is the original look) / original / compact
  bar_display      auto / both / icons / text
  bar_size         small / normal / large
  bar_where        home: only on the home screen; all: on every screen (inside Anki's top toolbar)
  home_layout      where it is on the home screen: original (top) / rail (side – icons only) / dock (bottom)
  bar_anki_menus   (2.0.49) Anki's menus (קובץ, עריכה…) in a button of the bar, the menu bar squeezed – home/anki_menus.py
  hide_anki_toolbar  True: our bar instead of Anki's toolbar (Anki's buttons: in our bar or in the menu bar "אנקי")
                     False: Anki's toolbar as usual (with ours under it, when bar_everywhere)
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from typing import Any

from ..core.config import cfg
from ..core.errors import log_error
from .pages.common import E, icon


@dataclass(frozen=True)
class Act:
    title: str            # the name in the editor and in menus
    label: str            # the text on the button
    icon: str
    tip: str
    cmd: dict             # what the button sends (the home page's command, or {"a": "bar-run", "id": …})
    small: bool = False   # in the original look: an icon-only button after the gap
    part: str = ""        # needs this part of the add-on to be on
    anki: bool = False    # one of Anki's own buttons (in our bar or in the menu bar "אנקי")


def _c(a: str, **kw: Any) -> dict:
    return {"a": a, **kw}


ACTIONS: dict[str, Act] = {
    "study-all": Act("לימוד יומי", "לימוד יומי", "play", "כל מה שממתין היום, מכל החפיסות", _c("study-all")),
    "add": Act("שאלה חדשה (של התוסף)", "שאלה חדשה", "plus", "שאלה חדשה – המקום בספר מזוהה לבד", _c("add")),
    "add-mc": Act("שאלת רב ברירה", "רב ברירה", "list", "שאלה חדשה עם תשובה נכונה ומסיחים", _c("add-type", id="new:mc")),
    "quick-list": Act("הוספה מהירה מרשימה", "הוספה מהירה", "bolt", "הוספה מהירה מרשימה", _c("quick")),
    "quick-window": Act("חלון הוספה מהירה", "הוספה מהירה", "bolt", "חלון קטן להוספת שאלה",
                        _c("bar-run", id="quick-window")),
    "new-deck": Act("חפיסה חדשה", "חפיסה", "plus", "חפיסה חדשה (תת-חפיסה – בסרגל הצד)", _c("new-deck")),
    "exams": Act("מבחן ותרגול", "מבחן ותרגול", "check", "מבחן או תרגול על חפיסה, מקום או תגית – בלי לשנות את לוח החזרות",
                 _c("exams"), part="exams"),
    "study": Act("לימוד מותאם", "לימוד מותאם", "spark", "לימוד על חפיסה, מקום או תגית שבחרתם – נספר בלוח החזרות",
                 _c("study"), part="exams"),
    "dash": Act("דף הבית (הסקירה)", "בית", "home", "הסקירה: יעד, רצף, לוח עברי", _c("dash"), small=True),
    "anki": Act("הדף \"אנקי\" (כל הכפתורים של אנקי)", "אנקי", "deck",
                "אנקי: הכפתורים של אנקי עצמו – דפדוף, סטטיסטיקה, ייבוא, חפיסות משותפות…", _c("anki"), small=True),
    "look": Act("מראה", "מראה", "look", "מראה – לכל התוסף", _c("look"), small=True),
    "backup": Act("גיבוי מלא עכשיו", "גיבוי", "download", "גיבוי מלא עכשיו – האוסף, ההגדרות ונתוני התוסף",
                  _c("backup"), small=True, part="data"),
    "settings": Act("הגדרות התוסף", "הגדרות", "gear", "הגדרות התוסף", _c("settings"), small=True),
    # Anki's own buttons (its top toolbar and the deck list's bottom bar)
    "anki-browse": Act("דפדוף", "דפדוף", "search", "הדפדפן של אנקי", _c("anki-browse"), small=True, anki=True),
    "anki-add": Act("חלון ההוספה של אנקי", "הוספה (אנקי)", "plus", "חלון ההוספה של אנקי, בחפיסה שנבחרה",
                    _c("bar-run", id="anki-add"), small=True, anki=True),
    "anki-stats": Act("סטטיסטיקה", "סטטיסטיקה", "calendar", "ההתקדמות שלך", _c("anki-stats"), small=True, anki=True),
    "sync": Act("סינכרון", "סנכרון", "sync", "סנכרון עם AnkiWeb", _c("sync"), small=True, anki=True),
    "anki-decks": Act("רשימת החפיסות הקלאסית של אנקי", "רשימת אנקי", "list", "הרשימה הרגילה של אנקי (פעם אחת)",
                      _c("anki-decks"), small=True, anki=True),
    "anki-shared": Act("קבלת חפיסות משותפות", "חפיסות משותפות", "import", "חפיסות שאחרים שיתפו ב-AnkiWeb",
                       _c("anki-shared"), small=True, anki=True),
    "anki-create": Act("יצירת חפיסה (אנקי)", "יצירת חפיסה", "deck", "חפיסה חדשה", _c("anki-create"), small=True, anki=True),
    "anki-import": Act("ייבוא קובץ", "ייבוא", "import", "ייבוא חפיסה או קובץ", _c("anki-import"), small=True, anki=True),
    "anki-export": Act("ייצוא", "ייצוא", "download", "ייצוא חפיסה או האוסף", _c("anki-export"), small=True, anki=True),
    "anki-prefs": Act("העדפות של אנקי", "העדפות אנקי", "gear", "ההגדרות של אנקי עצמו", _c("anki-prefs"), small=True,
                      anki=True),
}
SPACER, SEPARATOR, GROUP = "spacer", "separator", "group:"
MENU, SETTINGS = "menu:", "settings:"  # (2.0.52) an item of Anki's menus (by its path); a tab of the settings
# Anki's own buttons, in the order of its two bars – also the menu "אנקי" (anki_tabs.py) and the page "אנקי" (pages/anki.py)
ANKI_KEYS = ["anki-decks", "anki-add", "anki-browse", "anki-stats", "sync", "anki-shared", "anki-create", "anki-import",
             "anki-export", "anki-prefs"]
assert set(ANKI_KEYS) == {k for k, a in ACTIONS.items() if a.anki}
DEFAULT_ITEMS = ["study-all", "add", "add-mc", "new-deck", "exams", "study", SPACER, "look", "backup", "sync"]
# commands that show a page of the home screen: from another screen they go home first
PAGE_CMDS = {"add", "add-type", "quick", "exams", "study", "anki", "dash", "tour", "library"}
STYLES = [("home", "כמו סגנון דף הבית (במראה הרגיל – המראה המקורי)"), ("original", "מקורי – כפתור לימוד בולט, כפתורים עם כיתוב"),
          ("compact", "קומפקטי – שורה שקטה ונמוכה"), ("anki", "כמו הסרגל של אנקי – מילים שטוחות במרכז")]
DISPLAYS = [("auto", "לפי העיצוב"), ("both", "סמל וכיתוב"), ("below", "סמל וכיתוב מתחתיו"), ("icons", "סמלים בלבד"),
            ("text", "כיתוב בלבד")]
# (2.0.50) one button its own way (bar_button_display: {action id: one of these}); "" – like the bar
BUTTON_DISPLAYS = [("", "כמו בסרגל"), ("both", "סמל וכיתוב"), ("below", "סמל וכיתוב מתחתיו"), ("icons", "סמל בלבד"),
                   ("text", "כיתוב בלבד")]
SIZES = [("small", "קטן"), ("normal", "רגיל"), ("large", "גדול")]
POSITIONS = [("original", "למעלה"), ("rail", "בצד – סמלים בלבד (בדף הבית)"), ("dock", "למטה (בדף הבית)")]
WHERE = [("home", "רק בדף הבית"), ("all", "בכל המסכים (גם בלימוד) – בתוך הסרגל העליון של אנקי")]


# ---------------------------------------------------------------- what is in the bar


# ---------------------------------------------------------------- (2.0.52) items of Anki's menus, tabs of the settings


def _clean(text: str) -> str:
    import re

    return re.sub(r"&(?!&)", "", text or "").replace("&&", "&").strip()


def menu_entries() -> list[tuple[str, Any]]:
    """Every command in the menu bar (Anki's menus, other add-ons', ours), as (path, QAction). Menus that are only
    filled when opened are not listed."""
    from aqt import mw

    out: list[tuple[str, Any]] = []

    def walk(actions: Any, prefix: str) -> None:
        for a in actions:
            if a.isSeparator():
                continue
            title = _clean(a.text())
            if not title:
                continue
            path = f"{prefix} › {title}" if prefix else title
            if a.menu() is not None:
                walk(a.menu().actions(), path)
            else:
                out.append((path, a))

    try:
        walk(mw.form.menubar.actions(), "")
    except Exception:
        log_error("bar: Anki's menus")
    return out


def menu_action(path: str) -> Any:
    return next((a for p, a in menu_entries() if p == path), None)


def settings_tabs() -> list[str]:
    from ..core import settings

    names = [name for _o, name, _b in sorted(settings._tabs, key=lambda t: t[0])]
    return names + ["חלקי התוסף"]


def act(key: str) -> Act | None:
    """The action of an item: one of ACTIONS, an item of Anki's menus, or a tab of the settings."""
    if key in ACTIONS:
        return ACTIONS[key]
    if key.startswith(MENU):
        path = key[len(MENU):]
        last = path.split(" › ")[-1]
        return Act(f"אנקי › {path}", last, "list", path, _c("bar-run", id=key), part="")
    if key.startswith(SETTINGS):
        tab = key[len(SETTINGS):]
        return Act(f"הגדרות › {tab}", tab, "gear", f"פתיחת הלשונית \"{tab}\" בהגדרות", _c("bar-run", id=key))
    return None


def available(key: str) -> bool:
    from ..core.features import is_active

    if key.startswith(MENU):
        return menu_action(key[len(MENU):]) is not None
    if key.startswith(SETTINGS):
        return key[len(SETTINGS):] in settings_tabs()
    a = ACTIONS.get(key)
    if a is None:
        return False
    if a.part and not is_active(a.part):
        return False
    if key in ("exams", "study") and not cfg("replace_home"):
        return False
    return True


def groups() -> dict[str, dict]:
    g = cfg("bar_groups")
    if not isinstance(g, dict):
        return {}
    out = {}
    for gid, v in g.items():
        if isinstance(v, dict) and isinstance(v.get("title"), str):
            items = [k for k in (v.get("items") or []) if isinstance(k, str) and k in ACTIONS]
            out[str(gid)] = {"title": v["title"].strip() or "קבוצה", "items": items}
    return out


def items() -> list[str]:
    """The bar's items, as saved – unknown ids dropped, each action once."""
    raw = cfg("bar_items")
    if not isinstance(raw, list):
        raw = DEFAULT_ITEMS
    gs = groups()
    out: list[str] = []
    seen: set[str] = set()
    for k in raw:
        if not isinstance(k, str):
            continue
        if k in (SPACER, SEPARATOR):
            out.append(k)
        elif k.startswith(GROUP) and k[len(GROUP):] in gs and k not in seen:
            out.append(k)
            seen.add(k)
        elif (k in ACTIONS or k.startswith((MENU, SETTINGS))) and k not in seen:
            out.append(k)
            seen.add(k)
    return out


def shown_items() -> list[str]:
    """What is drawn: the available ones; groups with nothing available are left out."""
    gs = groups()
    out = []
    for k in items():
        if k.startswith(GROUP):
            if any(available(x) for x in gs[k[len(GROUP):]]["items"]):
                out.append(k)
        elif k in (SPACER, SEPARATOR) or available(k):
            out.append(k)
    return out


def style() -> str:
    v = cfg("bar_style")
    return v if v in dict(STYLES) else "home"


def display() -> str:
    if position() == "rail":
        return "icons"
    v = cfg("bar_display")
    v = v if v in dict(DISPLAYS) else "auto"
    if v == "auto" and style() == "anki":  # (2.0.53) Anki's bar: words only
        return "text"
    return v


def button_display(key: str, disp: str) -> str:
    """How this one button shows: its own choice (not at the side – there it is icons only), else the bar's."""
    if disp == "icons" and position() == "rail":
        return "icons"
    own = cfg("bar_button_display")
    v = own.get(key) if isinstance(own, dict) else None
    return v if v in dict(BUTTON_DISPLAYS) and v else disp


def size() -> str:
    v = cfg("bar_size")
    return v if v in dict(SIZES) else "normal"


def position() -> str:
    v = cfg("home_layout")
    return v if v in dict(POSITIONS) else "original"


def ours() -> bool:
    """Our bar instead of Anki's toolbar (while the home screen of the add-on is on)."""
    from . import active

    return bool(cfg("hide_anki_toolbar")) and active()


def everywhere() -> bool:
    """The bar on every screen – drawn inside Anki's top toolbar (so not again in the home page)."""
    from . import active

    return cfg("bar_where") == "all" and active()


# ---------------------------------------------------------------- the HTML


def _button(key: str, total: int | None, disp: str) -> str:
    a = act(key)
    attrs = " ".join(f'data-{k}="{E(str(v), quote=True)}"' for k, v in a.cmd.items() if k != "a")
    attrs = f'data-act="{a.cmd["a"]}" data-bar="{key}"' + (f" {attrs}" if attrs else "")
    tip = E(a.tip, quote=True)
    label = E(a.label)
    disp = button_display(key, disp)
    if disp == "below":  # (2.0.50) the label under the icon
        attrs += ' data-show="below"'
    if key == "study-all" and disp in ("auto", "both", "text", "below"):
        sub = f' <span class="sub" id="sl2-total">{total} ממתינות</span>' if total is not None else ""
        ic = "" if disp == "text" else icon(a.icon) + " "
        if disp == "below":
            return f'<button class="primary big" {attrs} title="{tip}">{icon(a.icon)}<span>{label}{sub}</span></button>'
        return f'<button class="primary big" {attrs} title="{tip}">{ic}{label}{sub}</button>'
    if disp == "below":
        return f'<button class="ghost" {attrs} title="{tip}">{icon(a.icon)}<span>{label}</span></button>'
    small = disp == "icons" or (disp == "auto" and a.small)
    if small:
        badge = (f'<span class="badge" id="sl2-total">{total}</span>' if key == "study-all" and total else "")
        return (f'<button class="icon" {attrs} aria-label="{E(a.label, quote=True)}" title="{tip}">'
                f'{icon(a.icon)}{badge}</button>')
    ic = "" if disp == "text" else icon(a.icon) + " "
    return f'<button class="ghost" {attrs} title="{tip}">{ic}{label}</button>'


def _group_button(gid: str, title: str, disp: str) -> str:
    t = E(title, quote=True)
    if disp == "icons":
        return (f'<button class="icon" data-act="bar-group" data-id="{E(gid, quote=True)}" aria-label="{t}" '
                f'title="{t}">{icon("more")}</button>')
    return f'<button class="ghost" data-act="bar-group" data-id="{E(gid, quote=True)}" title="{t}">{E(title)} ▾</button>'


def buttons_html(total: int | None) -> str:
    """The buttons, in the chosen order, and "עוד" at the end. The original rule stays: with no gap chosen, a gap
    comes before the first small button after a big one (the small ones go to the far side)."""
    disp = display()
    gs = groups()
    order = shown_items()
    parts: list[str] = []
    if cfg("bar_anki_menus"):  # (2.0.49) Anki's menus, first – where the menu bar was
        t = "תפריטי אנקי: קובץ, עריכה, כלים… (ושל תוספים אחרים)"
        parts.append(f'<button class="icon" data-act="bar-menus" data-bar="menus" aria-label="תפריטים" title="{t}">'
                     f'{icon("list")}</button>' if disp == "icons" else
                     f'<button class="ghost" data-act="bar-menus" data-bar="menus" title="{t}">{icon("list")} תפריטים</button>')
    gap = SPACER in order
    wide = False
    for k in order:
        if k == SPACER:
            parts.append('<span class="grow"></span>')
            continue
        if k == SEPARATOR:
            parts.append('<span class="bar-sep" aria-hidden="true"></span>')
            continue
        if k.startswith(GROUP):
            gid = k[len(GROUP):]
            html = _group_button(gid, gs[gid]["title"], disp)
        else:
            html = _button(k, total, disp)
        is_icon = html.startswith('<button class="icon"')
        if not gap and is_icon and wide:
            parts.append('<span class="grow"></span>')
            gap = True
        wide = wide or not is_icon
        parts.append(html)
    parts.append(f'<button class="icon bar-more" data-act="menu" data-bar="more" aria-label="עוד" '
                 f'title="עוד: כל הפעולות, הסיור, ההגדרות">{icon("more")}</button>')
    return "\n  ".join(parts)


def header_attrs(host: str = "home") -> str:
    """data attributes on the bar's <header> (never classes on #sl2 – the look tests compare it exactly)."""
    attrs = []
    st = style()
    if st != "home":
        attrs.append(f'data-bar-style="{st}"')
    d = display()
    if d != "auto":
        attrs.append(f'data-bar-display="{d}"')
    s = size()
    if s != "normal":
        attrs.append(f'data-bar-size="{s}"')
    if host != "home":
        attrs.append(f'data-bar-host="{host}"')
    return (" " + " ".join(attrs)) if attrs else ""


# ---------------------------------------------------------------- the bar inside Anki's top toolbar


def toolbar_host() -> str:
    """What Anki's top toolbar shows: "anki" (as usual), "empty" (nothing – our bar is in the home page),
    "ours" (our bar instead of Anki's buttons), "both" (Anki's buttons and ours under them)."""
    from . import active

    if not active():
        return "anki"
    if everywhere():
        return "ours" if ours() else "both"
    return "empty" if ours() else "anki"


_STANDARD_LINKS = ("decks", "add", "browse", "stats", "sync")


def other_links(body: str) -> str:
    """Links that other add-ons put in Anki's toolbar (top_toolbar_did_init_links) – kept in our bar."""
    out = []
    for m in re.finditer(r"<a\b[^>]*>.*?</a>", body, re.S):
        tag = m.group(0)
        idm = re.search(r'\bid="([^"]*)"', tag)
        if idm and idm.group(1) in _STANDARD_LINKS:
            continue
        if "pycmd" not in tag and "onclick" not in tag:
            continue
        out.append(tag)
    return "".join(out)


EMPTY = ("<style>html, body { height: 0 !important; min-height: 0 !important; margin: 0 !important; "
         "padding: 0 !important; overflow: hidden !important; } body > * { display: none !important; }</style>")
HOST_CSS = """<style>
html, body { margin: 0 !important; padding: 0 !important; overflow: hidden; height: auto !important; }
body:has(#sl2) { overflow: hidden; }
#sl2[data-host="bar"] { position: static !important; inset: auto; display: block !important; z-index: auto;
  background: transparent !important; }
#sl2[data-host="bar"] > header.top { flex-wrap: nowrap; overflow: hidden; }
#sl2[data-host="bar"] .bar-extra { display: inline-flex; gap: 4px; align-items: center; }
#sl2[data-host="bar"] .bar-extra a { color: var(--text); text-decoration: none; padding: 4px 8px; border-radius: 6px; }
#sl2[data-host="bar"] .bar-extra a:hover { background: var(--soft); }
</style>"""


def standalone_html(total: int | None, host: str, extra: str = "") -> str:
    """The bar alone, in an #sl2 of its own (the look's class and colours) – in Anki's toolbar and in the editor's
    preview. The same buttons and CSS as in the home page."""
    from . import theme_class
    from ..theme.palette import attributes

    theme = theme_class()
    st = cfg("home_style") or "default"
    style_cls = f" style-{E(st)}" if st != "default" and style() == "home" else ""
    return (f'<div id="sl2" class="{E(theme)}{style_cls}" dir="rtl" data-host="bar"{attributes(theme)}>'
            f'<header class="top"{header_attrs(host)}>{buttons_html(total)}'
            f'{f"<span class=bar-extra>{extra}</span>" if extra else ""}</header></div>')


def toolbar_body(original: str, total: int | None) -> str:
    extra = other_links(original) if toolbar_host() == "ours" else ""
    bar = standalone_html(total, "toolbar", extra)
    if toolbar_host() == "ours":  # Anki's own links stay in the page (its scripts use them), not on the screen
        return f'<div style="display:none">{original}</div>{bar}'
    return original + bar


def on_toolbar_content(web_content: Any, context: Any) -> None:
    """webview_will_set_content for Anki's top toolbar."""
    import aqt.toolbar

    top = getattr(aqt.toolbar, "TopToolbar", None)
    if not (isinstance(top, type) and isinstance(context, top)):
        return
    try:
        host = toolbar_host()
        if host == "empty":
            web_content.head += EMPTY
            return
        if host == "anki":
            return
        from . import _addon_url

        web_content.css.append(_addon_url("home/web/home.css"))
        web_content.css.append(_addon_url("home/web/designs.css"))
        web_content.js.append(_addon_url("home/web/bar.js"))
        from ..theme.palettes import style

        web_content.head += HOST_CSS + style("home")
        web_content.body = toolbar_body(web_content.body or "", due_total())
    except Exception:
        log_error("bar in Anki's toolbar")  # Anki's own toolbar stays as it was


def due_total() -> int | None:
    from aqt import mw

    if mw.col is None:
        return None
    try:
        from . import data

        return data.due_totals(data.due_tree())["total"]
    except Exception:
        log_error("bar: due total")
        return None


def redraw_toolbar(*_a: Any) -> None:
    from aqt import mw

    try:
        if getattr(mw, "toolbar", None) is not None:
            mw.toolbar.draw()
    except Exception:
        log_error("toolbar redraw")


_count_timer: list[Any] = []


def refresh_count(*_a: Any) -> None:
    """The number on "לימוד יומי" in Anki's toolbar, after answers and screen changes – only the number is
    changed (no redraw), at most once in 1.5 seconds."""
    if toolbar_host() not in ("ours", "both") or "study-all" not in shown_items():
        return
    from aqt import mw
    from aqt.qt import QTimer

    if not _count_timer:
        t = QTimer(mw)
        t.setSingleShot(True)
        t.setInterval(1500)
        t.timeout.connect(_set_count)
        _count_timer.append(t)
    _count_timer[0].start()


def _set_count() -> None:
    from aqt import mw

    total = due_total()
    if total is None or getattr(mw, "toolbar", None) is None:
        return
    mw.toolbar.web.eval(f"window.SL2BAR && SL2BAR.count({int(total)});")


def stop(*_a: Any) -> None:
    for t in _count_timer:
        t.stop()


_SIGNATURE_KEYS = ("bar_anki_menus", "bar_button_display", "bar_items", "bar_groups", "bar_style", "bar_display", "bar_size", "bar_where", "home_layout",
                   "hide_anki_toolbar", "replace_home", "home_style", "home_look", "palette_overrides",
                   "exams_enabled", "data_enabled")
_last: dict[str, Any] = {}


def _signature() -> str:
    return json.dumps([cfg(k) for k in _SIGNATURE_KEYS], sort_keys=True, default=str)


def on_config_change() -> None:
    """After any settings change (the editor, the design center, the look menu…): redraw Anki's toolbar only if
    something it shows changed, and only if it shows (or showed) the bar."""
    sig = _signature()
    old_host = _last.get("host")
    if sig == _last.get("sig"):
        return
    _last["sig"] = sig
    host = toolbar_host()
    _last["host"] = host
    if old_host is None and host == "anki":
        return  # the first look, nothing of ours in Anki's toolbar
    if host != "anki" or old_host != "anki":
        redraw_toolbar()


def redraw_if_shown(*_a: Any) -> None:
    if toolbar_host() in ("ours", "both"):
        redraw_toolbar()


# ---------------------------------------------------------------- clicks


def handle_toolbar_message(handled: tuple, message: str, context: Any) -> tuple:
    """pycmd("sl2:{…}") from the bar inside Anki's toolbar."""
    import aqt.toolbar

    top = getattr(aqt.toolbar, "TopToolbar", None)
    if not (isinstance(top, type) and isinstance(context, top)) or not message.startswith("sl2:"):
        return handled
    try:
        cmd = json.loads(message[4:])
        if isinstance(cmd, dict):
            run_cmd(cmd)
    except Exception:
        log_error("bar command")
    return (True, None)


def run_cmd(cmd: dict) -> None:
    """A command from the bar on any screen: a page of the home screen goes home first."""
    from . import go_home_dash, open_page
    from .bridge import dispatch

    a = cmd.get("a", "")
    if a == "dash":
        go_home_dash()
    elif a in PAGE_CMDS:
        open_page(cmd)
    else:
        dispatch(cmd)


def run(key: str) -> None:
    """Run one action by its id (menus, "עוד", groups, Ctrl+K)."""
    if act(key) is None or not available(key):
        return
    if key.startswith(MENU):  # the original command of Anki's menu (its state, its other add-on…)
        a = menu_action(key[len(MENU):])
        if a is not None and a.isEnabled():
            a.trigger()
        return
    if key.startswith(SETTINGS):
        from ..core.settings import open_settings

        open_settings(key[len(SETTINGS):])
        return
    if key == "quick-window":
        from ..questions.quickwin import open_quick

        open_quick()
    elif key == "anki-add":
        from . import actions, state

        actions.open_anki_add(state.get("current_deck"))
    else:
        run_cmd(dict(ACTIONS[key].cmd))


def _add(menu: Any, key: str) -> None:
    a = act(key)
    entry = menu.addAction(a.title)
    entry.triggered.connect(lambda _c=False, k=key: _safe_run(k))


def _safe_run(key: str) -> None:
    try:
        run(key)
    except Exception:
        log_error(f"bar: {key}")


def group_menu(gid: str) -> None:
    from aqt import mw
    from aqt.qt import QCursor

    from ..core.ui import menu as styled_menu

    g = groups().get(gid)
    if not g:
        return
    m = styled_menu(mw)
    for k in g["items"]:
        if available(k):
            _add(m, k)
    m.exec(QCursor.pos())


def more_menu(hidden: list[str] | None = None) -> None:
    """"עוד": what didn't fit in the width, the actions that are not in the bar, and the usual extras."""
    from aqt import mw
    from aqt.qt import QCursor

    from ..core.settings import open_settings
    from ..core.ui import menu as styled_menu
    from . import set_classic_once

    m = styled_menu(mw)
    in_bar = set(items())
    for gid in groups():
        if GROUP + gid in in_bar:
            in_bar.update(groups()[gid]["items"])
    for k in hidden or []:
        if act(k) is not None and available(k):
            _add(m, k)
    if hidden:
        m.addSeparator()
    rest = [k for k in ACTIONS if k not in in_bar and available(k) and not ACTIONS[k].anki]
    if rest:
        sub = m.addMenu("פעולות נוספות")
        for k in rest:
            _add(sub, k)
    anki_rest = [k for k in ANKI_KEYS if k not in in_bar and available(k)]
    if anki_rest:
        sub = m.addMenu("אנקי")
        for k in anki_rest:
            _add(sub, k)
    m.addSeparator()
    from ..core import features

    if features.is_active("exams"):
        m.addAction("מרכז המבחנים", lambda: run_cmd({"a": "exams", "new": 1, "focus": "center"}))
    m.addAction("סיור קצר בדף הבית", lambda: run_cmd({"a": "tour"}))
    m.addAction("רשימת החפיסות הקלאסית של אנקי", set_classic_once)
    m.addSeparator()
    from . import anki_menus

    if anki_menus.squeezed():
        m.addAction("החזר את שורת התפריטים של אנקי", anki_menus.turn_off)
    m.addAction("עריכת הסרגל…", lambda: open_settings("כפתורים ותפריטים"))
    m.addAction("הגדרות התוסף…", lambda: open_settings())
    m.exec(QCursor.pos())


def choices() -> list[tuple[str, str]]:
    return [(k, a.title) for k, a in ACTIONS.items()]
