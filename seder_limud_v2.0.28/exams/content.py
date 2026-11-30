"""What an exam shows for a question: the card's own HTML (without its scripts, which
can't run inside the home page) and, for multiple choice, options of our own."""

from __future__ import annotations

import random
import re
from typing import Any

from ..core import htmlsafe
from ..core.qt import mw as _mw

_SCRIPT = re.compile(r"(?is)<script\b.*?</script>")
_STYLE = re.compile(r"(?is)<style\b.*?</style>")
_ANSWER_HR = re.compile(r"(?i)<hr[^>]*id=.?answer.?[^>]*>")


def _prep(text: str) -> str:
    try:
        text = _mw().prepare_card_text_for_display(text)
    except Exception:
        pass
    # shown inside the home page: nothing in it may run or press the page's buttons (core/htmlsafe.py)
    return htmlsafe.clean(text, keep_style=True)


def is_mc(card: Any) -> bool:
    from ..questions.notetypes import MC_NAME

    try:
        return card.note_type()["name"] == MC_NAME
    except Exception:
        return False


def plain(h: str) -> str:
    from anki.utils import strip_html

    return re.sub(r"\s+", " ", strip_html(_STYLE.sub("", _SCRIPT.sub("", h or "")))).strip()


def css(card: Any) -> str:
    return card.note_type().get("css", "")


def question(card: Any) -> str:
    return _SCRIPT.sub("", _prep(card.question()))


def answer(card: Any) -> str:
    return _SCRIPT.sub("", _prep(card.answer()))


def mc_options(card: Any, rng: random.Random | None = None) -> tuple[str, list[tuple[int, str]]]:
    """(the question's HTML, [(option index – 0 is the correct one, option HTML)] shuffled)."""
    from ..questions import notetypes as nt

    note = card.note()
    opts = [(0, note[nt.F_CORRECT])] + [(i, note[f]) for i, f in enumerate(nt.F_WRONG, start=1)
                                        if f in note and note[f].strip()]
    (rng or random).shuffle(opts)
    return _prep(note[nt.F_Q]), [(k, _prep(h)) for k, h in opts]


def mc_extra(card: Any) -> str:
    """The explanation and the source, for after the choice."""
    from ..questions import notetypes as nt

    note = card.note()
    out = ""
    if nt.F_EXPL in note and note[nt.F_EXPL].strip():
        out += f'<div class="sl-expl"><span class="sl-lbl">הסבר</span>{_prep(note[nt.F_EXPL])}</div>'
    if nt.F_SRC in note and note[nt.F_SRC].strip():
        out += f'<div class="sl-source">מקור: {_prep(note[nt.F_SRC])}</div>'
    return out


def short_question(card: Any, n: int = 140) -> str:
    if is_mc(card):
        from ..questions.notetypes import F_Q

        q = plain(card.note()[F_Q])
    else:
        q = plain(card.question())
    return q if len(q) <= n else q[:n] + "…"


def short_answer(card: Any, n: int = 180) -> str:
    if is_mc(card):
        from ..questions.notetypes import F_CORRECT

        a = plain(card.note()[F_CORRECT])
    else:
        a = plain(_ANSWER_HR.split(card.answer(), maxsplit=1)[-1])
    return a if len(a) <= n else a[:n] + "…"


