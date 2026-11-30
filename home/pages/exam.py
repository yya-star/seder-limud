"""Exams and practice: choosing the questions, the session itself, the summary,
and the decks kept for exams only."""

from __future__ import annotations

import time
from typing import Any

from .common import E, _attrs, icon
from ...core.qt import mw as _mw


def _clock(seconds: float) -> str:
    """12:05 / 1:02:30"""
    s = max(0, int(seconds))
    h, rest = divmod(s, 3600)
    m, sec = divmod(rest, 60)
    return f"{h}:{m:02d}:{sec:02d}" if h else f"{m}:{sec:02d}"


# ---------------------------------------------------------------- choosing

# custom study ("לימוד מותאם"): what to take from the chosen questions – (key, label, extra search)
STUDY_WHAT = [
    ("due", "מה שמגיע היום", "is:due"),
    ("ahead", "גם מה שעוד לא הגיע זמנו (לימוד מראש)", "-is:new"),
    ("new", "רק שאלות חדשות", "is:new"),
    ("forgot", "מה ששכחתי בשבוע האחרון", "rated:7:1"),
    ("all", "הכול – חדשות וחזרות", ""),
]


def setup_page(did: int = 0, mode: str = "exam", source: str = "all", book: str = "", key: str = "",
               by: str = "", last: dict | None = None) -> str:
    """Choosing the questions. mode exam / practice (the "מבחן ותרגול" page) or study (its own
    "לימוד מותאם" page). One "על מה?" choice – a deck, a place in the books or a tag – and only its
    field shows; the rest is under "עוד אפשרויות"."""
    from ...core import features
    from ...core.config import cfg
    from ...exams import center, history, pick

    col = _mw().col
    study = mode == "study"
    places_on = features.is_active("places")
    last = last or {}  # what was chosen last time (exam_remember): tag, how many, order…
    by = by or ("place" if (book or last.get("place")) and places_on else "deck")
    decks = '<option value="0">כל החפיסות</option>' + "".join(
        f'<option value="{d.id}" {"selected" if d.id == did else ""}>{E(d.name.replace("::", " › "))}</option>'
        for d in sorted(col.decks.all_names_and_ids(include_filtered=False), key=lambda d: d.name))
    sources = "".join(f'<option value="{k}" {"selected" if k == source else ""}>{E(lab)}</option>'
                      for k, lab, _x in pick.SOURCES)
    orders = "".join(f'<option value="{k}" {"selected" if k == last.get("order") else ""}>{E(lab)}</option>'
                     for k, lab in pick.ORDERS)
    tags = "".join(f'<option value="{E(t, quote=True)}">'
                   for t in sorted(t for t in col.tags.all() if not t.startswith("מקום::"))[:2000])
    label = ""
    if book and places_on:
        from ...places import store

        label = store.place_label(book, key) if key else store.library().books.get(book, {}).get("full", book)
    elif last.get("place") and places_on:
        label = str(last["place"])  # a place typed last time
    kinds = [("deck", "חפיסה")] + ([("place", "מקום בספר")] if places_on else []) + [("tag", "תגית")]
    seg_by = "".join(f'<button class="{"on" if by == k else ""}" data-act="exam-by" {_attrs(by=k)}>{t}</button>'
                     for k, t in kinds)
    fields = (f'<label class="pill byfield" data-by="deck">חפיסה <select data-x="deck">{decks}</select></label>'
              + (f'<label class="pill byfield wide" data-by="place">{icon("place")} <input data-x="place" id="sl2-xplace" '
                 f'value="{E(label, quote=True)}" placeholder="מקום או טווח: יו״ד פ״ז–צ״ב, משנה ברכות א">'
                 f'<span id="sl2-xplace-res" class="ok"></span></label>' if places_on else "")
              + f'<label class="pill byfield" data-by="tag">תגית <input data-x="tag" list="sl2-xtags" placeholder="שם התגית" '
                f'value="{E(str(last.get("tag") or ""), quote=True)}">'
                f'<datalist id="sl2-xtags">{tags}</datalist></label>')
    def _num(v: object, default: int) -> int:
        try:
            return max(1, int(v))  # type: ignore[call-overload]
        except (TypeError, ValueError):
            return default

    if study:
        whats = "".join(f'<option value="{k}" {"selected" if k == last.get("what") else ""}>{E(t)}</option>'
                        for k, t, _s in STUDY_WHAT)
        how = f'<label class="pill">מה ללמוד <select data-x="what">{whats}</select></label>'
        head = ('<h1>לימוד מותאם אישית</h1>', "לימוד רגיל של אנקי על מה שבחרתם – והתשובות נספרות בלוח החזרות.")
    else:
        count = _num(last.get("count"), int(cfg("exam_default_count") or 20))
        how = (f'<label class="pill">כמה שאלות <input data-x="count" type="number" min="1" value="{count}"></label>'
               f'<label class="check"><input type="checkbox" data-x="all" {"checked" if last.get("all") else ""}> כולן</label>')
        seg = "".join(f'<button class="{"on" if mode == m else ""}" data-act="exam-mode" {_attrs(mode=m)}>{t}</button>'
                      for m, t in (("exam", "מבחן"), ("practice", "תרגול")))
        head = (f'<h1>מבחן ותרגול</h1><span class="grow"></span><div class="seg">{seg}</div>',
                {"exam": "כל שאלה פעם אחת. מסמנים ידעתי / חצי / לא ידעתי, ובסוף מקבלים ציון. לא משנה את לוח החזרות.",
                 "practice": "שאלה שלא ידעת חוזרת שוב בהמשך, עד שכל השאלות ידועות. לא משנה את לוח החזרות."}[mode])
    study_count = (f'<label class="pill">כמה לכל היותר <input data-x="count" type="number" min="1" '
                   f'value="{_num(last.get("count"), 100)}"></label>') if study else ""
    more = (f'<details class="more"><summary>עוד אפשרויות</summary><div class="pills">'
            f'<label class="pill">אילו שאלות <select data-x="source">{sources}</select></label>'
            f'{"" if study else f"<label class=pill>סדר <select data-x=order>{orders}</select></label>"}'
            f'<label class="check"><input type="checkbox" data-x="one" {"" if last.get("one") is False else "checked"}>'
            f' שאלה אחת לכל רשומה</label>'
            f'{study_count}'
            f'</div></details>')
    form = f"""
 <div class="card exform">
  <div class="byrow"><span class="lbl">על מה?</span><div class="seg">{seg_by}</div>{fields}</div>
  <div class="pills">{how}</div>
  {more}
  <div class="actions"><span id="sl2-xavail" class="muted">…</span><span class="grow"></span>
   <button class="primary" data-act="exam-start">{icon("play")} התחלה</button></div>
 </div>"""
    extra = ""
    if not study:
        rows = "".join(
            f'<div class="exdeck"><span class="nm">{icon("deck")} {E(name.replace("::", " › "))}</span>'
            f'<span class="muted">{n} שאלות</span><span class="grow"></span>'
            f'<button class="small" data-act="exam-start-deck" {_attrs(id=d)}>מבחן</button>'
            f'<button class="small" data-act="exam-move-out" {_attrs(id=d)}>החזרה ללימוד</button></div>'
            for d, name, n in center.exam_decks())
        movable = "".join(f'<option value="{d.id}">{E(d.name.replace("::", " › "))}</option>'
                          for d in sorted(col.decks.all_names_and_ids(include_filtered=False), key=lambda d: d.name)
                          if not center.is_exam(d.name) and d.name != "Default" and d.id != 1)
        hist = "".join(
            f'<tr><td>{E(history.when(h.get("date", "")))}</td><td>{E(h.get("deck", ""))}</td>'
            f'<td class="sc">{float(h.get("score", 0)):.0f}%</td><td class="muted">{int(h.get("total", 0))} שאלות</td></tr>'
            for h in history.recent(8))
        extra = f"""
 <section class="card" id="sl2-xcenter">
  <div class="card-head"><h2>חפיסות למבחנים בלבד</h2>
   <button class="small" data-act="exam-deck-new">{icon("plus")} חפיסת מבחן</button></div>
  <p class="muted small-text">חפיסות שנמצאות תחת "{E(center.root_name())}" לא נכנסות ללימוד היומי (גם לא בטלפון) – רק למבחנים.</p>
  {rows or '<p class="muted">אין עדיין חפיסות כאלה.</p>'}
  <div class="actions"><label class="pill">להעביר לכאן את <select id="sl2-xmove">{movable}</select></label>
   <button class="small" data-act="exam-move-in">העברה</button></div>
 </section>
 {f'<section class="card"><h2>מבחנים אחרונים</h2><table class="exhist">{hist}</table></section>' if hist else ''}"""
    return f"""
<div class="page exampage{" studypage" if study else ""}" id="sl2-exam" {_attrs(mode=mode, book=book, key=key, by=by)}>
 <div class="titlerow">{head[0]}</div>
 <p class="muted" id="sl2-xexplain">{E(head[1])}</p>{form}{extra}
</div>"""


