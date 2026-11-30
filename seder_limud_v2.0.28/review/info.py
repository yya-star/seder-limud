"""What the study screen tells you about a question: the line above the card
(which repetition, when the last one was, its place) and "למה השאלה כאן?"."""

from __future__ import annotations

import datetime as dt
import html
import re
from typing import Any

from ..core.qt import mw as _mw

BUTTONS = ("שוב", "קשה", "טוב", "קל")


def _ago(days: int) -> str:
    return "היום" if days <= 0 else "אתמול" if days == 1 else f"לפני {days} ימים"


def badge(card: Any) -> list[str]:
    """Short pieces for the line above the card."""
    from ..core import features
    from ..core.day import today

    col = _mw().col
    out = []
    rows = col.db.all("select id from revlog where cid = ? and ease > 0 order by id", card.id)
    if not rows:
        out.append("שאלה חדשה")
    else:
        out.append(f"חזרה {len(rows) + 1}")
        last = dt.date.fromtimestamp(rows[-1][0] / 1000)
        out.append("הקודמת " + _ago((today() - last).days))
    if features.is_active("places"):
        from ..places import store, tags

        pl = tags.first_place(card.note().tags)
        if pl:
            out.append(store.place_label(*pl).replace("שולחן ערוך, ", "שו״ע "))
    return out


def fix_spacing(text: str) -> str:
    """Anki writes "3ימים" (no space, with direction marks between): add the space;
    and "1 ימים" becomes "יום אחד"."""
    text = re.sub("(\\d)([\u2066-\u2069\u200e\u200f]*)(?=[\u0590-\u05FF])", "\\1\\2 ", text)
    return re.sub("(^|[^\\d\u2066-\u2069])[\u2066-\u2069]?1[\u2066-\u2069]? ימים", "\\1יום אחד", text)


def why_lines(card: Any) -> list[str]:
    """Plain sentences about a question in review. Reads only – nothing changes."""
    from ..core.day import today
    from ..schedule.hebcal import hebrew_text

    col = _mw().col
    st = col.card_stats_data(card.id)
    t = today()
    out: list[str] = []
    if card.type == 0:
        out.append("שאלה חדשה – זו הפעם הראשונה שהיא מופיעה.")
    else:
        if st.latest_review:
            seen = dt.date.fromtimestamp(st.latest_review)
            out.append(f"ראיתם אותה {_ago((t - seen).days)} ({hebrew_text(seen, with_year=False)}).")
        if card.type in (1, 3):
            out.append("היא עדיין בשלבי למידה, ולכן חוזרת בקרוב עד שתיקלט.")
        elif card.queue == 2:
            late = col.sched.today - (card.odue if card.odid else card.due)
            if late > 0:
                out.append("היא הייתה אמורה לחזור אתמול." if late == 1 else f"היא הייתה אמורה לחזור לפני {late} ימים.")
            elif late == 0:
                out.append("היום הגיע הזמן שלה.")
            else:
                out.append(f"לפי התזמון היא הייתה חוזרת רק {'מחר' if late == -1 else f'בעוד {-late} ימים'} "
                           "(לומדים אותה עכשיו מוקדם).")
    if st.HasField("memory_state") and card.type == 2:
        if st.fsrs_retrievability:
            goal = st.desired_retention or 0.9
            out.append(f"הסיכוי שתזכרו אותה עכשיו: כ-{round(st.fsrs_retrievability * 100)}% "
                       f"(המטרה: {round(goal * 100)}%).")
        if st.memory_state.stability:
            out.append(f"הזיכרון שלה \"מחזיק\" כ-{round(st.memory_state.stability)} ימים.")
    if st.lapses:
        out.append("נשכחה פעם אחת עד היום." if st.lapses == 1 else f"נשכחה {st.lapses} פעמים עד היום.")
    try:
        rv = _mw().reviewer
        v3 = getattr(rv, "_v3", None)
        states = (v3.states if v3 is not None and rv.card is not None and rv.card.id == card.id
                  else col._backend.get_scheduling_states(card.id))
        labels = [fix_spacing(x) for x in col.sched.describe_next_states(states)]
        out.append("אם תענו: " + " · ".join(f"{b} ← {lab}" for b, lab in zip(BUTTONS, labels)))
    except Exception:
        from ..core.errors import log_error

        log_error("why: next states")
    return [html.escape(x) for x in out]
