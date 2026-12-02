"""Colors, fonts and Qt style sheets. Everything is driven by the
"appearance" settings (preset, color mode, font, size, density)."""

from __future__ import annotations

from aqt.theme import theme_manager

DEFAULT_FONTS = '"Segoe UI", "Assistant", "Heebo", "Rubik", "Noto Sans Hebrew", "Arial"'

# accent = main color, gold = second (highlights, headings)
PRESETS: dict[str, dict] = {
    "navy_gold": dict(
        name="כחול וזהב",
        light=dict(bg="#f3f1ec", surface="#ffffff", surface2="#faf8f4", hover="#efebe3",
                   border="#e3ddd2", accent="#1f3a5f", accent_soft="#e6ecf4", gold="#a8834a"),
        dark=dict(accent="#8db4e6", accent_soft="#243246", gold="#d6b47c"),
    ),
    "parchment": dict(
        name="קלף עתיק",
        light=dict(bg="#efe6d2", surface="#fbf6ea", surface2="#f6eedc", hover="#eee2c8",
                   border="#dccfb2", accent="#5b3a1e", accent_soft="#efe1c8", gold="#a0692e",
                   text="#3a2a1a", muted="#7d6a55"),
        dark=dict(accent="#e0b77d", accent_soft="#3a2e20", gold="#d9a066"),
    ),
    "olive": dict(
        name="ירוק זית",
        light=dict(bg="#f1f2ec", surface="#ffffff", surface2="#f7f8f3", hover="#e9ece1",
                   border="#dde0d2", accent="#3d5a3a", accent_soft="#e4ece0", gold="#9a7b3f"),
        dark=dict(accent="#9cc596", accent_soft="#26352a", gold="#d3b26f"),
    ),
    "bordeaux": dict(
        name="בורדו",
        light=dict(bg="#f5f0ee", surface="#ffffff", surface2="#fbf7f5", hover="#f1e7e3",
                   border="#e6d8d3", accent="#6d1f2f", accent_soft="#f3e3e6", gold="#b08d57"),
        dark=dict(accent="#e88fa0", accent_soft="#3b2228", gold="#d6b47c"),
    ),
    "slate": dict(
        name="אפור מינימלי",
        light=dict(bg="#f4f5f7", surface="#ffffff", surface2="#f8f9fa", hover="#eceef1",
                   border="#e1e4e8", accent="#334155", accent_soft="#e8ebf0", gold="#64748b"),
        dark=dict(accent="#b6c2d4", accent_soft="#2a313c", gold="#94a3b8"),
    ),
    "sky": dict(
        name="תכלת רך",
        light=dict(bg="#eef4f8", surface="#ffffff", surface2="#f6fafc", hover="#e3eef5",
                   border="#d5e3ec", accent="#1d6fa5", accent_soft="#e0eef8", gold="#2f9ccf"),
        dark=dict(accent="#7cc4f0", accent_soft="#1f3445", gold="#5fb8e3"),
    ),
    # deep sea blue, gold and parchment (the look of "בור סוד")
    "bor_sod": dict(
        name="בור סוד",
        light=dict(bg="#efe4c8", surface="#fffaf0", surface2="#fff4d6", hover="#f7e8c0",
                   border="#e2cc94", accent="#143b56", accent_soft="#e1eaf1", gold="#b8860b",
                   text="#2f1d0e", muted="#7a5f3c"),
        dark=dict(bg="#0d2434", surface="#123047", surface2="#163851", hover="#1b425e", border="#2a5672",
                  text="#f3e8cd", muted="#b9a888", accent="#e0bf6a", accent_soft="#1e3d53",
                  gold="#d4af37", accent_text="#10202c"),
    ),
}

# (2.0.51) the looks written in one place (theme/palettes.py) – their windows' colours
from .palettes import qt_presets as _qt_presets  # noqa: E402

PRESETS.update(_qt_presets())

BASE_LIGHT = dict(
    text="#1e2836", muted="#6b7380", accent_text="#ffffff",
    new="#2563eb", learn="#c2410c", review="#15803d", danger="#b91c1c",
    good="#15803d", half="#b7791f",
)
BASE_DARK = dict(
    bg="#15171c", surface="#1d2026", surface2="#252932", hover="#2b303a", border="#343a45",
    text="#e7e9ec", muted="#99a2ad", accent_text="#10151d",
    new="#7aa7ff", learn="#ff9d66", review="#5fd08a", danger="#ff7b7b",
    good="#4cc27c", half="#e0ae4e",
)

