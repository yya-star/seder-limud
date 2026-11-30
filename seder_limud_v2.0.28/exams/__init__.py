"""Exams and practice – they never touch the review schedule.

  session   an exam / practice session (pure logic)
  pick      which questions: deck, tag, place in the books, last exam's mistakes
  content   what is shown for a question (the card's HTML; multiple choice of our own)
  history   the exams already taken (user_files/exam_history.json)
  center    decks for exams only (under "מבחנים בלבד", 0 new / 0 reviews a day)

The screens are pages of the home screen (home/pages/exam.py, home/cmds/exams.py);
the menu items here open them through the "home_open" event.
"""

from __future__ import annotations

from typing import Any

from ..core import config, events, menu
from ..core.features import Feature
from .session import Session

config.register({
    "exam_default_count": 20,
    "practice_default_count": 20,
    "exam_missed_tag": "מבחן::לחזרה",
    "exam_timer": True,
    "exam_paper_style": False,
    "browser_exam_menu": True,
    # 2.0.13
    "exam_remember": True,
    "exam_arrow_keys": True,
})

# the session on screen: the session itself, and the current question's shuffled options
RUN: dict[str, Any] = {"session": None, "opts": [], "chosen": None, "cid": None}


def start(cids: list[int], title: str, mode: str = "exam") -> Session:
    RUN.update(session=Session(cids=list(cids), title=title, mode=mode), opts=[], chosen=None, cid=None)
    return RUN["session"]


def current() -> Session | None:
    return RUN["session"]


def end() -> None:
    RUN.update(session=None, opts=[], chosen=None, cid=None)


def open_page(**cmd: Any) -> None:
    from aqt.utils import tooltip
    from aqt import mw

    from ..core import features

    if not features.is_active("home"):
        tooltip("המבחנים פועלים בתוך דף הבית – הדליקו אותו בהגדרות ← חלקי התוסף.", parent=mw)
        return
    events.emit("home_open", {"a": "exams", **cmd})


def _browser_menu(browser: Any, menu: Any) -> None:
    """In Anki's browser (right click): an exam / practice on the questions selected there."""
    from ..core.config import cfg

    if not cfg("browser_exam_menu"):
        return
    cids = list(browser.selected_cards())
    if not cids:
        return
    menu.addSeparator()
    for mode, text in (("exam", "מבחן על השאלות המסומנות"), ("practice", "תרגול על השאלות המסומנות")):
        menu.addAction(f"{text} ({len(cids)})", lambda m=mode: _from_browser(browser, cids, m))


def _from_browser(browser: Any, cids: list[int], mode: str) -> None:
    from aqt import mw

    from ..core import features

    if not features.is_active("home"):
        from aqt.utils import tooltip

        tooltip("המבחנים פועלים בתוך דף הבית – הדליקו אותו בהגדרות ← חלקי התוסף.", parent=browser)
        return
    mw.activateWindow()
    events.emit("home_open", {"a": "exam-cids", "cids": list(cids), "mode": mode})


def _setup() -> None:
    from ..core import hooks
    from ..core.settings import add_fields
    from ..core.settings_form import Action, Field

    hooks.on("browser_will_show_context_menu", _browser_menu, "exams: from the browser")
    add_fields("מבחנים", [
        Field("exam_default_count", "כמה שאלות מוצעות במבחן חדש", "int", lo=1, hi=500),
        Field("exam_timer", "שעון במבחן ובתרגול (והזמן המדויק בסיכום)"),
        Field("exam_paper_style", "מראה \"דף מבחן\": דף שורות עם מספר השאלה"),
        Field("browser_exam_menu", "בדפדפן של אנקי (לחיצה ימנית): מבחן / תרגול על השאלות המסומנות"),
        Field("exam_remember", "לזכור מה בחרתי בטופס המבחן (על מה, כמה, סדר…) לפעם הבאה",
              tip="חפיסה או מקום שבחרת בסרגל הצד מאז הפעם הקודמת – גוברים."),
        Field("exam_arrow_keys", "חיצים במבחן: ↑ תשובה / הבאה · ← ידעתי · ↓ חצי · → לא ידעתי"),
        Field("practice_default_count", "כמה שאלות בתרגול מהיר (מכפתור \"תרגול מהיר\" של חפיסה)", "int", lo=1, hi=500),
        Field("exam_missed_tag", "התגית לטעויות", "text", tip="נוספת בלחיצה על \"תגית 'לחזרה' לטעויות\" בסיכום המבחן."),
        Field("exam_root", "שם החפיסה למבחנים בלבד", "text",
              tip="חפיסות שמתחתיה לא נכנסות ללימוד היומי. שינוי השם לא מזיז חפיסות קיימות."),
        Action("מבחן או תרגול…", lambda: open_page()),
        Action("מרכז המבחנים…", lambda: open_page(focus="center")),
    ], order=50)
    menu.add("exams", "📝  מבחן או תרגול…", lambda: open_page())
    menu.add("exams", "🔁  תרגול על מה שטעיתי במבחן הקודם", lambda: open_page(source="missed", mode="practice"))
    menu.add("exams", "🗂  מרכז המבחנים (חפיסות למבחנים בלבד)", lambda: open_page(focus="center"))


FEATURE = Feature(
    key="exams", title="מבחנים ותרגול", setting="exams_enabled", setup=_setup,
    description="מבחן (כל שאלה פעם אחת, ציון בסוף) ותרגול (מה שלא ידעת חוזר עד שהכול ידוע), לפי חפיסה, תגית, מקום "
                "בספר או הטעויות מהמבחן הקודם; רב ברירה נבדק לבד; חפיסות למבחנים בלבד. לא משנה את לוח החזרות. "
                "פועל בתוך דף הבית.")
