"""The home screen, drawn inside Anki's own deck list page (instead of its content).

Anki renders the deck list; this part hands it different content through the
official hook (deck_browser_will_render_content). Nothing is laid over Anki's
window, so the original page never flashes first, and Anki's own refreshes (after
reviews, syncs, edits) simply redraw this screen.

  data      the numbers and lists, read from the collection
  pages     the HTML of the frame, the trees and every page
  bridge    commands from the page (pycmd "sl2:…") and partial updates back
  actions   what the buttons do (study, decks, adding, saving a field…)
  state     small things remembered between visits
  views     which page to show when Anki redraws (the page you were on; the welcome page)
  toolbar   Anki's top toolbar taken off the screen (its buttons are on the "אנקי" page)
  web/      home.css (the four looks, night mode); home.js (the core) + add.js, exam.js, guide.js
"""

from __future__ import annotations

from typing import Any

from ..core import config, events, hooks, menu
from ..core.config import cfg
from ..core.errors import log_error
from ..core.features import Feature, is_active
from ..core.qt import lazy
from ..core.qt import mw as _mw

config.register({
    "lazy_deck_tree": True,
    "replace_home": True,
    "daily_goal": 30,
    "dash_activity_view": "calendar",
    "exam_root": "מבחנים בלבד",
    "home_look": "",
    "place_decks": False,
    "hide_anki_toolbar": True,
    "add_save_key": "ctrl_enter",
    "place_decks_detail": "full",
    "start_view": "original",
    "deck_view": "original",
    "add_layout": "card",
    "add_show_type": True,
    "add_show_toolbar": True,
    "add_open_with": "page",
    "menu_layout": "split",
    "command_strip": "original",
    "command_palette": True,  # (2.0.35) Ctrl+K on the home screen: jump to any deck or action
    "command_strip_actions": ["home", "study-all", "add", "browse", "exams", "stats", "sync", "settings"],
    "topbar_buttons": ["study-all", "add", "add-mc", "new-deck", "exams", "study", "search", "look", "backup", "sync",
                       "menu"],
    "anki_tabs": ["anki-decks", "anki-add", "anki-browse", "anki-stats", "sync", "anki-shared", "anki-create",
                  "anki-import", "anki-export", "anki-prefs"],
    # 2.0.10 – from 1.11.1 and בור סוד
    "show_forecast": True,
    "heatmap_ahead": True,
    "deck_extras": True,
    "leech_lapses": 4,
    # 2.0.12
    "card_edit_direct": True,
    "books_tree_seifim": True,
    # 2.0.13
    "side_search_compact": True,
    "deck_levels": True,
    # 2.0.14
    "home_opens_dash": True,
    # 2.0.15
    "side_mc_button": True,
    "multi_select": True,
    "deck_colors": True,
    # 2.0.16
    "deck_color_mode": "icon",
    "side_switch": True,
    # 2.0.18 – from בור סוד
    "question_from_selection": True,
    "place_reader": True,
    "books_favorites": True,
    # 2.0.19
    "deck_page_buttons_top": True,
    "add_from_deck_no_place": True,
    "quick_add_on_top": True,
    "quick_add_full_height": True,
    "side_toggle": "corner",  # (2.0.39) closing / opening the sidebar: corner / bar / edge  # (2.0.39) the quick add window: the whole height of the screen, only the width changes
})

HOME_LINK = "sl2home"
_skip_once = {"on": False}


def _addon_url(path: str) -> str:
    from ..core.config import ADDON_MODULE

    name = _mw().addonManager.addonFromModule(ADDON_MODULE)
    return f"/_addons/{name}/{path}"


def active() -> bool:
    return bool(cfg("replace_home")) and not _skip_once["on"]


def set_classic_once() -> None:
    """Anki's original deck list, once."""
    _skip_once["on"] = True
    _mw().deckBrowser.refresh()


def theme_class() -> str:
    """The home screen's look: one of theme/looks.py LOOKS ("" = by theme_preset)."""
    from ..theme.looks import look_class

    return look_class()


# ---------------------------------------------------------------- hooks


