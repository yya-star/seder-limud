"""The "מסך הלימוד" tab in the settings window."""

from __future__ import annotations

from typing import Any

from ..core.config import cfg, set_many
from ..core.ui import note, title

_CHECKS = [
    ("review_style", "הכרטיס כדף במראה של דף הבית"),
    ("answer_buttons_style", "כפתורי תשובה גדולים וצבעוניים של התוסף (כבוי: כמו באנקי, או כמו תוסף כפתורים אחר)"),
    ("review_badge", "שורת מידע מעל הכרטיס (איזו חזרה, מתי הקודמת, המקום, כמה נשארו)"),
    ("inline_edit", "עריכה ישירה של השאלה והתשובה על הכרטיס (כבוי אם יש תוסף עריכה אחר, כמו Edit Field During Review)"),
    ("fields_panel", "F2: כל השדות של השאלה מתחת לכרטיס, לעריכה (גם שדות שלא מוצגים בכרטיס)"),
    ("arrow_rating", "חיצים: ↑ מציג את התשובה, ואחריה ← קל · ↓ טוב · → קשה"),
    ("fit_to_screen", "כרטיס ארוך מוקטן כדי להיכנס למסך"),
    ("clean_review", "ממשק נקי בזמן לימוד: בלי צבעים, מסגרות ותפריטים, לריכוז (מקש Ctrl+Shift+F)"),
    ("mc_highlight_suggestion", "ברב ברירה: לסמן את כפתור הדירוג שמתאים לתשובה (נכון → טוב, שגוי → שוב)"),
    ("mc_auto_rate", "ברב ברירה: לדרג אוטומטית ולעבור לשאלה הבאה אחרי רגע"),
    ("review_nav", "חיצים בצדי הכרטיס (וגם Alt+→ / Alt+←) לשאלה הבאה / הקודמת בלי לענות"),
    ("fixed_text_zoom", "Ctrl+גלגלת משנה את רוחב הכרטיס ולא את גודל הכתב (Ctrl+0 מחזיר)"),
    ("show_key_hints", "לכתוב על כל כפתור תשובה את המקש שלו"),
    ("hide_answer_intervals", "להסתיר את הזמן עד החזרה הבאה (מעל הכפתורים)"),
    ("ease_hint", "בהתחלה: שורה קטנה מתחת לכפתורים שמסבירה מה כל אחד אומר (נעלמת לבד)"),
]
_SHORT_CHECKS = {
    "answer_buttons_style": "כפתורי תשובה צבעוניים",
    "review_badge": "שורת מידע מעל הכרטיס",
    "inline_edit": "עריכה ישירה על הכרטיס",
    "fields_panel": "עריכת כל שדות הכרטיס עם F2",
    "arrow_rating": "דירוג באמצעות החיצים",
    "clean_review": "ממשק נקי בזמן לימוד (Ctrl+Shift+F)",
    "mc_highlight_suggestion": "הדגשת דירוג מוצע ברב ברירה",
    "review_nav": "מעבר בין שאלות באמצעות החיצים",
    "fixed_text_zoom": "Ctrl+גלגלת משנה את רוחב הכרטיס",
    "ease_hint": "הסבר קצר מתחת לכפתורי התשובה",
}
_TRIGGERS = [("click", "לחיצה"), ("dbl", "לחיצה כפולה"), ("ctrl", "Ctrl + לחיצה")]
# (setting, label, choices) – combo boxes under the check boxes
_COMBOS = [
    ("answer_button_size", "גודל כפתורי התשובה", [("normal", "רגיל"), ("large", "גדול"), ("xlarge", "גדול מאוד")]),
    ("card_style", "עיצוב הכרטיס", [("page", "דף במראה של דף הבית"), ("scroll", "מגילה – דף קלף במסגרת זהב, על רקע כחול")]),
    ("card_align", "יישור הטקסט בכרטיס", [("center", "למרכז"), ("right", "לימין"), ("original", "כמו בתבנית של הכרטיס")]),
]


