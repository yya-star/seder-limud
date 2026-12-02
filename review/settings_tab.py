"""The study screen in the settings window – (2.0.48) two tabs, each saving only its own settings:

  "לימוד"                 what the study screen does: editing on the card, arrows, multiple choice, the clean mode…
  "מראה › מסך הלימוד"    how it looks: the card as a page, its style, alignment, size and width, the answer buttons.
                          Its layout (review_layout) is one of the design center's layers – here only a link to it,
                          so no two tabs edit the same setting.
"""

from __future__ import annotations

from typing import Any

from ..core.config import cfg, set_many
from ..core.ui import note, title

# (setting, label, short label for a narrow window)
_DO_CHECKS = [
    ("review_badge", "שורת מידע מעל הכרטיס (איזו חזרה, מתי הקודמת, המקום, כמה נשארו)", "שורת מידע מעל הכרטיס"),
    ("inline_edit", "עריכה ישירה של השאלה והתשובה על הכרטיס (כבוי אם יש תוסף עריכה אחר, כמו Edit Field During Review)",
     "עריכה ישירה על הכרטיס"),
    ("fields_panel", "F2: כל השדות של השאלה מתחת לכרטיס, לעריכה (גם שדות שלא מוצגים בכרטיס)", "עריכת כל שדות הכרטיס עם F2"),
    ("arrow_rating", "חיצים: ↑ מציג את התשובה, ואחריה ← קל · ↓ טוב · → קשה", "דירוג באמצעות החיצים"),
    ("review_nav", "חיצים בצדי הכרטיס (וגם Alt+→ / Alt+←) לשאלה הבאה / הקודמת בלי לענות", "מעבר בין שאלות באמצעות החיצים"),
    ("clean_review", "ממשק נקי בזמן לימוד: בלי צבעים, מסגרות ותפריטים, לריכוז (מקש Ctrl+Shift+F)",
     "ממשק נקי בזמן לימוד (Ctrl+Shift+F)"),
    ("mc_highlight_suggestion", "ברב ברירה: לסמן את כפתור הדירוג שמתאים לתשובה (נכון → טוב, שגוי → שוב)",
     "הדגשת דירוג מוצע ברב ברירה"),
    ("mc_auto_rate", "ברב ברירה: לדרג אוטומטית ולעבור לשאלה הבאה אחרי רגע", "דירוג אוטומטי ברב ברירה"),
    ("ease_hint", "בהתחלה: שורה קטנה מתחת לכפתורים שמסבירה מה כל אחד אומר (נעלמת לבד)", "הסבר קצר מתחת לכפתורי התשובה"),
]
_LOOK_CHECKS = [
    ("review_style", "הכרטיס כדף במראה של דף הבית (כבוי: הכרטיס כמו באנקי)", "הכרטיס כדף במראה של דף הבית"),
    ("answer_buttons_style", "כפתורי תשובה גדולים וצבעוניים של התוסף (כבוי: כמו באנקי, או כמו תוסף כפתורים אחר)",
     "כפתורי תשובה צבעוניים"),
    ("show_key_hints", "לכתוב על כל כפתור תשובה את המקש שלו", "המקש על כל כפתור תשובה"),
    ("hide_answer_intervals", "להסתיר את הזמן עד החזרה הבאה (מעל הכפתורים)", "בלי הזמן עד החזרה הבאה"),
    ("fit_to_screen", "כרטיס ארוך מוקטן כדי להיכנס למסך", "כרטיס ארוך מוקטן למסך"),
    ("fixed_text_zoom", "Ctrl+גלגלת משנה את רוחב הכרטיס ולא את גודל הכתב (Ctrl+0 מחזיר)", "Ctrl+גלגלת משנה את רוחב הכרטיס"),
]
_TRIGGERS = [("click", "לחיצה"), ("dbl", "לחיצה כפולה"), ("ctrl", "Ctrl + לחיצה")]
_LOOK_COMBOS = [
    ("card_style", "עיצוב הכרטיס", [("page", "דף במראה של דף הבית"), ("scroll", "מגילה – דף קלף במסגרת זהב, על רקע כחול")]),
    ("card_align", "יישור הטקסט בכרטיס", [("center", "למרכז"), ("right", "לימין"), ("original", "כמו בתבנית של הכרטיס")]),
    ("answer_button_size", "גודל כפתורי התשובה", [("normal", "רגיל"), ("large", "גדול"), ("xlarge", "גדול מאוד")]),
]
_LOOK_SPINS = [("reviewer_font_size", "גודל הכתב בכרטיס (0 = לפי המראה)", 0, 80),
               ("card_width", "רוחב הכרטיס (בפיקסלים, כש-Ctrl+גלגלת משנה רוחב)", 320, 1600)]


def _checks(page: Any, v: Any, items: list) -> dict:
    from aqt.qt import QCheckBox

    narrow = bool(cfg("fit_narrow_ui"))
    boxes = {}
    for key, text, short in items:
        b = QCheckBox(short if narrow else text, page)
        if narrow and short != text:
            b.setToolTip(text)
        b.setChecked(bool(cfg(key)))
        v.addWidget(b)
        boxes[key] = b
    return boxes


def _row(page: Any, v: Any, text: str, widget: Any) -> None:
    from aqt.qt import QHBoxLayout, QLabel

    row = QHBoxLayout()
    lab = QLabel(text, page)
    lab.setWordWrap(True)
    row.addWidget(lab)
    row.addWidget(widget)
    row.addStretch(1)
    v.addLayout(row)


def _scroll(parent: Any, page: Any, save: Any, names: tuple) -> Any:
    from ..core.ui import scrolled

    page.save = save  # type: ignore[attr-defined]
    return scrolled(parent, page, **{n: getattr(page, n) for n in names})  # (the tests reach the widgets through the tab)