def _on_content(web_content: Any, context: Any) -> None:
    from aqt.deckbrowser import DeckBrowser

    if isinstance(context, DeckBrowser) and active():
        web_content.css.append(_addon_url("home/web/home.css"))
        web_content.css.append(_addon_url("home/web/designs.css"))
        for name in ("home", "add", "exam", "guide", "layouts"):  # the core first; the topics add to it
            web_content.js.append(_addon_url(f"home/web/{name}.js"))


def _on_render(_browser: Any, content: Any) -> None:
    _bottom_links(active())  # (runs before Anki draws the bottom bar)
    if not active():
        return
    from . import pages, state, views

    places = is_active("places")
    try:
        html = pages.frame(theme_class(), places, state.get("side_mode", "decks"), views.current_page(_pending))
    except Exception:
        log_error("home render")
        return
    # Anki puts the tree inside <table>…</table>: close it, put ours, and reopen it
    content.tree = "</table>" + html + "<table>"
    content.stats = ""


_original_links: list | None = None


def _bottom_links(empty: bool) -> None:
    """Anki's bottom bar on the deck list (Shared decks / Create deck / Import).
    It is not hidden – hiding and showing it changed the window's layout, and on some
    computers made the whole window jump or change size. Instead its buttons are
    left out while the home screen is shown, so Anki draws it empty and low."""
    global _original_links
    db = _mw().deckBrowser
    if _original_links is None:
        _original_links = list(db.drawLinks)
    db.drawLinks = [] if empty else list(_original_links)


_pending: list[Any] = []  # JavaScript (or a function) to run once the page is drawn


def _after_render(*_a: Any) -> None:
    if _skip_once["on"]:
        _skip_once["on"] = False
    while _pending:
        job = _pending.pop(0)
        if callable(job):
            try:
                job()
            except Exception:
                log_error("home after render")
        else:
            _mw().deckBrowser.web.eval(job)


def open_page(cmd: dict) -> None:
    """Another part asks for a page of the home screen (e.g. the exams)."""
    from . import bridge

    if _mw().state == "deckBrowser" and active():
        bridge.dispatch(dict(cmd))
        return
    from . import state

    if cmd.get("a") in bridge.PAGES or cmd.get("a") == "exam-run":
        state.put("view", dict(cmd))
    else:  # a page that isn't restored by itself (adding…): open it once the home screen is up
        _pending.append(lambda: bridge.dispatch(dict(cmd)))
    go_home()


def _on_js(handled: tuple, message: str, context: Any) -> tuple:
    from aqt.deckbrowser import DeckBrowser

    if not isinstance(context, DeckBrowser):
        return handled
    if message.startswith("sl2:"):
        from . import bridge

        bridge.handle(message)
        return (True, None)
    return handled


def _on_overview_bottom(link_handler: Any, links: list) -> Any:
    links.insert(0, ["D", HOME_LINK, "⌂ דף הבית"])

    def handler(url: str) -> Any:
        if url == HOME_LINK:
            go_home_dash()
            return False
        return link_handler(url)

    return handler


def go_home() -> None:
    mw = _mw()
    if mw.state == "deckBrowser":
        mw.deckBrowser.refresh()
    else:
        mw.moveToState("deckBrowser")


def go_home_dash() -> None:
    """"⌂ דף הבית" clicked (the menu bar, the study screen's bottom link): the overview – goal, streak, the
    calendar (home_opens_dash); off: the page you were on."""
    if cfg("home_opens_dash"):
        from . import state

        state.put("view", {"a": "dash"})
    go_home()


def _on_profile() -> None:
    """Apply main-window preferences when the profile opens."""
    from . import command_strip
    command_strip.apply()
    if cfg("command_strip") == "compact":
        from . import toolbar
        toolbar.apply()
    if cfg("home_opens_dash"):
        from . import state

        if (state.get("view") or {}).get("a") not in (None, "dash"):
            state.put("view", {"a": "dash"})
            _refresh()  # (in case Anki already drew the home screen with the old page)


