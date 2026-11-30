"""Keyboard shortcuts: one list for the whole add-on.

Every editable shortcut lives in the config under its key below; the settings
page ("קיצורי מקשים") is built from this list, and the screens read the keys
through ``key()`` so a change applies everywhere.
"""

from __future__ import annotations


from aqt.qt import *

from .config import cfg

# (group, config key, description, default)
EDITABLE: list[tuple[str, str, str, str]] = [
    ("לימוד", "why_shortcut", "למה השאלה הזו כאן?", "W"),
    ("לימוד", "clean_mode_shortcut", "ממשק נקי / רגיל", "Ctrl+Shift+F"),
    ("לימוד", "nav_next_shortcut", "לשאלה הבאה בלי לענות", "Alt+Right"),
    ("לימוד", "nav_prev_shortcut", "לשאלה הקודמת בלי לענות", "Alt+Left"),
    ("לימוד", "edit_mode_shortcut", "כל השדות לעריכה", "F2"),
    ("לימוד", "review_sidebar_shortcut", "חלונית החפיסות", "Ctrl+L"),
    ("דף הבית והוספה", "quick_add_shortcut", "הוספה מהירה (חלון קטן, גם בזמן לימוד)", "Alt+Q"),
]

# shown for reference only (Anki's own keys / numbers, and the add-on's fixed keys)
FIXED: list[tuple[str, str, str]] = [
    ("לימוד", "הצגת התשובה", "רווח / Enter"),
    ("לימוד", "כפתורי התשובה", "שוב 1 · קשה 2 · טוב 3 · קל 4"),
    ("לימוד", "חיצים (אפשר לכבות בלשונית מסך הלימוד)", "↑ הצגת התשובה · ← קל · ↓ טוב · → קשה"),
    ("לימוד", "בחירת תשובה ברב ברירה", "1 – 5"),
    ("לימוד", "ביטול הדירוג האחרון (כשלא עורכים)", "Ctrl+Z"),
    ("עריכה בכרטיס", "מודגש / נטוי / קו תחתון", "Ctrl+B / Ctrl+I / Ctrl+U"),
    ("עריכה בכרטיס", "סיום העריכה", "Ctrl+Enter"),
    ("עריכה בכרטיס", "ביטול השינויים בשדה", "Esc"),
    ("מבחן ותרגול", "הצגת התשובה / הבאה", "רווח / Enter"),
    ("מבחן ותרגול", "כפתורי הציון", "לא ידעתי 1 · חצי 2 · ידעתי 3"),
    ("מבחן ותרגול", "בחירת תשובה ברב ברירה", "1 – 5"),
    ("דף הבית והוספה", "חיפוש שאלה", "Ctrl+F"),
    ("דף הבית והוספה", "סיור: הבא / הקודם / סגירה", "← / → / Esc"),
]

DEFAULT_KEYS = {k: d for _g, k, _t, d in EDITABLE}

from . import config as _config  # noqa: E402

_config.register(DEFAULT_KEYS)

# Hebrew names for keys, for display
_NAMES = {"Return": "Enter", "Esc": "Esc", "Space": "רווח"}


def key(name: str) -> str:
    """The shortcut stored under *name* ('' when the user cleared it)."""
    v = cfg(name)
    return DEFAULT_KEYS.get(name, "") if v is None else str(v)


def label(seq: str) -> str:
    """A shortcut for display: Ctrl+Return → Ctrl+Enter, Space → רווח."""
    if not seq:
        return ""
    return "+".join(_NAMES.get(p, p) for p in seq.split("+"))


# ---------------------------------------------------------------- settings page


