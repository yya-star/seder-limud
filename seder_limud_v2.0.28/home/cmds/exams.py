"""Exams and practice: choosing, the session, the summary, decks for exams only."""

from __future__ import annotations

import time
from typing import Any

from ...core import events, features
from ..bridge import command, mw, num, run, show
from .. import pages, state
from ..pages import exam as xp


def _ready() -> bool:
    if features.is_active("exams"):
        return True
    from aqt.utils import tooltip

    tooltip("המבחנים כבויים – אפשר להדליק אותם בהגדרות ← חלקי התוסף.", parent=mw())
    return False


def _place(c: dict) -> tuple[str, str] | None:
    """The place typed in the form (or given by the page), if the places part is on."""
    if not features.is_active("places"):
        return None
    from ...places import store

    if c.get("book"):
        return (c["book"], c.get("key") or "")
    text = (c.get("place") or "").strip()
    if text:
        hit = store.resolve(text)
        return (hit[0], hit[1] or "") if hit else ("", "?")
    return None


def _collect(c: dict) -> tuple[list[int], str]:
    from ...exams import pick

    by = c.get("by")  # the form sends only the field of its "על מה?" choice
    if by == "deck":
        c = {**c, "place": "", "book": "", "tag": ""}
    elif by == "place":
        c = {**c, "deck": 0, "tag": ""}
    elif by == "tag":
        c = {**c, "deck": 0, "place": "", "book": ""}
    place = _place(c)
    if place == ("", "?"):
        return [], "המקום לא זוהה"
    cids = pick.collect(num(c.get("deck")), c.get("source") or "all", (c.get("tag") or "").strip(), place,
                        one_per_note=bool(c.get("one", True)))
    label = ""
    if place:
        from ...places import store

        label = store.place_label(*place) if place[1] else store.library().books.get(place[0], {}).get("full", "")
    return cids, label


REMEMBER = ("by", "deck", "place", "book", "key", "tag", "source", "order", "count", "all", "one", "what")


def _last_key(kind: str) -> str:
    return "study_last" if kind == "study" else "exam_last"


def _remember(c: dict) -> None:
    """exam_remember: what was chosen in the form is kept for the next time (exams and custom study apart)."""
    from ...core.config import cfg

    if not cfg("exam_remember"):
        return
    kind = "study" if c.get("mode") == "study" else "exams"
    last = {k: c[k] for k in REMEMBER if k in c}
    if kind == "exams" and c.get("mode") in ("exam", "practice"):
        last["mode"] = c["mode"]
    state.put(_last_key(kind), last)


def _defaults(c: dict, kind: str = "exams") -> dict:
    """What the page opens on: what was asked; else a deck / place chosen in the trees since the page was last
    opened; else (exam_remember) what was chosen in the form last time; else the last choice in the trees."""
    from ...core.config import cfg

    seen = float(state.get(f"{kind}_seen_at", 0) or 0)
    state.put(f"{kind}_seen_at", time.time())
    if c.get("deck") or c.get("book") or c.get("source") == "missed":
        return c
    focus = state.get("focus") or {}
    last = state.get(_last_key(kind)) if cfg("exam_remember") else None
    out = dict(c)
    if last and float(focus.get("at", 0) or 0) <= seen:
        for k, v in last.items():
            out.setdefault(k, v)
        if out.get("by") == "place" and not features.is_active("places"):
            out["by"] = "deck"
        return out
    if focus.get("kind") == "place" and features.is_active("places"):
        out.update(book=focus.get("book", ""), key=focus.get("key", ""), by="place", place="")
    elif focus.get("kind") == "deck":
        out.update(deck=focus.get("id"), by="deck")
    if last:  # the other choices of last time (how many, order…) still apply
        for k in ("source", "order", "count", "all", "one", "what", "mode"):
            if k in last:
                out.setdefault(k, last[k])
    return out


def _setup_page(c: dict, mode: str, kind: str) -> None:
    c = _defaults(c, kind)
    if kind == "exams" and c.get("mode") in ("exam", "practice"):
        mode = c["mode"]
    show(xp.setup_page(num(c.get("deck")), mode, c.get("source") or "all", c.get("book") or "", c.get("key") or "",
                       c.get("by") or "", last=c), kind)
    run("SL2.examForm && SL2.examForm();")