# ---------------------------------------------------------------- the session


def _progress(s: Any) -> str:
    done, total = s.progress()
    pct = round(100 * done / max(1, total))
    word = "ידועות" if s.practice else "נענו"
    return (f'<span class="chip-mode">{"תרגול" if s.practice else "מבחן"}</span>'
            f'<span class="exbar"><i style="width:{pct}%"></i></span><span class="muted">{word} {done} מתוך {total}</span>')


def run_page() -> tuple[str, str, str]:
    """(page HTML, the card's HTML, the card's CSS) – the card goes into its own box
    (a shadow root), so its styles can't spill onto the page."""
    from ...exams import RUN, content

    s = RUN["session"]
    if s is None:
        return setup_page(), "", ""
    if s.state == "done":
        return summary_page(), "", ""
    cid = s.current if s.state != "graded" else RUN["cid"]
    card = _mw().col.get_card(cid)
    mc = content.is_mc(card)
    if mc and RUN["cid"] != cid:
        q, opts = content.mc_options(card)
        RUN.update(cid=cid, opts=opts, chosen=None, q=q)
    elif not mc:
        RUN.update(cid=cid, opts=[], chosen=None)
    if mc:
        body, css = _mc_html(card), _mc_css()
    else:
        inner = content.answer(card) if s.state in ("answer", "graded") else content.question(card)
        body, css = f'<div class="card card{card.ord + 1}">{inner}</div>', content.css(card)
    keys = ""
    if s.state == "question" and not mc:
        keys = '<button class="primary wide" data-act="exam-answer" data-key=" ">הצגת התשובה <span class="sub">רווח</span></button>'
    elif s.state == "question" and mc:
        keys = '<p class="muted center">בחרו תשובה (אפשר גם במקשים 1–5)</p>'
    elif s.state == "answer":
        from ...core.config import cfg as _cfg

        arr = {"1": " · →", "2": " · ↓", "3": " · ←"} if _cfg("exam_arrow_keys") else {"1": "", "2": "", "3": ""}
        keys = ('<div class="grades">'
                f'<button class="g0" data-act="exam-grade" data-score="0" data-key="1">לא ידעתי <span class="k">1{arr["1"]}</span></button>'
                f'<button class="g5" data-act="exam-grade" data-score="0.5" data-key="2">חצי <span class="k">2{arr["2"]}</span></button>'
                f'<button class="g1" data-act="exam-grade" data-score="1" data-key="3">ידעתי <span class="k">3{arr["3"]}</span></button>'
                '</div>')
    elif s.state == "graded":
        keys = '<button class="primary wide" data-act="exam-next" data-key=" ">הבאה <span class="sub">רווח</span></button>'
    from ...core.config import cfg

    timer = (f'<span class="timer" title="הזמן מתחילת המבחן" {_attrs(start=int(s.started * 1000))}>'
             f'{_clock(time.time() - s.started)}</span>' if cfg("exam_timer") else "")
    done, total = s.progress()
    paper = " paperstyle" if cfg("exam_paper_style") else ""
    num = f'data-num="{"שאלה" if not s.practice else "תרגול"} {min(total, done + 1)} מתוך {total}"' if paper else ""
    arrows = "1" if cfg("exam_arrow_keys") else "0"
    page = f"""
<div class="page exrun{paper}" {_attrs(state=s.state, arrows=arrows)}>
 <div class="exhead"><b>{E(s.title)}</b>{_progress(s)}<span class="grow"></span>{timer}
  <button class="small" data-act="exam-finish">סיום</button></div>
 <article class="paper excard" id="sl2-excard" {num}></article>
 <div class="exkeys">{keys}</div>
</div>"""
    return page, body, css