class ShortcutsPage(QWidget):
    """A table of every shortcut; the editable ones can be recorded anew."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.edits: dict[str, QKeySequenceEdit] = {}
        v = QVBoxLayout(self)
        intro = QLabel("לחצו על שדה והקישו את הצירוף החדש. ✕ מוחק את הקיצור, ↺ מחזיר את ברירת המחדל.")
        intro.setObjectName("SLMuted")
        intro.setWordWrap(True)
        v.addWidget(intro)
        self.add_key = None
        from .config import DEFAULTS

        if "add_save_key" in DEFAULTS:
            box = QGroupBox("הוספת שאלה")
            f = QFormLayout(box)
            self.add_key = QComboBox()
            for k, t in (("ctrl_enter", "Ctrl+Enter"), ("shift_enter", "Shift+Enter (או Ctrl+Enter)"),
                         ("enter", "Enter (שורה חדשה בשדה: Shift+Enter; או Ctrl+Enter)")):
                self.add_key.addItem(t, k)
            self.add_key.setCurrentIndex(max(0, self.add_key.findData(cfg("add_save_key") or "ctrl_enter")))
            f.addRow("המקש להוספת השאלה:", self.add_key)
            v.addWidget(box)
        forms: dict[str, QFormLayout] = {}
        for g in dict.fromkeys([fg for fg, _t, _k in FIXED] + [eg for eg, _ek, _t, _d in EDITABLE]):
            box = QGroupBox(g)
            forms[g] = QFormLayout(box)
            v.addWidget(box)
            for fg, ftext, fkey in FIXED:
                if fg == g:
                    fixed = QLabel(fkey)
                    fixed.setObjectName("SLMuted")
                    fixed.setAlignment(Qt.AlignmentFlag.AlignAbsolute | Qt.AlignmentFlag.AlignRight
                                       | Qt.AlignmentFlag.AlignVCenter)
                    forms[g].addRow(ftext + ":", fixed)
        for g, k, text, default in EDITABLE:
            form = forms[g]
            edit = QKeySequenceEdit(QKeySequence(key(k)))
            try:
                edit.setClearButtonEnabled(True)
            except AttributeError:
                pass
            if hasattr(edit, "setMaximumSequenceLength"):
                edit.setMaximumSequenceLength(1)
            edit.setLayoutDirection(Qt.LayoutDirection.LeftToRight)
            reset = QToolButton()
            reset.setText("↺")
            reset.setToolTip(f"ברירת מחדל: {label(default)}")
            qconnect(reset.clicked, lambda _=False, e=edit, d=default: e.setKeySequence(QKeySequence(d)))
            row = QHBoxLayout()
            row.addWidget(edit, 1)
            row.addWidget(reset)
            form.addRow(text + ":", row)
            self.edits[k] = edit
        self.warn = QLabel("")
        self.warn.setStyleSheet("color:#c0392b;")
        self.warn.setWordWrap(True)
        v.addWidget(self.warn)
        for e in self.edits.values():
            qconnect(e.keySequenceChanged, lambda _s: self.check())
        v.addStretch()
        self.check()

    def values(self) -> dict[str, str]:
        out = {}
        for k, e in self.edits.items():
            seq = e.keySequence()
            out[k] = seq.toString(QKeySequence.SequenceFormat.PortableText).split(",")[0].strip() if seq.count() else ""
        return out

    def save(self) -> bool:
        from .config import set_many

        changed = {k: v for k, v in self.values().items() if v != key(k)}
        if self.add_key is not None and self.add_key.currentData() != cfg("add_save_key"):
            changed["add_save_key"] = self.add_key.currentData()
        if changed:
            set_many(changed)
        return False

    def check(self) -> None:
        """Warn about a shortcut used twice in the same place."""
        vals = self.values()
        groups = {k: g for g, k, _t, _d in EDITABLE}
        seen: dict[tuple[str, str], str] = {}
        clashes = []
        for k, s in vals.items():
            if not s:
                continue
            sig = (groups[k], s.lower())
            if sig in seen:
                clashes.append(f"{label(s)}: {self._text(seen[sig])} / {self._text(k)}")
            else:
                seen[sig] = k
        self.warn.setText(("אותו קיצור משמש לשני דברים – " + " ; ".join(clashes)) if clashes else "")

    @staticmethod
    def _text(k: str) -> str:
        return next(t for _g, kk, t, _d in EDITABLE if kk == k)
