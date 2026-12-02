"""Palette overrides are stored per look. Only validated colours reach CSS."""
import re
from functools import lru_cache
from pathlib import Path

from ..core.config import cfg

# (2.0.51) nine colours to change (and the question's area): the variables of home.css / review.css
SLOTS = {"bg": "רקע המסך", "panel": "משטחים (שורה עליונה, כרטיסים)", "side": "סרגל הצד", "paper": "אזור השאלה",
         "line": "מסגרות וקווים", "text": "טקסט", "muted": "טקסט משני", "accent": "הדגשת פעולות",
         "accent-ink": "טקסט על ההדגשה", "soft": "בחירה וריחוף"}
_INK = ("bg", "side", "paper", "accent")  # the areas that get a readable text colour of their own


def valid(values):
    if not isinstance(values, dict):
        return {}
    return {k: v for k, v in values.items() if k in SLOTS and isinstance(v, str) and re.fullmatch(r"#[0-9a-fA-F]{6}", v)}


def ink(hex_color):
    rgb = [int(hex_color[i:i+2], 16) / 255 for i in (1, 3, 5)]
    linear = [v / 12.92 if v <= .04045 else ((v + .055) / 1.055) ** 2.4 for v in rgb]
    light = sum(v * w for v, w in zip(linear, (.2126, .7152, .0722)))
    return "#111111" if light > .21 else "#ffffff"


def contrast(a, b):
    """The WCAG contrast ratio of two #rrggbb colours (1…21)."""
    def lum(h):
        rgb = [int(h[i:i+2], 16) / 255 for i in (1, 3, 5)]
        lin = [v / 12.92 if v <= .04045 else ((v + .055) / 1.055) ** 2.4 for v in rgb]
        return sum(v * w for v, w in zip(lin, (.2126, .7152, .0722)))
    x, y = sorted((lum(a), lum(b)), reverse=True)
    return (x + .05) / (y + .05)


@lru_cache(maxsize=1)
def base_colors():
    from .looks import LOOKS
    from . import palettes
    css = (Path(__file__).resolve().parents[1] / "home/web/home.css").read_text(encoding="utf8")
    out = {}
    for look in LOOKS:
        if look in palettes.LOOKS:  # (2.0.51) written in one place
            out[look] = palettes.base(look)
            continue
        out[look] = dict(re.findall(r"--([\w-]+):\s*(#[a-fA-F0-9]{6})", re.search(
            rf"^#sl2\.{look} \{{([^}}]+)", css, re.M).group(1)))
    return out


def overrides(look):
    values = cfg("palette_overrides") or {}
    return valid(values.get(look)) if isinstance(values, dict) else {}


def style_vars(values):
    """The CSS variables of own colours: each colour, and a readable text colour for the areas that need one. A text
    colour chosen for the accent ("טקסט על ההדגשה") wins over the computed one."""
    parts = []
    for key, value in values.items():
        parts.append(f"--{key}:{value}")
        if key in _INK:
            parts.append(f"--ink-{key}:{ink(value)}")
    if "accent-ink" in values:
        parts.append(f"--ink-accent:{values['accent-ink']}")
    return ";".join(parts)


def attributes(look):
    values = overrides(look)
    if not values:
        return ""
    return f' data-palette="{" ".join(values)}" style="{style_vars(values)}"'


def build(parent):
    from aqt.qt import (QColor, QColorDialog, QComboBox, QFormLayout, QGroupBox, QHBoxLayout,
                        QLabel, QPushButton, QVBoxLayout, QWidget)
    from ..core.config import set_many
    from .looks import look_class, NAMES, QT, redraw
    import copy

    page = QWidget(parent)
    layout = QVBoxLayout(page)
    layout.addWidget(QLabel("מראה › צבעים"))
    combo = QComboBox()
    for key, name, desc in NAMES:
        combo.addItem(f"{name}  ·  {desc}", key)
    # (in a narrow window the settings window fits every combo box: core/settings_form.adapt_controls)
    initial = look_class()
    combo.setCurrentIndex(combo.findData(initial))
    layout.addWidget(combo)
    preview = QWidget()
    row = QHBoxLayout(preview)
    side, paper, primary = QLabel("חפיסות"), QLabel("תצוגת שאלה"), QLabel("המשך לימוד")
    for widget in (side, paper, primary):
        row.addWidget(widget)
    layout.addWidget(preview)
    more = QPushButton("התאמה אישית")
    more.setCheckable(True)
    layout.addWidget(more)
    group = QGroupBox()
    group.hide()
    more.toggled.connect(group.setVisible)
    form = QFormLayout(group)
    layout.addWidget(group)
    warn = QLabel("")  # (2.0.51) text that is hard to read on its background
    warn.setWordWrap(True)
    warn.setObjectName("SLMuted")
    warn.hide()
    layout.addWidget(warn)
    pending = copy.deepcopy(cfg("palette_overrides") or {})
    if not isinstance(pending, dict):
        pending = {}
    original = copy.deepcopy(pending)
    buttons = {}

    def refresh(*_):
        key = combo.currentData()
        colors = {**base_colors()[key], **valid(pending.get(key))}
        preview.setStyleSheet(f"background-color:{colors['bg']};padding:10px;")
        for widget, slot in [(side, "side"), (paper, "paper"), (primary, "accent")]:
            color = colors[slot]
            widget.setStyleSheet(f"background:{color};color:{ink(color)};padding:12px;border-radius:5px;")
        for slot, button in buttons.items():
            color = colors[slot]
            button.setText(color.upper())
            button.setStyleSheet(f"background:{color};color:{ink(color)};")
        hard = [f"{SLOTS[a]} על {SLOTS[b]}" for a, b, need in (("text", "paper", 4.5), ("text", "bg", 4.5),
                                                                ("muted", "paper", 3), ("accent-ink", "accent", 4.5))
                if contrast(colors[a], colors[b]) < need]
        warn.setText("שימו לב – קשה לקרוא: " + ", ".join(hard) + "." if hard else "")
        warn.setVisible(bool(hard))

    def choose(slot):
        key = combo.currentData()
        values = valid(pending.get(key))
        color = QColorDialog.getColor(QColor(values.get(slot, base_colors()[key][slot])), page, SLOTS[slot])
        if color.isValid():
            values[slot] = color.name()
            pending[key] = values
            refresh()

    for slot, label in SLOTS.items():
        button = QPushButton()
        buttons[slot] = button
        button.clicked.connect(lambda checked=False, s=slot: choose(s))
        form.addRow(label, button)
    reset = QPushButton("חזור לצבעי הערכה")
    def reset_colors():
        pending.pop(combo.currentData(), None)
        refresh()
    reset.clicked.connect(reset_colors)
    form.addRow(reset)
    combo.currentIndexChanged.connect(refresh)
    refresh()
    layout.addStretch()

    def save():
        changes = {}
        key = combo.currentData()
        if key != initial:
            from .looks import mode_after

            changes.update(home_look=key, theme_preset=QT[key][0], color_mode=mode_after(key))  # (light / dark kept)
        if pending != original:
            changes["palette_overrides"] = pending
        if changes:
            set_many(changes)
            redraw()
        return False
    page.save = save
    page.combo, page.pending, page.warn, page.buttons = combo, pending, warn, buttons
    page.refresh = refresh
    return page