SCALES = {"small": 0.92, "normal": 1.0, "large": 1.1, "xlarge": 1.22}

SERIF = '"FrankRuehl", "Frank Ruehl CLM", "Frank Ruehl", "David", "Narkisim", "Times New Roman", serif'

# whole-look styles (shape, fonts, depth) – combined with any colour preset
STYLES: dict[str, dict] = {
    "elegant": dict(name="אלגנטי", desc="פינות מעוגלות, צללים עדינים ונגיעות זהב"),
    "book": dict(name="ספר / דף גמרא", desc="גופן מסורתי, פינות ישרות וקווים כפולים – כמו דף מודפס"),
    "minimal": dict(name="מינימליסטי", desc="שטוח ונקי, בלי צללים ומסגרות, הרבה אוויר"),
    "compact": dict(name="קומפקטי", desc="צפוף וחסכוני במקום – מתאים למסך קטן"),
}


def ui_style() -> str:
    st = _cfg("ui_style", "elegant")
    return st if st in STYLES else "elegant"


def _cfg(key: str, default):
    from ..core.config import cfg

    v = cfg(key)
    return default if v is None else v


# ------------------------------------------------------------ easy on the eyes

COMFORTS = {
    "normal": ("רגיל", "הצבעים כמו שהם"),
    "soft": ("רך", "רקע בגוון נייר במקום לבן, ניגודיות מעט נמוכה, כפתורים בגוונים שקטים ובלי צללים"),
    "warm_night": ("לילה חם", "רקע כהה חום-שחור וטקסט בגוון שמנת – פחות אור כחול, לשעות הערב"),
}

WARM_NIGHT = dict(
    bg="#1a1814", surface="#211e19", surface2="#28241e", hover="#2f2a23", border="#3a342b",
    text="#e4dccd", muted="#a39885", accent_text="#1a1814", gold="#c9a46a",
    new="#8fa9d6", learn="#d99a6c", review="#8fbf8a", danger="#d98a80", good="#8fbf8a", half="#d4b071",
)


def comfort() -> str:
    v = _cfg("eye_comfort", "normal")
    return v if v in COMFORTS else "normal"


def _mix(a: str, b: str, t: float) -> str:
    """a blended toward b by t (0…1), for #rrggbb colours."""
    try:
        a, b = a.lstrip("#"), b.lstrip("#")
        ca = [int(a[i:i + 2], 16) for i in (0, 2, 4)]
        cb = [int(b[i:i + 2], 16) for i in (0, 2, 4)]
        return "#" + "".join(f"{round(x + (y - x) * t):02x}" for x, y in zip(ca, cb))
    except Exception:
        return "#" + a if not a.startswith("#") else a


def _dark_by_hour() -> bool:
    import time

    h = time.localtime().tm_hour
    start = int(_cfg("dark_from_hour", 20)) % 24
    end = int(_cfg("dark_until_hour", 7)) % 24
    if start == end:
        return False
    return (h >= start or h < end) if start > end else (start <= h < end)


def is_night() -> bool:
    if comfort() == "warm_night":
        return True
    mode = _cfg("color_mode", "auto")
    if mode == "light":
        return False
    if mode == "dark":
        return True
    if mode == "time":
        return _dark_by_hour()
    try:
        return bool(theme_manager.night_mode)
    except Exception:
        return False