@command("exams")
def exams(c: dict) -> None:
    if not _ready():
        return
    from ...exams import current

    s = current()
    if s is not None and s.state != "done" and not c.get("new"):
        exam_run(c)
        return
    _setup_page(c, "exam", "exams")  # (the mode: asked, or remembered – _setup_page)
    if c.get("focus") == "center":
        run("var x=document.getElementById('sl2-xcenter'); if(x) x.scrollIntoView();")


@command("study")
def study(c: dict) -> None:
    """לימוד מותאם אישית: its own page (the answers count in the schedule)."""
    if _ready():
        _setup_page(c, "study", "study")


@command("exam-count")
def exam_count(c: dict) -> None:
    cids, label = _collect(c)
    text = f"נמצאו {len(cids)} שאלות" if cids else ("לא נמצאו שאלות" if label != "המקום לא זוהה" else "המקום לא זוהה")
    run(pages.js_call("fill", "sl2-xavail", text))
    if features.is_active("places"):
        run(pages.js_call("fill", "sl2-xplace-res", ("✓ " + label) if label and label != "המקום לא זוהה" else ""))


def _title(c: dict, label: str) -> str:
    from ...core.decks import pretty

    if label:
        return label
    did = num(c.get("deck"))
    name = mw().col.decks.name_if_exists(did) if did else ""
    return pretty(name) if name else "כל החפיסות"


@command("exam-start")
def exam_start(c: dict) -> None:
    if not _ready():
        return
    from aqt.utils import tooltip

    from ...exams import pick, start

    cids, label = _collect(c)
    if not cids:
        tooltip("לא נמצאו שאלות לפי הבחירה.", parent=mw())
        return
    if c.get("from_form"):
        _remember(c)
    count = 0 if c.get("all") else max(1, num(c.get("count")) or 20)
    if c.get("mode") == "study":
        _custom_study(c, cids, label, count)
        return
    cids = pick.choose(cids, count, c.get("order") or "random")
    start(cids, _title(c, label), c.get("mode") or "exam")
    _show_run()


def _custom_study(c: dict, cids: list[int], label: str, count: int) -> None:
    """Anki's own study on the chosen questions: a filtered deck with rescheduling on, so the
    answers count in the schedule like any other review."""
    from aqt.utils import tooltip

    from .. import actions
    from ..pages.exam import STUDY_WHAT

    extra = dict((k, x) for k, _t, x in STUDY_WHAT).get(c.get("what") or "due", "is:due")
    col = mw().col
    search = "cid:" + ",".join(map(str, cids)) + (f" {extra}" if extra else "")
    found = len(col.find_cards(search + " -is:suspended -is:buried"))
    if not found:
        tooltip("אין מה ללמוד לפי הבחירה (למשל: אין היום חזרות בשאלות האלה). אפשר לבחור \"גם מה שעוד לא הגיע זמנו\".",
                parent=mw(), period=5000)
        return
    name = ("לימוד מותאם – " + _title(c, label))[:80]
    actions._filtered(name, [(search, count or found)], actions.study_deck, exclude_exams=False,
                      random_order=(c.get("order") or "random") == "random")


@command("quick-practice")
def quick_practice(c: dict) -> None:
    """Practice on a deck right away (random questions, as many as the setting says) – no form."""
    from ...core.config import cfg

    exam_start({"deck": c.get("id") or c.get("deck"), "source": "all", "by": "deck", "order": "random", "one": True,
                "mode": "practice", "count": num(cfg("practice_default_count")) or 20})


@command("exam-cids")
def exam_cids(c: dict) -> None:
    """An exam / practice on given questions (from Anki's browser: the selected ones)."""
    if not _ready():
        return
    from ...exams import pick, start

    cids = [num(x) for x in (c.get("cids") or []) if num(x)]
    if not cids:
        return
    mode = c.get("mode") if c.get("mode") in ("exam", "practice") else "exam"
    start(pick.choose(cids, 0, "random"), f"{len(cids)} שאלות מהדפדפן", mode)
    _show_run()


@command("exam-start-deck")
def exam_start_deck(c: dict) -> None:
    exam_start({"deck": c.get("id"), "source": "all", "all": True, "order": "random", "one": True, "mode": "exam"})


def _show_run() -> None:
    page, body, css = xp.run_page()
    show(page, "exam-run")
    state.put("view", {"a": "exam-run"})
    if body:
        run(pages.js_call("examCard", body, css))


