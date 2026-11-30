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
    "theme_preset": "navy_gold",
    "color_mode": "auto",
    "dark_from_hour": 20,
    "dark_until_hour": 7,
    "eye_comfort": "normal",
    "ui_style": "elegant",
    "ui_font_family": "",
    "ui_size": "normal",
    "density": "comfortable",
    "answer_button_style": "filled",
    "style_menubar": False,
    "dark_titlebar": False,
    "auto_rtl_fields": True,
    # 2.0.10 – Anki's own windows (from בור סוד)
    "style_stats": True,
    "nice_tooltips": True,
    "browser_sidebar": True,
    "home_style": "default",
    "home_layout": "original",
    # 2.0.20 – windows without the Windows frame (from בור סוד; off by default)
    "frameless_windows": False,
})

# the home screen's style (shape of the bars, buttons and rows) – on top of the colours of the look
HOME_STYLES = [("default", "רגיל"), ("classic", "כמו בגרסה 1 – סרגל צד וכפתורים רכים"),
               ("clean", "נקי – סרגל שטוח, כפתור ראשי אחד, הרבה אוויר")]


def _look_saved(changed: dict) -> None:
    from .looks import apply_look, redraw

    if "nice_tooltips" in changed:
        from .ankiwide import apply_tooltips

        apply_tooltips()
    if changed.get("home_look"):
        apply_look(changed["home_look"])
    else:
        redraw()


def _setup() -> None:
    from ..core.settings import add_fields
    from .looks import NAMES
    from ..core.settings_form import Action, Field, Heading

    add_fields("מראה", [
        Field("home_look", "המראה", "choice", choices=[(k, f"{n} – {d}") for k, n, d in NAMES],
              tip="לכל התוסף: דף הבית, מסך הלימוד, הסרגלים של אנקי והחלונות."),
        Field("home_layout", "פריסת דף הבית", "choice", choices=[
            ("original", "הפריסה הקודמת (2.0.25)"), ("rail", "עמדת עבודה — פעולות בטור צדדי"),
            ("dock", "סרגל תחתון — פעולות בתחתית החלון")],
            tip="בחירה בפריסה הקודמת מחזירה את מבנה המסך עם הצבעים והסגנון שבחרת."),
        Field("home_style", "סגנון דף הבית", "choice", choices=HOME_STYLES,
              tip="הצורה של הסרגלים, הכפתורים והשורות בדף הבית – בצבעים של המראה שנבחר. אפשר להחליף גם בכפתור \"מראה\"."),
        Field("color_mode", "החלונות: בהיר / כהה", "choice",
              choices=[("auto", "כמו אנקי"), ("light", "תמיד בהיר"), ("dark", "תמיד כהה"), ("time", "לפי השעה")]),
        Field("dark_from_hour", "כהה משעה", "int", lo=0, hi=23),
        Field("dark_until_hour", "עד שעה", "int", lo=0, hi=23),
        Field("eye_comfort", "נוחות לעיניים", "choice", choices=[("normal", "רגיל"), ("soft", "רך (רקע נייר)"),
                                                                  ("warm_night", "לילה חם")]),
        Field("ui_style", "סגנון החלונות", "choice", choices=[("elegant", "אלגנטי"), ("book", "ספר / דף גמרא"),
                                                              ("minimal", "מינימליסטי"), ("compact", "קומפקטי")]),
        Field("ui_size", "גודל הכתב בחלונות", "choice", choices=[("small", "קטן"), ("normal", "רגיל"), ("large", "גדול"),
                                                                 ("xlarge", "גדול מאוד")]),
        Field("ui_font_family", "גופן החלונות (ריק = ברירת מחדל)", "text"),
        Field("style_menubar", "שורת התפריט של אנקי בצבעי התוסף"),
        Field("dark_titlebar", "כותרת חלון כהה (Windows)"),
        Field("auto_rtl_fields", "בפעם הראשונה: שדות עם עברית בעורך נכתבים מימין לשמאל",
              tip="קורה פעם אחת בלבד, בפתיחת הפרופיל; לא משנה שאלות, רק את כיוון הכתיבה בעורך."),
        Action("הפיכת כל השדות של כל סוגי השאלות לימין לשמאל…", lazy("theme.rtl", "all_now")),
        Heading("החלונות של אנקי עצמו"),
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
    from .ankiwide import setup as ankiwide_setup

    ankiwide_setup()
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