def colors() -> dict[str, str]:
    preset = PRESETS.get(_cfg("theme_preset", "navy_gold"), PRESETS["navy_gold"])
    night = is_night()
    if night:
        c = dict(BASE_DARK)
        c.update(preset["dark"])
    else:
        c = dict(BASE_LIGHT)
        c.update(preset["light"])
    mode = comfort()
    if mode == "warm_night":
        accent = c["accent"]
        c.update(WARM_NIGHT)
        c["accent"] = _mix(accent, WARM_NIGHT["text"], 0.3)
        c["accent_soft"] = _mix(c["accent"], WARM_NIGHT["bg"], 0.82)
    elif mode == "soft":
        if night:
            c["text"] = _mix(c["text"], c["bg"], 0.18)
            c["accent"] = _mix(c["accent"], c["bg"], 0.12)
        else:
            bg = _mix(c["bg"], "#e6dfcf", 0.4)
            c["surface"] = _mix(_mix(c["surface"], "#f4eee1", 0.7), bg, 0.25)
            c["surface2"] = _mix(c["surface2"], bg, 0.45)
            c["hover"] = _mix(c["hover"], bg, 0.3)
            c["border"] = _mix(c["border"], bg, 0.15)
            c["text"] = _mix(c["text"], bg, 0.18)
            c["bg"] = bg
        for k in ("new", "learn", "review", "danger", "good", "half"):
            c[k] = _mix(c[k], c["muted"], 0.35)
        c["gold"] = _mix(c["gold"], c["muted"], 0.3)
    return c


def calm_buttons() -> bool:
    """Quiet, flat answer buttons (easy-on-the-eyes modes)."""
    return comfort() != "normal"


def font_stack() -> str:
    fam = (_cfg("ui_font_family", "") or "").strip()
    return f'"{fam}", {DEFAULT_FONTS}' if fam else DEFAULT_FONTS


def scale() -> float:
    return SCALES.get(_cfg("ui_size", "normal"), 1.0) * (0.94 if ui_style() == "compact" else 1.0)


def compact() -> bool:
    # (2.0.48) "density" is no longer read: who had it "compact" got ui_style "compact" (core/config.py _m7)
    return ui_style() == "compact"


def px(n: float) -> int:
    return max(1, round(n * scale()))


def _dialog_style_overrides(c: dict) -> str:
    st = ui_style()
    if st == "book":
        return f"""
QPushButton, QLineEdit, QComboBox, QSpinBox, QPlainTextEdit, QListWidget, QGroupBox {{ border-radius: 2px; }}
#SLTitle {{ font-family: {SERIF}; font-size: {px(22)}px; }}
"""
    if st == "minimal":
        return """
QPushButton, QLineEdit, QComboBox, QSpinBox, QGroupBox { border-radius: 6px; }
"""
    if st == "compact":
        return f"""
QPushButton {{ padding: 5px 10px; border-radius: 7px; }}
#SLTitle {{ font-size: {px(17)}px; }}
"""
    return ""


def menu_spacing_qss() -> str:
    if _cfg("compact_menus", True):
        return """
QMenu { padding: 3px; }
QMenu::item { padding: 3px 17px 3px 8px; margin: 0; }
QMenu::separator { margin: 3px 7px; }
QMenu::right-arrow, QMenu::left-arrow { margin: 0 3px; }
"""
    return ""


def menu_qss() -> str:
    """(2.0.37, menus_style) The add-on's menus: rounded corners, room around each line, the look's colours."""
    from ..core.config import cfg

    if not cfg("menus_style"):
        return ""
    c = colors()
    return f"""
QMenu {{ background: {c['surface']}; color: {c['text']}; border: 1px solid {c['border']}; border-radius: 10px;
    padding: 6px; font-family: {font_stack()}; font-size: {px(13)}px; }}
QMenu::item {{ padding: 6px 26px 6px 14px; border-radius: 6px; margin: 1px 0; background: transparent; }}
QMenu::item:selected {{ background: {c['accent_soft']}; color: {c['accent']}; }}
QMenu::item:disabled {{ color: {c['muted']}; }}
QMenu::separator {{ height: 1px; background: {c['border']}; margin: 5px 10px; }}
QMenu::right-arrow, QMenu::left-arrow {{ margin: 0 6px; }}
{menu_spacing_qss()}"""