def _mc_html(card: Any) -> str:
    from ...exams import RUN, content

    letters = "אבגדה"
    chosen = RUN["chosen"]
    out = []
    for pos, (k, h) in enumerate(RUN["opts"]):
        cls = "sl-opt"
        mark = ""
        if chosen is not None:
            if k == 0:
                cls += " sl-correct"
                mark = '<span class="sl-mark ok">✔</span>'
            elif k == chosen:
                cls += " sl-wrong"
                mark = '<span class="sl-mark bad">✘</span>'
            else:
                cls += " sl-dim"
        out.append(f'<div class="{cls}" data-opt="{k}" data-key="{pos + 1}"><span class="sl-letter">{letters[pos]}</span>'
                   f'<span class="sl-txt">{h}</span>{mark}</div>')
    result = ""
    if chosen is not None:
        result = ('<div class="sl-result ok"><div class="sl-r1">✔ תשובה נכונה</div></div>' if chosen == 0 else
                  '<div class="sl-result bad"><div class="sl-r1">✘ תשובה שגויה</div></div>')
    extra = content.mc_extra(card) if chosen is not None else ""
    return (f'<div class="card"><div class="sl-mc"><div class="sl-q">{RUN.get("q", "")}</div>{result}'
            f'<div class="sl-opts">{"".join(out)}</div>{extra}</div></div>')


