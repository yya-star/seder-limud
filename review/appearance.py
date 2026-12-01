"""Reviewer layout choices, separate from palette and home layout."""
from ..core.config import cfg

CHOICES = (
    ("default", "רגיל – כמו קודם"),
    ("follow", "לפי סגנון דף הבית"),
    ("workspace", "שולחן עבודה – צפוף ומסודר"),
    ("dashboard", "לוח בקרה – התקדמות בולטת"),
    ("library", "ספרייה – קריאה נינוחה"),
    ("focus", "מיקוד – בלי מסגרת וקישוטים"),
)
LAYOUTS = frozenset(("workspace", "dashboard", "library", "focus"))


def layout():
    value = cfg("review_layout")
    if value == "follow":
        value = cfg("home_style")
    return value if isinstance(value, str) and value in LAYOUTS else "default"


def active_layout():
    # Preserve the original card and special scroll appearance when selected.
    if not cfg("review_style") or cfg("card_style") == "scroll":
        return "default"
    return layout()
