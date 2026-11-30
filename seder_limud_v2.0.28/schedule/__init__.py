"""Scheduling: Hebrew calendar, study days and days off, vacations, exam dates,
the memory goal, and the "התזמון שלי" window.

Nothing here overrides Anki's scheduler: it sets Anki's own options (steps,
limits, Easy Days, desired retention) and moves due dates with "set due date"
(without "!"), so FSRS and SM-2 keep working as usual.

  hebcal      the Hebrew calendar and Yom Tov (pure)
  offdays     study days, Yom Tov and vacations → is this a day off?
  moves       moving reviews off days off, spreading a backlog, "as if it didn't exist"
  examdate    an exam on a date for a deck
  presets     changing deck options presets the way Anki's options screen does
  memory      the memory goal (FSRS desired retention) with its price
  mysched     the "התזמון שלי" window
  vacations   the "חופשות והפסקות" window
  dates_ui    the Hebrew date picker and small date windows
"""

from __future__ import annotations

from ..core import config, hooks, menu
from ..core.errors import log_error
from ..core.features import Feature
from ..core.qt import lazy

config.register({
    "study_days": [0, 1, 2, 3, 4, 6],
    "skip_yomtov": True,
    "diaspora": False,
    "vacations": [],
    "off_day_mode": "before",
    "auto_move_off_days": True,
    "schedule_apply_all": True,
    "new_review_order": "anki",
})

EASY_DAYS_KEY = "sederLimudEasyDaysApplied"
# new_review_order → Anki's "new/review order" (new_mix) in every options preset; "anki" = leave as it is
NEW_MIX = {"mix": "REVIEW_MIX_MIX_WITH_REVIEWS", "new_first": "REVIEW_MIX_BEFORE_REVIEWS",
           "reviews_first": "REVIEW_MIX_AFTER_REVIEWS"}


def _on_config_change() -> None:
    from .offdays import reset

    reset()


def apply_new_order(changed: dict) -> None:
    """On saving the "תזמון" tab: if the order of new questions changed, set it in every preset
    (one step, through Anki's own options operation – it can be undone)."""
    choice = changed.get("new_review_order")
    if choice not in NEW_MIX:
        return
    from aqt import mw
    from anki import deck_config_pb2 as pb

    from . import presets

    value = pb.DeckConfig.Config.ReviewMix.Value(NEW_MIX[choice])
    decks = mw.col.decks.all_names_and_ids(include_filtered=False)
    if not decks:
        return

    def change(conf) -> None:  # noqa: ANN001
        conf.new_mix = value

    presets.update(mw, decks[0].id, change, change_others=change)


def _setup() -> None:
    from ..core.settings import add_fields
    from ..core.settings_form import Action, Field, Heading

    config.on_change(_on_config_change)
    add_fields("תזמון", [
        Field("study_days", "ימי לימוד", "days", tip="ביום שאינו מסומן לא יהיו חזרות – הן יוקדמו או יידחו."),
        Field("skip_yomtov", "גם ימים טובים הם ימים בלי לימוד"),
        Field("diaspora", "ימים טובים של חוץ לארץ"),
        Field("off_day_mode", "חזרה שנופלת על יום בלי לימוד", "choice",
              choices=[("before", "להקדים ליום הלימוד שלפני"), ("after", "לדחות ליום הלימוד שאחרי"),
                       ("freeze", "כאילו היום לא קיים (הכול זז קדימה)")]),
        Field("auto_move_off_days", "לסדר את זה לבד פעם ביום, בפתיחת אנקי"),
        Field("schedule_apply_all", "\"התזמון שלי\" מהתפריט חל על כל החפיסות"),
        Field("new_review_order", "שאלות חדשות בזמן הלימוד", "choice",
              choices=[("anki", "כמו שמוגדר באנקי (לא לשנות)"), ("mix", "מעורבבות עם החזרות"),
                       ("new_first", "לפני החזרות"), ("reviews_first", "אחרי החזרות")],
              tip="נקבע בהגדרות של אנקי לכל קבוצות ההגדרות כשלוחצים \"שמירה\" (אפשר לבטל: עריכה ← בטל)."),
        Heading("חלונות"),
        Action("התזמון שלי (מרווחים, חדשות ביום)…", lazy("schedule.mysched", "open_my_schedule")),
        Action("זכירה (FSRS)…", lazy("schedule.memory", "open_memory")),
        Action("חופשות והפסקות…", lazy("schedule.vacations", "open_vacations")),
        Action("מבחן בתאריך…", lazy("schedule.examdate", "open_exam_date")),
        Action("תוכנית לפי יעד (לסיים את החדשות עד תאריך)…", lazy("schedule.plan", "open_plan")),
        Action("פיזור חזרות שהצטברו…", lazy("schedule.moves", "spread_backlog")),
    ], order=20, on_save=apply_new_order)
    menu.add("study", "⚙  התזמון שלי…", lazy("schedule.mysched", "open_my_schedule"))
    menu.add("study", "🧠  זכירה…", lazy("schedule.memory", "open_memory"))
    menu.add("study", "📅  מבחן בתאריך…", lazy("schedule.examdate", "open_exam_date"))
    menu.add("study", "🎯  תוכנית לפי יעד…", lazy("schedule.plan", "open_plan"))
    menu.add("study", "🏖  חופשות והפסקות…", lazy("schedule.vacations", "open_vacations"))
    menu.add("study", "⇉  פיזור חזרות שהצטברו…", lazy("schedule.moves", "spread_backlog"))
    hooks.on("reviewer_did_answer_card", lazy("schedule.examdate", "on_answer"), "exam date after answer")


def sync_easy_days(background: bool = False) -> bool:
    """Give the study days to Anki's Easy Days in every preset – once, and again
    whenever they change. Returns True if presets were updated."""
    from aqt import mw

    from . import presets
    from .offdays import current

    wanted = current().easy_days()
    if mw.col.get_config(EASY_DAYS_KEY, None) == wanted:
        return False
    decks = mw.col.decks.all_names_and_ids(include_filtered=False)
    if not decks:
        return False

    def set_easy(conf) -> None:  # noqa: ANN001
        presets.set_list(conf.easy_days_percentages, wanted)

    presets.update(mw, decks[0].id, set_easy, change_others=set_easy, background=background)
    mw.col.set_config(EASY_DAYS_KEY, wanted)
    return True


def _on_profile() -> None:
    for name, fn in (("easy days", sync_easy_days),
                     ("off days", lazy("schedule.moves", "auto_on_open")),
                     ("exam dates", lazy("schedule.examdate", "daily")),
                     ("study plans", lazy("schedule.plan", "daily"))):
        try:
            fn()
        except Exception:
            log_error(name)


FEATURE = Feature(
    key="schedule", title="תזמון, ימי לימוד ומבחנים", setting="schedule_enabled", setup=_setup,
    on_profile=_on_profile,
    description="\"התזמון שלי\", ימי לימוד ושבת, ימים טובים וחופשות, מבחן בתאריך, מטרת זכירה, פיזור חזרות. "
                "כשכבוי: החזרות לא מוזזות מימי חופש, ואנקי מתזמן כרגיל לפי ההגדרות שכבר נשמרו.")