def _refresh(*_a: Any) -> None:
    mw = _mw()
    if mw.col is not None and mw.state == "deckBrowser":
        mw.deckBrowser.refresh()


def _on_state(new: str, _old: str) -> None:
    if new != "deckBrowser":
        from ..questions import addwindow

        addwindow.close_embedded()


def _settings_saved(changed: dict) -> None:
    if {"command_strip", "command_strip_actions", "replace_home"} & changed.keys():
        from . import command_strip, toolbar
        command_strip.apply()
        toolbar.apply()
    if "menu_layout" in changed:
        menu.build()
    if "anki_tabs" in changed:
        from . import anki_tabs

        anki_tabs.build()
    if "hide_anki_toolbar" in changed or "replace_home" in changed:
        from . import toolbar

        toolbar.apply()
    if _mw().state == "deckBrowser":
        _mw().deckBrowser.refresh()


def _setup() -> None:
    from ..core.settings import add_fields, add_tab
    from ..core.settings_form import Action, Field

    # (2.0.34) the interface in one place: a style, the layers under it, a real preview
    add_tab("מראה › עיצוב", lazy("home.design_center", "build"), order=62)
    add_fields("דף הבית", [
        Field("replace_home", "דף הבית של התוסף במקום רשימת החפיסות של אנקי"),
        Field("daily_goal", "יעד יומי (שאלות)", "int", lo=1, hi=5000),
        Field("dash_activity_view", "בסקירה", "choice", choices=[("calendar", "לוח עברי"), ("heatmap", "מפת חום של השנה")]),
        Field("show_forecast", "להציג כמה חזרות מחכות מחר והשבוע (בסקירה ובדף החפיסה)"),
        Field("heatmap_ahead", "מפת החום מראה גם את ארבעת השבועות הבאים (מה שמתוכנן)"),
        Field("home_opens_dash", "\"⌂ דף הבית\" ופתיחת אנקי – מראים את הסקירה (יעד, רצף, לוח); כבוי – את הדף שהיית בו"),
    ], order=10, on_save=_settings_saved)
    add_fields("חפיסות וסרגל צד", [
        Field("deck_extras", "בדף החפיסה: שורת נתונים שקטה (זכירה, מתי יסתיימו החדשות), שאלות שנשכחות שוב ושוב, ויעד"),
        Field("leech_lapses", "שאלה \"נשכחת שוב ושוב\" אחרי (פעמים)", "int", lo=2, hi=50),
        Field("books_tree_seifim", "בעץ הספרים: השולחן ערוך עד הסעיפים (שאר הספרים – עד סימן / דף / פרק)"),
        Field("side_search_compact", "חיפוש השאלה בסרגל הצד קטן ועדין"),
        Field("side_mc_button", "כפתור \"＋ רב ברירה\" מעל עץ החפיסות"),
        Field("place_reader", "בדף מקום: \"כל השאלות כאן\" – עיון בשאלות ובתשובות לפי סדר הספר"),
        Field("books_favorites", "★ בעץ הספרים: ספרים ומקומות שלי בראש העץ"),
        Field("deck_page_buttons_top", "בדף חפיסה: \"לימוד החפיסה\", \"מבחן ותרגול\" והכפתורים – מעל המספרים"),
        Field("multi_select", "בחירת כמה שאלות בסרגל (Ctrl / Shift + לחיצה) – העברה, תגית, מקום, השהיה, מבחן, מחיקה"),
        Field("deck_colors", "צבע וסמל לחפיסות (נבחרים בתפריט ⋯ של חפיסה)"),
        Field("deck_color_mode", "הצבע של חפיסה צובע", "choice",
              choices=[("icon", "את הסמל ופס דק בצד"), ("row", "את כל השורה")]),
        Field("side_toggle", "סגירת סרגל הצד ופתיחתו", "choice",
              choices=[("corner", "חץ קטן ועדין בפינה העליונה של קצה הסרגל"),
                       ("bar", "כפתור קטן בתחילת השורה העליונה"),
                       ("edge", "רק פס דק בקצה, שמופיע כשמעבירים עליו את העכבר")]),
        Field("lazy_deck_tree", "טעינת ענפי חפיסות בפתיחה כשיש יותר מ־2,000 שאלות (כיבוי מחזיר להתנהגות הקודמת)"),
        Field("side_switch", "בראש הסרגל: הבחירה \"חפיסות / ספרים\" (כבוי – רק חפיסות, ונשאר רק ⊟ לסגירת הכול)"),
        Field("deck_levels", "בעץ החפיסות: כל רמה בעיצוב קצת שונה (ראשית גדולה ומודגשת, תת-חפיסה רגילה, עמוקה יותר – שקטה)"),
    ], order=11, on_save=_settings_saved)
    add_fields("כתיבה ועריכה", [
        Field("card_edit_direct", "שאלה נפתחת ישר לעריכה (בלי תצוגה / עריכה)"),
        Field("question_from_selection", "\"שאלה מזה\": סימון קטע בשאלה / בתשובה מציע לפתוח ממנו שאלה חדשה באותו מקום"),
        Field("add_from_deck_no_place", "שאלה חדשה מחפיסה – בלי המקום של הפעם הקודמת"),
        Field("quick_add_on_top", "חלון ההוספה המהירה תמיד מעל שאר החלונות"),
        Field("quick_add_full_height", "חלון ההוספה המהירה בכל גובה המסך – משנים רק את הרוחב (והמקור מאוצריא לידו, באותו גובה)"),
        Action("קיצור דרך \"הוספה מהירה לאנקי\" בשולחן העבודה…", lazy("questions.quickwin", "make_shortcut"),
               tip="פתיחה שלו (או Ctrl+Alt+A מכל תוכנה) מציגה רק חלון קטן להוספת שאלה. בתוך אנקי – המקש בלשונית \"קיצורים\"."),
        Field("add_layout", "הדף של שאלה חדשה", "choice",
              choices=[("card", "כרטיס (דף מעוצב)"), ("simple", "פשוט – שדות צפופים"),
                       ("side", "שאלה ותשובה זו לצד זו")]),
        Field("add_open_with", "\"שאלה חדשה\" פותח", "choice",
              choices=[("page", "את דף ההוספה של התוסף"), ("editor", "את העורך של אנקי, במקום הדף (בתוך דף הבית)"),
                       ("window", "את העורך של אנקי בחלון נפרד")]),
        Field("add_show_type", "להציג את בחירת סוג השאלה"),
        Field("add_show_toolbar", "להציג את סרגל העיצוב (מודגש, נטוי…)"),
        Field("place_decks", "לשמור בחפיסה לפי המקום"),
        Field("place_decks_detail", "החפיסה לפי המקום", "choice",
              choices=[("full", "עם ההלכות / הפרק: שולחן ערוך › יורה דעה › הלכות בשר בחלב › סימן פ״ז"),
                       ("group", "בלי: שולחן ערוך › יורה דעה › סימן פ״ז")]),
        Action("סידור השאלות שבחפיסות לפי המקום לפי ההגדרה הזו…", lazy("home.actions", "reorganize_place_decks_ui"),
               tip="מעביר רק שאלות שנמצאות בחפיסה שנוצרה לפי מקום; חפיסות אחרות לא משתנות. אפשר לבטל."),
    ], order=12, on_save=_settings_saved)
    add_fields("כפתורים ותפריטים", [
        Field("command_palette", "Ctrl+K בדף הבית: חלון חיפוש לקפיצה לכל חפיסה או פעולה"),
        Field("command_strip_actions", "פעולות בתפריט הקבוע", "order",
              choices=lazy("home.command_strip", "choices")(),
              tip="מסמנים ומסדרים. כל הפעולות האחרות נמצאות בתפריט עוד."),
        Field("hide_anki_toolbar", "להוציא את הסרגל העליון של אנקי (חפיסות, הוסף, דפדוף…) ללשונית \"אנקי\" בדף הבית"),
        Field("anki_tabs", "התפריט \"אנקי\" בשורת התפריטים (ליד ⌂ דף הבית)", "order",
              choices=lazy("home.anki_tabs", "choices")(),
              tip="הכפתורים של הסרגל העליון והתחתון הישנים של אנקי, בתפריט אחד. מסמנים ומסדרים."),
        Field("menu_layout", "תפריטי התוסף בשורת התפריטים", "choice",
              choices=[("split", "מפוצלים: לימוד · מבחנים · הוספה · ספרים · נתונים"), ("single", "תפריט אחד")]),
        Field("topbar_buttons", "השורה העליונה", "order", choices=lazy("home.pages.frame", "topbar_choices")(),
              tip="מסמנים אילו כפתורים יופיעו, ומסדרים אותם (▲ ▼ או גרירה). \"עוד\" תמיד נשאר בסוף."),
    ], order=13, on_save=_settings_saved)
    menu.add("main", "⌂  דף הבית", go_home_dash)
    menu.add("main", "רשימת החפיסות הקלאסית של אנקי", set_classic_once)
    menu.add("add", "＋  שאלה חדשה (בדף הבית)", lambda: open_page({"a": "add"}))
    menu.add("add", "☑  שאלת רב ברירה (בדף הבית)", lambda: open_page({"a": "add-type", "id": "new:mc"}))
    menu.add("add", "✚  הוספה מהירה (חלון קטן)", lazy("questions.quickwin", "open_quick"))
    menu.add("add", "⚡  הוספה מהירה מרשימה…", lambda: open_page({"a": "quick"}))
    menu.add("add", "📝  הוספה עם העורך של אנקי (בדף הבית)", lambda: open_page({"a": "add-editor"}))
    menu.add("add", "📝  הוספה עם העורך של אנקי בחלון…", lazy("questions.addwindow", "open_add_window"))
    menu.add("help", "🧭  סיור קצר בדף הבית", lambda: open_page({"a": "tour"}))
    if is_active("places"):
        menu.add("places", "🗂  סידור השאלות בחפיסות לפי המקום", lazy("home.actions", "reorganize_place_decks_ui"))
    hooks.on("webview_will_set_content", _on_content, "home content")
    hooks.on("webview_will_set_content", lazy("home.toolbar", "on_content"), "home: Anki's toolbar")
    hooks.on("deck_browser_will_render_content", _on_render, "home render")
    hooks.on("deck_browser_did_render", _after_render, "home after render")
    hooks.filter("webview_did_receive_js_message", _on_js, "home commands")
    hooks.filter("overview_will_render_bottom", _on_overview_bottom, "home overview link")
    hooks.on("main_window_did_init", lazy("home.anki_tabs", "build"), "home menu bar tabs")
    hooks.on("main_window_did_init", lazy("questions.quickwin", "install"), "quick add: key and desktop shortcut")
    hooks.on("profile_will_close", lazy("home.command_strip", "hide"), "command strip close")
    hooks.on("profile_will_close", lazy("questions.quickwin", "close"), "quick add: close")
    config.on_change(lazy("questions.quickwin", "apply_key"))
    hooks.on("state_did_change", _on_state, "home: close the embedded editor")
    for name in ("schedule_changed", "places_changed", "decks_changed"):
        events.listen(name, _refresh)
    events.listen("home_open", open_page)
    events.listen("look_changed", lazy("home.command_strip", "apply"))  # (the strip's colours follow the look)
    events.listen("question_from", lazy("home.actions", "question_from"))
    events.listen("ensure_place_decks", lazy("home.actions", "ensure_place_decks"))
    events.listen("move_to_place_decks", lazy("home.actions", "move_to_place_decks"))


FEATURE = Feature(
    key="home", title="דף הבית", setting="home_enabled", setup=_setup, on_profile=_on_profile,
    description="דף הבית החדש בתוך רשימת החפיסות של אנקי: לימוד יומי על הכול, עץ החפיסות ועץ הספרים, יעד, רצף, "
                "לוח עברי, דף חפיסה, שאלה נקייה עם עריכה, הוספת שאלה ככרטיס, \"מה למדתי\". "
                "כשכבוי: רשימת החפיסות הרגילה של אנקי.")