def _mc_css() -> str:
    from ...questions.notetypes import CSS

    return CSS


# ---------------------------------------------------------------- the summary


def summary_page() -> str:
    from ...exams import RUN, content

    from ...core.config import cfg

    s = RUN["session"]
    sm = s.summary()
    if cfg("exam_timer"):  # the exact time instead of whole minutes
        sm["minutes"] = "זמן " + _clock((s.ended or time.time()) - s.started)
        unit = ""
    else:
        unit = " דקות"
    col = _mw().col

    def q_line(cid: int, tag: str) -> str:
        try:
            card = col.get_card(cid)
        except Exception:
            return ""
        hint = ""
        if cid in s.mc:
            chosen, correct = s.mc[cid]
            hint = (f'<div class="hint"><b class="bad">בחרת:</b> {E(chosen)}</div>' if chosen else "") + \
                   f'<div class="hint"><b class="good">התשובה הנכונה:</b> {E(correct)}</div>'
        else:
            a = content.short_answer(card)
            hint = f'<div class="hint"><b class="good">תשובה:</b> {E(a)}</div>' if a else ""
        return (f'<li><span class="tag">{tag}</span><div><button class="link" data-act="card" {_attrs(id=cid)}>'
                f'{E(content.short_question(card))}</button>{hint}</div></li>')

    if not sm["total"]:
        body = '<p class="muted">לא נענו שאלות.</p>'
        buttons = ""
    elif sm["mode"] == "exam":
        pct = sm["score"]
        items = "".join(q_line(c, "½" if sc == 0.5 else "✘") for c, sc in sm["results"] if sc < 1)
        body = f"""
  <div class="exscore"><div class="ring big" style="--p:{pct * 3.6:.0f}deg"><i>{pct:.0f}%</i></div>
   <div><div class="exlabel">{E(sm["label"])}</div>
    <div class="pills"><span class="pill good">✔ ידעתי: {sm["knew"]}</span><span class="pill half">½ חצי: {sm["half"]}</span>
     <span class="pill bad">✘ לא ידעתי: {sm["bad"]}</span></div>
    <div class="muted">{sm["total"]} שאלות · {sm["minutes"]}{unit}</div></div></div>
  {f'<h2>שאלות לחזרה</h2><ul class="exmissed">{items}</ul>' if items else ''}"""
        buttons = ("" if not sm["missed"] else
                   '<button class="primary" data-act="exam-again" data-mode="exam">מבחן חוזר על מה שטעיתי</button>'
                   '<button class="ghost" data-act="exam-again" data-mode="practice">תרגול על מה שטעיתי</button>'
                   '<button class="ghost" data-act="exam-tag" id="sl2-xtagbtn">תגית "לחזרה" לטעויות</button>')
    else:
        pct = sm["pct"]
        items = "".join(q_line(c, f"×{n}") for c, n in sm["hard"][:15])
        done = "כל השאלות ידועות – ישר כוח!" if sm["all_known"] else "התרגול הופסק באמצע"
        body = f"""
  <div class="exscore"><div class="ring big" style="--p:{pct * 3.6:.0f}deg"><i>{pct}%</i></div>
   <div><div class="exlabel">{done}</div>
    <div class="pills"><span class="pill good">✔ ידעתי מיד: {sm["first"]}</span><span class="pill half">↻ נדרשה חזרה: {sm["again"]}</span></div>
    <div class="muted">{sm["total"]} שאלות · {sm["minutes"]}{unit}</div></div></div>
  {f'<h2>השאלות שדרשו הכי הרבה חזרות</h2><ul class="exmissed">{items}</ul>' if items else ''}"""
        buttons = ("" if not sm["missed"] else
                   '<button class="primary" data-act="exam-again" data-mode="practice">עוד תרגול על מה שלא ידעתי מיד</button>')
    return f"""
<div class="page exsum">
 <div class="titlerow"><h1>{"סיכום המבחן" if s.mode == "exam" else "סיכום התרגול"}</h1><span class="grow"></span>
  <span class="muted">{E(s.title)}</span></div>
 <section class="card">{body}</section>
 <div class="actions">{buttons}<span class="grow"></span>
  <button class="ghost" data-act="exams">מבחן חדש</button><button class="ghost" data-act="dash">לדף הבית</button></div>
</div>"""