def build(parent: Any) -> Any:
    """"לימוד": what the study screen does."""
    from aqt.qt import QComboBox, QDoubleSpinBox, QHBoxLayout, QPushButton, QSpinBox, QVBoxLayout, QWidget

    page = QWidget(parent)
    v = QVBoxLayout(page)
    v.addWidget(title("לימוד"))
    v.addWidget(note("מה מסך הלימוד עושה. איך הוא נראה – בלשונית \"מראה › מסך הלימוד\". \"למה השאלה כאן?\" נפתח במקש W."))
    boxes = _checks(page, v, _DO_CHECKS)
    trig = QComboBox(page)
    for k, t in _TRIGGERS:
        trig.addItem(t, k)
    trig.setCurrentIndex(max(0, trig.findData(cfg("inline_edit_trigger"))))
    _row(page, v, "מתחילים לערוך ב־", trig)
    boxes["inline_edit"].toggled.connect(trig.setEnabled)
    trig.setEnabled(boxes["inline_edit"].isChecked())
    delay = QDoubleSpinBox(page)
    delay.setRange(0.3, 10.0)
    delay.setSingleStep(0.1)
    delay.setValue(max(300, int(cfg("mc_auto_rate_delay_ms") or 1200)) / 1000)
    _row(page, v, "השהיה לפני הדירוג האוטומטי (שניות)", delay)
    boxes["mc_auto_rate"].toggled.connect(delay.setEnabled)
    delay.setEnabled(boxes["mc_auto_rate"].isChecked())
    hint = QSpinBox(page)
    hint.setRange(1, 1000)
    hint.setValue(max(1, min(1000, int(cfg("ease_hint_answers") or 1))))
    _row(page, v, "השורה שמסבירה את הכפתורים נעלמת אחרי (תשובות)", hint)
    boxes["ease_hint"].toggled.connect(hint.setEnabled)
    hint.setEnabled(boxes["ease_hint"].isChecked())
    from . import extras

    again = QPushButton("להציג שוב את השורה שמסבירה את הכפתורים", page)
    again.clicked.connect(lambda: extras.reset_ease_hint())
    arow = QHBoxLayout()
    arow.addWidget(again)
    arow.addStretch(1)
    v.addLayout(arow)
    v.addWidget(note("בזמן לימוד: F2 – כל השדות של השאלה לעריכה, Ctrl+L – חלונית החפיסות (אפשר לשנות בלשונית \"קיצורים\")."))
    v.addStretch(1)

    def save() -> bool:
        set_many({**{k: b.isChecked() for k, b in boxes.items()}, "inline_edit_trigger": trig.currentData(),
                  "mc_auto_rate_delay_ms": int(round(delay.value() * 1000)), "ease_hint_answers": hint.value()})
        return False

    page.boxes, page.trigger, page.delay = boxes, trig, delay  # type: ignore[attr-defined]
    page.spins = {"ease_hint_answers": hint}  # type: ignore[attr-defined]
    return _scroll(parent, page, save, ("boxes", "trigger", "delay", "spins"))


def build_look(parent: Any) -> Any:
    """"מראה › מסך הלימוד": how the study screen looks."""
    from aqt.qt import QComboBox, QHBoxLayout, QPushButton, QSpinBox, QVBoxLayout, QWidget

    page = QWidget(parent)
    v = QVBoxLayout(page)
    v.addWidget(title("מראה › מסך הלימוד"))
    v.addWidget(note("הצבעים – מהערכה שב\"מראה › צבעים\", משותפת לדף הבית ולמסך הלימוד. "
                     "כפתורי התשובה משתנים רק כשהכפתורים הצבעוניים של התוסף מופעלים."))
    boxes = _checks(page, v, _LOOK_CHECKS)
    combos = {}
    for key, text, choices in _LOOK_COMBOS:
        cb = QComboBox(page)
        for k, t in choices:
            cb.addItem(t, k)
        cb.setCurrentIndex(max(0, cb.findData(cfg(key))))
        _row(page, v, text, cb)
        combos[key] = cb
    spins = {}
    for key, text, lo, hi in _LOOK_SPINS:
        sp = QSpinBox(page)
        sp.setRange(lo, hi)
        sp.setValue(max(lo, min(hi, int(cfg(key) or 0))))
        _row(page, v, text, sp)
        spins[key] = sp
    boxes["fixed_text_zoom"].toggled.connect(spins["card_width"].setEnabled)
    spins["card_width"].setEnabled(boxes["fixed_text_zoom"].isChecked())
    # the layout: a layer of the design center – shown here, edited there
    from .appearance import CHOICES

    now = dict(CHOICES).get(cfg("review_layout"), "")
    v.addWidget(note(f"פריסת מסך הלימוד: {now}. נבחרת ב\"מראה › עיצוב\", יחד עם שאר הממשק."))

    def to_design() -> None:
        from ..core.ui import show_tab

        show_tab(page, "מראה › עיצוב")

    go = QPushButton("לפריסה ב\"מראה › עיצוב\"…", page)
    go.clicked.connect(to_design)
    grow = QHBoxLayout()
    grow.addWidget(go)
    grow.addStretch(1)
    v.addLayout(grow)
    v.addStretch(1)

    def save() -> bool:
        set_many({**{k: b.isChecked() for k, b in boxes.items()},
                  **{k: cb.currentData() for k, cb in combos.items()},
                  **{k: sp.value() for k, sp in spins.items()}})
        return False

    page.boxes, page.combos, page.spins = boxes, combos, spins  # type: ignore[attr-defined]
    return _scroll(parent, page, save, ("boxes", "combos", "spins"))
