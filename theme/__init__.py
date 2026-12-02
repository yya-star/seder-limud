"""The look: colour themes, light / dark / by the hour, eye comfort, fonts and sizes,
the card style, and the coloured menu bar / dark title bar (Windows).

  theme    colours and style sheets for every screen (from "סדר לימוד" 1.x)
  chrome   the menu bar colour and the Windows title bar
  looks    the four looks (שקט / בור סוד / קלף / כהה) shared by every screen; apply_look
  webchrome  Anki's own bars (top toolbar, bottom bars) in the look – web/chrome.css
  rtl      editor fields right-to-left (once on first open, and a button for all)
"""

from __future__ import annotations

from ..core import config, hooks
from ..core.features import Feature
from ..core.qt import lazy
from ..core.ui import set_style_provider

config.register({
    "theme_preset": 'bor_sod',
    "color_mode": "auto",
    "dark_from_hour": 20,
    "dark_until_hour": 7,
    "eye_comfort": "normal",
    "ui_style": 'minimal',
    "ui_font_family": "",
    "ui_size": "normal",
    "answer_button_style": "filled",
    "style_menubar": False,
    "dark_titlebar": True,
    "auto_rtl_fields": True,
    # 2.0.10 – Anki's own windows (from בור סוד)
    "style_stats": False,
    "nice_tooltips": False,
    "browser_sidebar": False,
    "palette_overrides": {'contrast': {'accent': '#69699d', 'panel': '#ececec'}},  # (29-Astra) מראה › צבעים: own colours per look
    "fit_narrow_ui": True,  # (2.0.46, from 40) settings, design center, home page and quick add fit a narrow window
    "compact_menus": True,  # (2.0.46, from 40) less room around menu lines
    "menus_style": True,  # (2.0.37) the add-on's menus rounded and in the look's colours
    "anki_windows_style": False,  # (2.0.38) Anki's browser, add and edit windows in the look (each window alone)
    "home_style": 'workspace',
    "home_layout": "original",
    # 2.0.20 – windows without the Windows frame (from בור סוד; off by default)
    "frameless_windows": False,
})

# the home screen's style (shape of the bars, buttons and rows) – on top of the colours of the look
# (2.0.34) the look of the parts – buttons, frames, density; the screens and the navigation are chosen apart
HOME_STYLES = [("default", "רגיל"), ("classic", "כמו בגרסה 1 – סרגל צד וכפתורים רכים"),
               ("clean", "נקי – סרגל שטוח, כפתור ראשי אחד, הרבה אוויר"),
               ("workspace", "צפוף – כפתורים קטנים ושטוחים, הרבה מידע (שולחן עבודה)"),
               ("dashboard", "כרטיסים – מספרים גדולים, פינות מעוגלות (לוח בקרה)"),
               ("library", "רך – כפתורים מעוגלים ואריחים מרווחים (ספרייה)"),
               ("focus", "שקט – בלי מסגרות ומעט צבע (מיקוד)")]


def _look_saved(changed: dict) -> None:
    from .looks import apply_look, redraw

    if changed.keys() & {"anki_windows_style", "compact_menus", "theme_preset", "color_mode", "eye_comfort", "home_look",
                         "palette_overrides"}:
        from .ankiwindows import restyle

        restyle()
    if "compact_menus" in changed:  # the menus in Anki's menu bar are built once – build them again
        from ..core import menu

        menu.build()
    if "nice_tooltips" in changed:
        from .ankiwide import apply_tooltips

        apply_tooltips()
    if changed.get("home_look"):
        apply_look(changed["home_look"])
    else:
        redraw()


