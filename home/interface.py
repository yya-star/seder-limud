"""The interface in four layers (2.0.34), and "סגנונות ממשק" – ready sets of them.

  1. colours      home_look + palette_overrides               (theme part: "מראה › צבעים")
  2. components   home_style – buttons, frames, density       (default / classic / clean / workspace / …)
  3. screens      start_view, deck_view, review_layout       (which start screen, deck page, study screen)
  4. navigation   home_layout, bar_where, bar_style            (the one bar: where on the home screen; on the home
                                                              screen only or on every screen; its look – home/bar.py)

An interface style only puts values into layers 2–4 at once; every layer can still be changed on its own, and then
the style is shown as "מותאם אישית". No setting of its own: the style is read from the layers, so nothing can drift.
The pages keep reading the same settings – no logic per style."""

from __future__ import annotations

from typing import Any

from ..core.config import cfg

LAYER_KEYS = ("home_style", "start_view", "deck_view", "review_layout", "home_layout", "bar_where", "bar_style")

# (key, name, what it is) – the order of the design center
PRESETS: list[tuple[str, str, str, dict[str, str]]] = [
    ("original", "מקורי", "הממשק המוכר: שורת כפתורים למעלה, סקירה עם יעד ולוח, דף חפיסה רגיל.",
     dict(home_style="default", start_view="original", deck_view="original", review_layout="default",
          home_layout="original", bar_where="home", bar_style="home")),
    ("workspace", "שולחן עבודה", "לאוספים גדולים: טבלת חפיסות ממוינת, רכיבים צפופים, סרגל קומפקטי בכל המסכים, "
                                 "דף חפיסה עם רשימה, חיפוש ועורך זה לצד זה, ו-Ctrl+K לקפוץ לכל חפיסה או פעולה.",
     dict(home_style="workspace", start_view="table", deck_view="desk", review_layout="workspace",
          home_layout="original", bar_where="all", bar_style="compact")),
    ("dashboard", "לוח בקרה", "ההתקדמות במרכז: כרטיסי נתונים גדולים, היעד היומי, תחזית ל-14 יום, 30 הימים האחרונים, "
                              "זכירה וזמן משוער, וחפיסות היום עם פסי התקדמות; ניווט בטור צדדי.",
     dict(home_style="dashboard", start_view="dashboard", deck_view="original", review_layout="dashboard",
          home_layout="rail", bar_where="home", bar_style="home")),
    ("library", "ספרייה", "חומר הלימוד במרכז: אריחי חפיסות לפי רמות עם סמלים וצבעים, המשך ללמוד ומועדפים, חיפוש, "
                          "מדף ספרים, ודף חפיסה כמחברת לקריאה.",
     dict(home_style="library", start_view="library", deck_view="notebook", review_layout="library",
          home_layout="original", bar_where="home", bar_style="home")),
    ("focus", "מיקוד", "רק ללמוד: כפתור לימוד אחד, כמה זמן זה ייקח ומאיפה להתחיל, שורה עליונה שקטה – "
                       "כל הפעולות בלחיצה על \"⋯ כל הפעולות\".",
     dict(home_style="focus", start_view="focus", deck_view="original", review_layout="focus",
          home_layout="original", bar_where="home", bar_style="home")),
]
CUSTOM = ("custom", "מותאם אישית", "שילוב משלך של השכבות.")


def layer_choices() -> dict[str, tuple[str, list[tuple[str, str]]]]:
    """key → (label, choices) for the layer settings (the design center's combo boxes)."""
    from ..review.appearance import CHOICES as REVIEW
    from ..theme import HOME_STYLES

    return {
        "home_style": ("סגנון הרכיבים", list(HOME_STYLES)),
        "start_view": ("מסך הפתיחה", [("original", "סקירה – יעד, רצף, לוח"),
                                      ("studio", "מרכז לימוד – המשך בחפיסה האחרונה וחפיסות היום"),
                                      ("daily", "דף יומי – ממתינות, אחרונות ושמורות"),
                                      ("library", "ספרייה – אריחי חפיסות לפי רמות"),
                                      ("table", "טבלת חפיסות – צפופה, ממוינת, עם פעולות מהירות"),
                                      ("dashboard", "לוח בקרה – כרטיסי נתונים, תחזית, 30 הימים האחרונים, יעדים"),
                                      ("focus", "מיקוד – כפתור לימוד אחד")]),
        "deck_view": ("דף החפיסה", [("original", "דף החפיסה הרגיל"), ("desk", "שולחן עיון – רשימה ועורך זה לצד זה"),
                                    ("notebook", "מחברת – השאלות והתשובות לקריאה")]),
        "review_layout": ("פריסת מסך הלימוד", list(REVIEW)),
        "home_layout": ("מקום הסרגל בדף הבית", [("original", "למעלה"), ("rail", "בצד – סמלים בלבד (בחלון רחב)"),
                                               ("dock", "למטה")]),
        "bar_where": ("הסרגל מוצג", [("home", "רק בדף הבית"), ("all", "בכל המסכים (גם בלימוד)")]),
        "bar_style": ("עיצוב הסרגל", [("home", "כמו סגנון הרכיבים"), ("original", "מקורי"), ("compact", "קומפקטי"),
                                       ("anki", "כמו הסרגל של אנקי")]),
    }


LAYERS: list[tuple[str, tuple[str, ...]]] = [
    ("רכיבים", ("home_style",)),
    ("מסכים", ("start_view", "deck_view", "review_layout")),
    ("ניווט", ("home_layout", "bar_where", "bar_style")),
]


def current() -> dict[str, Any]:
    return {k: cfg(k) for k in LAYER_KEYS}


def preset_of(values: dict[str, Any]) -> str:
    """The interface style these layer values make – or "custom"."""
    for key, _name, _desc, preset in PRESETS:
        if all(values.get(k) == v for k, v in preset.items()):
            return key
    return CUSTOM[0]


def preset_values(key: str) -> dict[str, str]:
    return next((dict(p) for k, _n, _d, p in PRESETS if k == key), {})
