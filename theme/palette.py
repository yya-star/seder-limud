"""Palette overrides are stored per look. Only validated colours reach CSS."""
import re
from functools import lru_cache
from pathlib import Path

from ..core.config import cfg

SLOTS = {"bg": "רקע המסך", "side": "סרגל הצד", "paper": "אזור השאלה", "accent": "הדגשת פעולות"}


def valid(values):
    if not isinstance(values, dict):
        return {}
    return {k: v for k, v in values.items() if k in SLOTS and isinstance(v, str) and re.fullmatch(r"#[0-9a-fA-F]{6}", v)}


def ink(hex_color):
    rgb = [int(hex_color[i:i+2], 16) / 255 for i in (1, 3, 5)]
    linear = [v / 12.92 if v <= .04045 else ((v + .055) / 1.055) ** 2.4 for v in rgb]
    light = sum(v * w for v, w in zip(linear, (.2126, .7152, .0722)))
    return "#111111" if light > .21 else "#ffffff"


@lru_cache(maxsize=1)
def base_colors():
    from .looks import LOOKS
    css = (Path(__file__).resolve().parents[1] / "home/web/home.css").read_text(encoding="utf8")
    return {look: dict(re.findall(r"--([\w-]+):\s*(#[a-fA-F0-9]{6})", re.search(
        rf"^#sl2\.{look} \{{([^}}]+)", css, re.M).group(1))) for look in LOOKS}


def overrides(look):
    values = cfg("palette_overrides") or {}
    return valid(values.get(look)) if isinstance(values, dict) else {}


def attributes(look):
    values = overrides(look)
    if not values:
        return ""
    style = ";".join(f"--{key}:{value};--ink-{key}:{ink(value)}" for key, value in values.items())
    return f' data-palette="{" ".join(values)}" style="{style}"'


def build(parent):
    from aqt.qt import (QColor, QColorDialog, QComboBox, QFormLayout, QGroupBox, QHBoxLayout,
                        QLabel, QPushButton, QSizePolicy, Qt, QVBoxLayout, QWidget)
    from ..core.config import set_many
    from .looks import look_class, NAMES, QT, redraw
    import copy

    page = QWidget(parent)
    layout = QVBoxLayout(page)
    layout.addWidget(QLabel("מראה › צבעים"))
    combo = QComboBox()
    for key, name, desc in NAMES:
        combo.addItem(f"{name}  ·  {desc}", key)
    if cfg("fit_narrow_ui"):
        combo.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)
        combo.setMinimumContentsLength(12)
        combo.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        for index in range(combo.count()):
            combo.setItemData(index, combo.itemText(index), Qt.ItemDataRole.ToolTipRole)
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
            preset, mode = QT[key]
            changes.update(home_look=key, theme_preset=preset, color_mode=mode)
        if pending != original:
            changes["palette_overrides"] = pending
        if changes:
            set_many(changes)
            redraw()
        return False
    page.save = save
    return page