def _setup() -> None:
    from ..core.settings import add_fields, add_tab
    from ..core.settings_form import Action, Field, Heading
    from .palette import build as colors_page

    # (29-Astra) the look is chosen on "מראה › צבעים" (with a preview and own colours) – not twice
    add_tab("מראה › צבעים", colors_page, order=61)
    add_fields("מראה › כללי", [
        Heading("כאן: החלונות של התוסף ושל אנקי. סגנון הממשק והפריסה – \"מראה › עיצוב\"; הערכה – \"מראה › צבעים\"; הכרטיס וכפתורי התשובה – \"מראה › מסך הלימוד\""),
        Field("fit_narrow_ui", "התאמה לחלון צר",
              tip="חלון ההגדרות, מרכז העיצוב, דף הבית וההוספה המהירה מסתדרים גם ברוחב קטן: גלילה לגובה, "
                  "תוויות נעטפות ורשימות קצרות. חלון ההגדרות משתנה בפתיחה הבאה שלו."),
        Field("compact_menus", "תפריטים צפופים יותר", tip="פחות ריווח סביב כל שורה בתפריטי התוסף ובחיפוש Ctrl+K."),
        Field("color_mode", "החלונות: בהיר / כהה", "choice",
              choices=[("auto", "כמו אנקי"), ("light", "תמיד בהיר"), ("dark", "תמיד כהה"), ("time", "לפי השעה")]),
        Field("dark_from_hour", "כהה משעה", "int", lo=0, hi=23),
        Field("dark_until_hour", "עד שעה", "int", lo=0, hi=23),
        Field("eye_comfort", "נוחות לעיניים", "choice", choices=[("normal", "רגיל"), ("soft", "רך (רקע נייר)"),
                                                                  ("warm_night", "לילה חם")]),
        Field("ui_style", "סגנון החלונות של התוסף (ההגדרות, המבחנים…)", "choice", choices=[("elegant", "אלגנטי"), ("book", "ספר / דף גמרא"),
                                                              ("minimal", "מינימליסטי"), ("compact", "קומפקטי")]),
        Field("answer_button_style", "כפתורי הדירוג במבחן ובתרגול", "choice",
              choices=[("filled", "צבעוניים (ירוק / כתום / אדום)"), ("outline", "רגילים – מסגרת בלבד")]),
        Field("ui_size", "גודל הכתב בחלונות", "choice", choices=[("small", "קטן"), ("normal", "רגיל"), ("large", "גדול"),
                                                                 ("xlarge", "גדול מאוד")]),
        Field("ui_font_family", "גופן החלונות (ריק = ברירת מחדל)", "text"),
        Field("style_menubar", "שורת התפריט של אנקי בצבעי התוסף"),
        Field("dark_titlebar", "כותרת חלון כהה (Windows)"),
        Field("auto_rtl_fields", "בפעם הראשונה: שדות עם עברית בעורך נכתבים מימין לשמאל",
              tip="קורה פעם אחת בלבד, בפתיחת הפרופיל; לא משנה שאלות, רק את כיוון הכתיבה בעורך."),
        Action("הפיכת כל השדות של כל סוגי השאלות לימין לשמאל…", lazy("theme.rtl", "all_now")),
        Heading("החלונות של אנקי עצמו"),
        Field("anki_windows_style", "הדפדפן וחלונות ההוספה והעריכה של אנקי בעיצוב התוסף: שדות וכפתורים מעוגלים, ריווח, "
                                    "כותרות טבלה ובחירה בצבעי המראה (צבעי השורות של אנקי – דגלים, השהיה – נשארים)"),
        Field("menus_style", "התפריטים של התוסף (⋯ של חפיסה, מיון, שורת התפריטים) – פינות מעוגלות וריווח, בצבעי המראה"),
        Field("style_stats", "חלון הסטטיסטיקה בעיצוב התוסף (גופנים, מסגרות מעוגלות, כותרות בזהב)"),
        Field("nice_tooltips", "בועות ההסבר (tooltip) בכל אנקי בצבעי קרם וזהב"),
        Field("frameless_windows", "חלונות בלי המסגרת של Windows: הדפדפן וחלונות ההוספה והעריכה – עם שורת כותרת בצבעי המראה",
              tip="גרירה בשורת הכותרת, לחיצה כפולה להגדלה, שינוי גודל מהשוליים. חל על חלונות שנפתחים אחרי השמירה. "
                  "אם במחשב שלך החלונות קופצים או לא משנים גודל – לכבות."),
        Field("browser_sidebar", "בדפדפן: קבוצה \"סדר לימוד\" בסרגל הצד (ממתינות היום, נלמדו היום, נשכחות, חדשות…)"),
        Action("קיצור דרך \"סדר לימוד\" בשולחן העבודה…", lazy("theme.ankiwide", "make_desktop_shortcut"),
               tip="יוצר קיצור דרך חדש שפותח את אנקי. קיצורי הדרך של אנקי עצמו לא משתנים."),
    ], order=60, on_save=_look_saved)
    set_style_provider(lazy("theme.theme", "dialog_qss"))
    from ..core.ui import set_menu_style_provider

    set_menu_style_provider(lazy("theme.theme", "menu_qss"))
    from .ankiwide import setup as ankiwide_setup

    ankiwide_setup()
    from .ankiwindows import setup as anki_windows_setup

    anki_windows_setup()
    from ..core import events

    events.listen("look_changed", lazy("theme.ankiwindows", "restyle"))  # (the look button, the colours page)
    from .frameless import setup as frameless_setup

    frameless_setup()
    hooks.on("webview_will_set_content", lazy("theme.webchrome", "on_content"), "look of Anki's bars")
    hooks.on("theme_did_change", lazy("theme.chrome", "apply_chrome"), "chrome on theme change")


def _on_profile() -> None:
    from .ankiwide import apply_tooltips
    from .chrome import apply_chrome
    from .rtl import auto_once

    apply_chrome()
    auto_once()
    apply_tooltips()


FEATURE = Feature(key="theme", title="מראה ועיצוב", setup=_setup, on_profile=_on_profile,
                  description="ערכות צבעים, מצב כהה, גופנים וגדלים, שורת תפריט צבועה.")
