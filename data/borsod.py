"""Bringing over the settings of "בור סוד" (the add-on this one merged), once.

His questions, place tags, personal books and abbreviations are already in the
collection (the same keys), so they need nothing. What lives in his add-on settings is
mapped here; plan() is pure, so the mapping can be tested on its own.
"""

from __future__ import annotations

from typing import Any

PACKAGE = "hebrew_seforim_theme"
EXAMS_KEY = "sederLimudPlaceExams"


def plan(bs: dict) -> tuple[dict, list[dict], list[str]]:
    """His config → (our settings, his range exams, lines to show the user)."""
    ours: dict[str, Any] = {}
    lines: list[str] = []
    avoid = {int(x) for x in bs.get("avoid_weekdays", [5]) if str(x).lstrip("-").isdigit()}
    days = [d for d in range(7) if d not in avoid]  # both use Python's weekday() (Monday = 0)
    if days:
        ours["study_days"] = days
        names = ["שני", "שלישי", "רביעי", "חמישי", "שישי", "שבת", "ראשון"]
        off = [names[d] for d in sorted(avoid) if 0 <= d <= 6]
        lines.append("ימים בלי לימוד: " + (", ".join(off) if off else "אין"))
    if "avoid_yom_tov" in bs:
        ours["skip_yomtov"] = bool(bs["avoid_yom_tov"])
        lines.append("דילוג על ימים טובים: " + ("כן" if ours["skip_yomtov"] else "לא"))
    if "yom_tov_diaspora" in bs:
        ours["diaspora"] = bool(bs["yom_tov_diaspora"])
        lines.append("ימים טובים: " + ("חוץ לארץ" if ours["diaspora"] else "ארץ ישראל"))
    for theirs, mine, text in (("review_badge", "review_badge", "שורת מידע מעל השאלה"),
                               ("style_menubar", "style_menubar", "שורת תפריט צבועה"),
                               ("dark_titlebar", "dark_titlebar", "כותרת חלון כהה")):
        if theirs in bs:
            ours[mine] = bool(bs[theirs])
            lines.append(f"{text}: {'כן' if ours[mine] else 'לא'}")
    ours["home_look"] = "borsod"
    ours["theme_preset"] = "bor_sod"
    lines.append("המראה: בור סוד")
    exams = [e for e in (bs.get("exams") or []) if isinstance(e, dict) and e.get("book") and e.get("date")]
    if exams:
        lines.append(f"מבחנים על טווח בספר: {len(exams)}")
    return ours, exams, lines


def installed_config() -> dict | None:
    """His settings, if his add-on is installed (on or off)."""
    from aqt import mw

    try:
        if PACKAGE not in mw.addonManager.allAddons():
            return None
        meta = mw.addonManager.addonMeta(PACKAGE) or {}
        return meta.get("config") or mw.addonManager.addonConfigDefaults(PACKAGE) or {}
    except Exception:
        return None


def apply(bs: dict) -> list[str]:
    from aqt import mw

    from ..core import events
    from ..core.config import DEFAULTS, set_many

    ours, exams, lines = plan(bs)
    set_many({k: v for k, v in ours.items() if k in DEFAULTS})
    if exams:
        have = mw.col.get_config(EXAMS_KEY, []) or []
        ids = {e.get("id") for e in have}
        mw.col.set_config(EXAMS_KEY, have + [e for e in exams if e.get("id") not in ids])
    events.emit("schedule_changed")
    return lines


def offer(force: bool = False) -> None:
    """Asks once (or every time from the menu) whether to bring his settings over."""
    from aqt import mw
    from aqt.utils import askUser, showInfo, tooltip

    from ..core.config import cfg, set_cfg

    if not force and cfg("borsod_settings_offered"):
        return
    bs = installed_config()
    if bs is None:
        if force:
            tooltip("בור סוד לא מותקן כאן – אין הגדרות להעביר.", parent=mw)
        return
    set_cfg("borsod_settings_offered", True)
    _ours, _exams, lines = plan(bs)
    text = ("נמצא התוסף \"בור סוד\". להעביר מההגדרות שלו לסדר לימוד?\n\n" + "\n".join("• " + x for x in lines) +
            "\n\nהספרים האישיים, הקיצורים ותגיות המקום כבר שמורים באוסף ועוברים לבד.\n"
            "כדאי לכבות את בור סוד אחרי ההעברה – שני התוספים עושים את אותה עבודה.")
    if askUser(text, parent=mw, title="העברה מבור סוד"):
        apply(bs)
        showInfo("ההגדרות הועברו ✔", parent=mw, title="העברה מבור סוד")