@command("exam-run")
def exam_run(c: dict) -> None:
    _show_run()


@command("exam-answer")
def exam_answer(c: dict) -> None:
    from ...exams import current

    s = current()
    if s:
        s.show_answer()
        _show_run()


@command("exam-grade")
def exam_grade(c: dict) -> None:
    from ...exams import current

    s = current()
    if not s or s.state != "answer":
        return
    try:
        score = float(c.get("score", 0))
    except (TypeError, ValueError):
        score = 0.0
    s.grade(score if score in (0.0, 0.5, 1.0) else 0.0)
    s.next()
    _after_step(s)


@command("exam-mc")
def exam_mc(c: dict) -> None:
    from ...exams import RUN, content, current

    s = current()
    if not s or s.state != "question" or RUN["cid"] != s.current:
        return
    k = num(c.get("k"))
    opts = dict(RUN["opts"])
    if k not in opts:
        return
    RUN["chosen"] = k
    s.mc[s.current] = (content.plain(opts[k]) if k else "", content.plain(opts.get(0, "")))
    s.grade(1.0 if k == 0 else 0.0)
    _show_run()


@command("exam-next")
def exam_next(c: dict) -> None:
    from ...exams import current

    s = current()
    if s:
        s.next()
        _after_step(s)


def _after_step(s: Any) -> None:
    if s.state == "done":
        _finished(s)
    _show_run()


def _finished(s: Any) -> None:
    from ...exams import history

    history.add(s.summary(), s.title)


@command("exam-finish")
def exam_finish(c: dict) -> None:
    from ...exams import current

    s = current()
    if s and s.state != "done":
        s.finish()
        _finished(s)
    _show_run()


@command("exam-again")
def exam_again(c: dict) -> None:
    from ...exams import current, pick, start

    s = current()
    if not s:
        return
    missed = s.missed()
    if not missed:
        return
    mode = c.get("mode") or "exam"
    start(pick.choose(missed, 0, "random"), ("מבחן חוזר – " if mode == "exam" else "תרגול – ") + s.title, mode)
    _show_run()


@command("exam-tag")
def exam_tag(c: dict) -> None:
    from aqt.operations.tag import add_tags_to_notes
    from aqt.utils import tooltip

    from ...core.config import cfg
    from ...exams import current

    s = current()
    if not s or not s.missed():
        return
    col = mw().col
    nids = list({col.get_card(cid).nid for cid in s.missed()})
    tag = (cfg("exam_missed_tag") or "מבחן::לחזרה").replace(" ", "_")
    add_tags_to_notes(parent=mw(), note_ids=nids, space_separated_tags=tag).run_in_background()
    tooltip(f"נוספה התגית {tag} ל-{len(nids)} שאלות", parent=mw())
    run("var b=document.getElementById('sl2-xtagbtn'); if(b){b.disabled=true; b.textContent='נוספה תגית ✓';}")


# ---------------------------------------------------------------- decks for exams only


@command("exam-deck-new")
def exam_deck_new(c: dict) -> None:
    from aqt.utils import getOnlyText

    from ...exams import center

    name = getOnlyText("שם חפיסת המבחן:", parent=mw(), title="חפיסת מבחן חדשה").strip()
    if name:
        center.new_deck(name)
        events.emit("decks_changed")
        exams({"new": True, "focus": "center"})


@command("exam-move-in")
def exam_move_in(c: dict) -> None:
    from aqt.utils import tooltip

    from ...exams import center

    did = num(c.get("id"))
    if not did:
        return
    new = center.move_in(did)
    tooltip(f"הועברה ל{new.replace('::', ' › ')} – לא תופיע בלימוד היומי (אפשר לבטל: עריכה ← בטל)", parent=mw())
    exams({"new": True, "focus": "center"})
    run(pages.js_call("fill", "sl2-decks", pages.deck_tree_html()))


@command("exam-move-out")
def exam_move_out(c: dict) -> None:
    from aqt.utils import tooltip

    from ...exams import center

    new = center.move_out(num(c.get("id")))
    tooltip(f"החפיסה חזרה ללימוד: {new.replace('::', ' › ')}", parent=mw())
    exams({"new": True, "focus": "center"})
    run(pages.js_call("fill", "sl2-decks", pages.deck_tree_html()))
