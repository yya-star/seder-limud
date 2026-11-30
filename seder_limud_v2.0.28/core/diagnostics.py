"""Menu ← "אבחון: יומן תקלות…": versions, the state of each part, and the error log,
with a copy button – everything needed to report a problem."""

from __future__ import annotations

import html
import json
import os
import platform
from typing import Any

from . import errors, features, hooks

# add-ons that change the same screens; running them together causes conflicts
CONFLICTS = {"hebrew_seforim_theme": "בור סוד"}


def addon_version() -> str:
    path = os.path.join(os.path.dirname(os.path.dirname(__file__)), "manifest.json")
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f).get("human_version", "")
    except Exception:
        return ""


def conflicts() -> list[str]:
    """Names of conflicting add-ons that are installed and enabled."""
    try:
        from aqt import mw

        out = []
        for addon in mw.addonManager.all_addon_meta():
            name = addon.dir_name
            if name in CONFLICTS and addon.enabled:
                out.append(CONFLICTS[name])
        return out
    except Exception:
        errors.log_error("conflicts")
        return []


_STATUS = {"on": "פעיל", "off": "כבוי בהגדרות", "failed": "נכשל בהפעלה", "": "לא הופעל"}


def summary_lines() -> list[str]:
    """Versions and the state of each part (Hebrew, shown right-to-left)."""
    try:
        from anki.buildinfo import version as anki_version
    except Exception:
        anki_version = "?"
    ltr = lambda t: f"\u2066{t}\u2069"  # noqa: E731 – keep Latin text in one piece inside Hebrew
    lines = [f"סדר לימוד – גרסה {ltr(addon_version())}",
             f"אנקי {ltr(anki_version)} · מערכת {ltr(platform.system() + ' ' + platform.release())}"]
    try:
        from aqt import mw

        if mw.col:
            lines.append("אלגוריתם FSRS: " + ("פעיל" if mw.col.get_config("fsrs", False) else "כבוי"))
    except Exception:
        pass
    found = conflicts()
    if found:
        lines.append("⚠ מותקנים ופעילים גם: " + ", ".join(found) + " – עדיף לכבות אותם.")
    lines.append("חלקי התוסף:")
    for f in features.FEATURES:
        lines.append(f"  • {f.title}: {_STATUS.get(f.status, f.status)}")
    if not features.FEATURES:
        lines.append("  • (עדיין אין)")
    if hooks.missing:
        lines.append("חיבורים שחסרים בגרסת אנקי הזו: " + ", ".join(hooks.missing))
    lines.append(f"חיבורים לאנקי: {len(hooks.connected)} · תקלות מאז ההפעלה: {errors.session_count()}")
    return lines


def report() -> str:
    """Everything, as plain text (for copying)."""
    log = errors.read_log().strip()
    return "\n".join(summary_lines()) + "\n\n" + (log if log else "אין תקלות רשומות.")


def open_dialog() -> Any:
    from aqt import mw
    from aqt.qt import (QApplication, QDesktopServices, QDialog, QDialogButtonBox, QFont, QLabel,
                        QPlainTextEdit, QUrl, QVBoxLayout, Qt, qconnect)

    d = QDialog(mw)
    d.setWindowTitle("יומן תקלות – סדר לימוד")
    d.setLayoutDirection(Qt.LayoutDirection.RightToLeft)
    d.resize(760, 520)
    from .ui import fit_when_shown

    fit_when_shown(d)
    lay = QVBoxLayout(d)
    head = QLabel(d)
    head.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
    lay.addWidget(head)
    lay.addWidget(QLabel("יומן התקלות:", d))
    text = QPlainTextEdit(d)  # tracebacks are English: left-to-right
    text.setReadOnly(True)
    text.setLayoutDirection(Qt.LayoutDirection.LeftToRight)
    text.setFont(QFont("Consolas", 10))
    lay.addWidget(text)

    def fill() -> None:
        head.setText("<div dir='rtl'>" + "<br>".join(html.escape(x) for x in summary_lines()) + "</div>")
        text.setPlainText(errors.read_log().strip() or "אין תקלות רשומות.")

    fill()
    box = QDialogButtonBox(d)
    copy = box.addButton("העתקה", QDialogButtonBox.ButtonRole.ActionRole)
    clear = box.addButton("ניקוי היומן", QDialogButtonBox.ButtonRole.ResetRole)
    folder = box.addButton("פתיחת התיקייה", QDialogButtonBox.ButtonRole.ActionRole)
    close = box.addButton("סגירה", QDialogButtonBox.ButtonRole.RejectRole)
    lay.addWidget(box)

    def do_copy() -> None:
        QApplication.clipboard().setText(report())
        copy.setText("הועתק ✓")

    def do_clear() -> None:
        errors.clear_log()
        fill()

    qconnect(copy.clicked, do_copy)
    qconnect(clear.clicked, do_clear)
    qconnect(folder.clicked, lambda: QDesktopServices.openUrl(QUrl.fromLocalFile(errors.user_dir())))
    qconnect(close.clicked, d.reject)
    d.show()
    return d


# Chromium (inside Qt) prints "unknown error" to the console on Windows, and Anki shows anything
# printed there as an error window. Anki already ignores the known translations of that line;
# newer Chromium words the Hebrew one differently, so it got through as "שגיאה לא מוכרת".
CHROMIUM_NOISE = ("שגיאה לא מוכרת", "שגיאה לא מוכרת.")


def is_chromium_noise(text: str) -> bool:
    """True only when every line of the text is that Chromium line (a real error has more)."""
    lines = [ln.strip() for ln in (text or "").splitlines() if ln.strip()]
    return bool(lines) and all(ln in CHROMIUM_NOISE for ln in lines)


def quiet_chromium_noise() -> None:
    try:
        import aqt.errors as ae
    except Exception:
        return
    original = getattr(ae, "is_chromium_cert_error", None)
    if original is None or getattr(original, "_sl_wrapped", False):
        return

    def wrapped(error: str) -> bool:
        return original(error) or is_chromium_noise(error)

    wrapped._sl_wrapped = True  # type: ignore[attr-defined]
    ae.is_chromium_cert_error = wrapped


def install() -> None:
    from . import menu

    quiet_chromium_noise()
    menu.add("help", "אבחון: יומן תקלות…", open_dialog)
    menu.add("help", "אודות סדר לימוד…", about)


def about() -> None:
    from aqt.utils import showInfo

    showInfo(f"סדר לימוד {addon_version()}\nממשק לימוד תורני לאנקי.", title="סדר לימוד")