def build(parent: Any) -> Any:
    from aqt.qt import (QCheckBox, QComboBox, QDoubleSpinBox, QHBoxLayout, QLabel, QPushButton, QScrollArea, QSpinBox,
                        QVBoxLayout, QWidget)

    page = QWidget(parent)
    v = QVBoxLayout(page)
    v.addWidget(title("מסך הלימוד"))
    v.addWidget(note("המראה עצמו (שקט / בור סוד / קלף / כהה) נבחר בדף הבית, והוא משותף לשני המסכים. "
                     "\"למה השאלה כאן?\" נפתח במקש W."))
    v.addWidget(note("הפריסה של מסך הלימוד (רגיל / שולחן עבודה / לוח בקרה / ספרייה / מיקוד) נבחרת בלשונית "
                     "\"מראה › עיצוב\", יחד עם שאר הממשק. כפתורי התשובה משתנים רק אם הופעל עיצוב הכפתורים."))
    fit_width = bool(cfg("fit_narrow_ui"))
    boxes = {}
    for key, text in _CHECKS:
        b = QCheckBox(_SHORT_CHECKS.get(key, text) if fit_width else text, page)
        if fit_width and key in _SHORT_CHECKS:
            b.setToolTip(text)
        b.setChecked(bool(cfg(key)))
        v.addWidget(b)
        boxes[key] = b
    row = QHBoxLayout()
    row.addWidget(QLabel("מתחילים לערוך ב־", page))
    trig = QComboBox(page)
    for k, t in _TRIGGERS:
        trig.addItem(t, k)
    trig.setCurrentIndex(max(0, [k for k, _t in _TRIGGERS].index(cfg("inline_edit_trigger"))
                             if cfg("inline_edit_trigger") in dict(_TRIGGERS) else 0))
    row.addWidget(trig)
    row.addStretch(1)
    v.addLayout(row)
    boxes["inline_edit"].toggled.connect(trig.setEnabled)
    trig.setEnabled(boxes["inline_edit"].isChecked())
    drow = QHBoxLayout()
    drow.addWidget(QLabel("השהיה לפני הדירוג האוטומטי (שניות)", page))
    delay = QDoubleSpinBox(page)
    delay.setRange(0.3, 10.0)
    delay.setSingleStep(0.1)
    delay.setValue(max(300, int(cfg("mc_auto_rate_delay_ms") or 1200)) / 1000)
    drow.addWidget(delay)
    drow.addStretch(1)
    v.addLayout(drow)
    boxes["mc_auto_rate"].toggled.connect(delay.setEnabled)
    delay.setEnabled(boxes["mc_auto_rate"].isChecked())
    combos = {}
    for key, text, choices in _COMBOS:
        crow = QHBoxLayout()
        crow.addWidget(QLabel(text, page))
        cb = QComboBox(page)
        for k, t in choices:
            cb.addItem(t, k)
        cb.setCurrentIndex(max(0, cb.findData(cfg(key))))
        crow.addWidget(cb)
        crow.addStretch(1)
        v.addLayout(crow)
        combos[key] = cb
    spins = {}
    for key, text, lo, hi in (("reviewer_font_size", "גודל הכתב בכרטיס (0 = לפי המראה)", 0, 80),
                              ("card_width", "רוחב הכרטיס (בפיקסלים, כש-Ctrl+גלגלת משנה רוחב)", 320, 1600),
                              ("ease_hint_answers", "השורה שמסבירה את הכפתורים נעלמת אחרי (תשובות)", 1, 1000)):
        srow = QHBoxLayout()
        srow.addWidget(QLabel(text, page))
        sp = QSpinBox(page)
        sp.setRange(lo, hi)
        sp.setValue(max(lo, min(hi, int(cfg(key) or 0))))
        srow.addWidget(sp)
        srow.addStretch(1)
        v.addLayout(srow)
        spins[key] = sp
    boxes["fixed_text_zoom"].toggled.connect(spins["card_width"].setEnabled)
    spins["card_width"].setEnabled(boxes["fixed_text_zoom"].isChecked())
    boxes["ease_hint"].toggled.connect(spins["ease_hint_answers"].setEnabled)
    spins["ease_hint_answers"].setEnabled(boxes["ease_hint"].isChecked())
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
                  "mc_auto_rate_delay_ms": int(round(delay.value() * 1000)),
                  **{k: cb.currentData() for k, cb in combos.items()},
                  **{k: sp.value() for k, sp in spins.items()}})
        return False

    page.save = save  # type: ignore[attr-defined]
    page.boxes = boxes  # type: ignore[attr-defined]
    page.trigger = trig  # type: ignore[attr-defined]
    page.delay = delay  # type: ignore[attr-defined]
    page.combos = combos  # type: ignore[attr-defined]
    page.spins = spins  # type: ignore[attr-defined]
    # the tab grew: scroll it (the tests reach the widgets through .page)
    sa = QScrollArea(parent)
    sa.setWidgetResizable(True)
    sa.setWidget(page)
    sa.save = save  # type: ignore[attr-defined]
    sa.page = page  # type: ignore[attr-defined]
    for name in ("boxes", "trigger", "delay", "combos", "spins"):
        setattr(sa, name, getattr(page, name))
    return sa