def dialog_qss() -> str:
    c = colors()
    f = font_stack()
    return f"""
QDialog {{ background: {c['bg']}; font-family: {f}; }}
QDialog QWidget {{ font-family: {f}; font-size: {px(13)}px; }}
QDialog QLabel {{ color: {c['text']}; background: transparent; }}
QTabWidget::pane {{ border: 1px solid {c['border']}; border-radius: 10px; background: {c['surface']}; top: -1px; }}
QTabBar::tab {{ background: {c['surface2']}; color: {c['muted']}; border: 1px solid {c['border']};
    padding: 7px 12px; margin: 0 1px; border-top-left-radius: 8px; border-top-right-radius: 8px; }}
QTabBar::tab:selected {{ background: {c['surface']}; color: {c['accent']}; font-weight: 700; }}
#SLTitle {{ font-size: {px(19)}px; font-weight: 700; color: {c['accent']}; }}
QLabel#SLMuted {{ color: {c['muted']}; font-size: {px(12)}px; }}
#SLCard {{ background: {c['surface']}; border: 1px solid {c['border']}; border-radius: 14px; }}
QPushButton {{
    background: {c['surface']}; color: {c['text']};
    border: 1px solid {c['border']}; border-radius: 10px; padding: 7px 14px; font-size: {px(13)}px;
}}
QPushButton:hover {{ background: {c['hover']}; }}
QPushButton:checked {{ background: {c['accent_soft']}; border-color: {c['accent']}; color: {c['accent']}; }}
QPushButton#SLPrimary {{ background: {c['accent']}; color: {c['accent_text']}; border: none; font-weight: 700; }}
QPushButton#SLPrimary:hover {{ background: {c['gold']}; }}
QPushButton#SLGood, QPushButton#SLHalf, QPushButton#SLBad {{
    background: {c['surface']}; border-radius: 14px; font-weight: 700; font-size: {px(15)}px; padding: 8px 20px; }}
QPushButton#SLGood {{ color: {c['good']}; border: 2px solid {c['good']}; }}
QPushButton#SLHalf {{ color: {c['half']}; border: 2px solid {c['half']}; }}
QPushButton#SLBad {{ color: {c['danger']}; border: 2px solid {c['danger']}; }}
QPushButton#SLGood:hover {{ background: {c['good']}; color: white; }}
QPushButton#SLHalf:hover {{ background: {c['half']}; color: white; }}
QPushButton#SLBad:hover {{ background: {c['danger']}; color: white; }}
QLineEdit, QTextEdit, QPlainTextEdit, QSpinBox, QComboBox, QFontComboBox {{
    background: {c['surface']}; color: {c['text']};
    border: 1px solid {c['border']}; border-radius: 8px; padding: 5px 8px; font-size: {px(13)}px;
}}
QLineEdit:focus, QTextEdit:focus, QPlainTextEdit:focus {{ border-color: {c['accent']}; }}
QCheckBox, QRadioButton {{ color: {c['text']}; font-size: {px(13)}px; }}
QListWidget {{ background: {c['surface']}; border: 1px solid {c['border']}; border-radius: 10px; color: {c['text']}; }}
QGroupBox {{ background: {c['surface']}; border: 1px solid {c['border']}; border-radius: 10px;
    margin-top: 16px; padding: 10px 8px 6px; }}
QGroupBox::title {{ subcontrol-origin: margin; subcontrol-position: top right;
    padding: 0 10px; color: {c['gold']}; }}
QProgressBar {{ background: {c['border']}; border: none; border-radius: 3px; }}
QProgressBar::chunk {{ background: {c['gold']}; border-radius: 3px; }}
""" + _dialog_style_overrides(c) + _grade_buttons_qss()


# filled grade buttons (exam / practice), matching the review buttons
GRADE_COLORS = {"SLBad": "#d14343", "SLHalf": "#e09b2d", "SLGood": "#47a64c"}
GRADE_COLORS_SOFT = {"SLBad": "#b56f69", "SLHalf": "#b8955a", "SLGood": "#6e9670"}
GRADE_COLORS_NIGHT = {"SLBad": "#8c524c", "SLHalf": "#8a7144", "SLGood": "#566f52"}


def _grade_buttons_qss() -> str:
    if _cfg("answer_button_style", "filled") != "filled":
        return ""
    out = ""
    cols = GRADE_COLORS
    if calm_buttons():
        cols = GRADE_COLORS_NIGHT if is_night() else GRADE_COLORS_SOFT
    for name, col in cols.items():
        out += (f"QPushButton#{name} {{ background: {col}; color: white; border: none; border-radius: 12px; }}\n"
                f"QPushButton#{name}:hover {{ background: {col}; color: white; border: 2px solid rgba(255,255,255,.55); }}\n"
                f"QPushButton#{name}:pressed {{ padding-top: 10px; }}\n")
    return out
