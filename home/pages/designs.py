"""Optional home presentations; actions and collection access stay in existing layers."""
from __future__ import annotations

from .. import data
from .common import E, icon
from ...core.features import is_active


def _action(act: str, name: str, symbol: str, cls: str = "small") -> str:
    return f'<button class="{cls}" data-act="{act}">{icon(symbol)}<span>{E(name)}</span></button>'


def overview_heading(style: str, d: dict) -> str:
    if style == "dashboard":
        return (f'<section class="design-hero"><div><span class="design-kicker">מרכז הלימוד</span>'
                f'<h2>{d["due"]["total"]} ממתינות היום</h2><p>התקדמות, יעדים ותחזית במקום אחד</p></div>'
                + _action("study-all", "לימוד יומי", "play", "primary") + '</section>')
    if style == "workspace":
        return ('<nav class="design-work-actions" aria-label="פעולות מהירות">'
                + _action("library", "ספריית חפיסות", "folder")
                + _action("add", "שאלה חדשה", "plus")
                + _action("anki-browse", "דפדוף", "search")
                + (_action("exams", "מבחן ותרגול", "check") if is_active("exams") else "")
                + '</nav>')
    return ""


def _minutes(n_answers: int, per: float) -> str:
    m = round(n_answers * per / 60)
    return "פחות מדקה" if n_answers and m < 1 else (f"כ-{m} דקות" if m else "")


def focus_home() -> str:
    """(2.0.36) Focus: one main button, and only what helps to start – what waits, about how long it takes, where to
    begin, how far the daily goal is. Everything else is one quiet row below (and the full overview a click away)."""
    from ...core.config import cfg
    from .. import state

    col = data._col()
    tree = data.due_tree()
    due = data.due_totals(tree)
    done, _minutes_today = data.answers_today()
    goal = max(0, int(cfg("daily_goal") or 0))
    per = data.seconds_per_answer()
    left = due["total"]
    took = _minutes(left, per)
    first = next(iter(data.decks_due(tree, limit=1)), None)
    recent = next((i for i in (state.get("recent_decks", []) or []) if col.decks.name_if_exists(i)), None)
    progress = (f'<div class="focus-progress"><progress max="{goal}" value="{min(done, goal)}"></progress>'
                f'<span>{done} מתוך {goal} תשובות ביעד היומי</span></div>') if goal else f'<p>{done} תשובות היום</p>'
    begin = ""
    if left and first:
        begin = (f'<p class="focus-begin">אפשר להתחיל ב<button class="link" data-act="study-deck" data-id="{first["id"]}">'
                 f'{E(first["name"])}</button> · {first["new"] + first["learn"] + first["review"]} ממתינות שם</p>')
    elif recent:
        begin = (f'<p class="focus-begin">אין שאלות ממתינות. אפשר לחזור ל<button class="link" data-act="deck" '
                 f'data-id="{int(recent)}">{E(col.decks.name(recent))}</button></p>')
    actions = (_action("library", "חפיסות", "folder") + _action("add", "שאלה חדשה", "plus")
               + (_action("exams", "מבחן ותרגול", "check") if is_active("exams") else ""))
    label = "התחל לימוד יומי" if left else "אין ממתינות – לימוד יומי"
    return (f'<section class="page focus-home"><div class="focus-mark">{icon("play")}</div>'
            f'<div class="design-kicker">זמן ללמוד</div><h1>מה נלמד היום?</h1>'
            f'<p class="focus-count">{left} ממתינות היום · {due["new"]} חדשות{f" · {took}" if took else ""}</p>'
            + _action("study-all", label, "play", "primary focus-start")
            + begin + progress + f'<nav class="focus-actions" aria-label="פעולות נוספות">{actions}</nav>'
            + '<button class="link focus-details" data-act="dash" data-detail="1">סקירה מלאה ונתונים ←</button></section>')


def _bars(values: list[int], title: str, goal: int = 0, first: str = "", last: str = "", unit: str = "") -> str:
    """A small bar chart in SVG – the look's colours; the first value on the right (Hebrew reading order); a dashed
    line for the goal; each bar says its number on hover."""
    w, h, gap = 300, 96, 2
    n = max(1, len(values))
    top = max(values + [goal, 1])
    bw = (w - gap * (n - 1)) / n
    bars = []
    for i, v in enumerate(values):
        if not v:  # (an empty day draws nothing)
            continue
        x = w - (i + 1) * bw - i * gap
        bh = max(2, (h - 4) * v / top)
        bars.append(f'<rect x="{x:.1f}" y="{h - bh:.1f}" width="{bw:.1f}" height="{bh:.1f}" rx="2"><title>{v} {E(unit)}</title></rect>')
    line = ""
    if goal:
        y = h - (h - 4) * goal / top
        line = f'<line x1="0" x2="{w}" y1="{y:.1f}" y2="{y:.1f}" class="goal"><title>יעד: {goal}</title></line>'
    return (f'<figure class="dchart"><figcaption>{E(title)}</figcaption>'
            f'<svg viewBox="0 0 {w} {h}" preserveAspectRatio="none" role="img" aria-label="{E(title, quote=True)}">'
            f'{"".join(bars)}{line}</svg><div class="axis"><span>{E(first)}</span><span>{E(last)}</span></div></figure>')


def _kpi(value: str, label: str, sub: str = "", cls: str = "") -> str:
    return (f'<div class="kpi {cls}"><b>{value}</b><span>{E(label)}</span>'
            f'{f"<small>{E(sub)}</small>" if sub else ""}</div>')


def dashboard_home() -> str:
    """(2.0.36) The dashboard (start_view = dashboard): big numbers, the goal, a 14-day forecast, the last 30 days,
    retention, about how long today takes, and today's decks with their progress – actions a click away."""
    from .. import state
    from .common import _attrs

    d = data.dashboard()
    col = data._col()
    due, goal, done = d["due"], d["goal"], d["done"]
    per = data.seconds_per_answer()
    ret = data.retention()
    took = _minutes(due["total"], per) or "—"
    pct = min(100, round(100 * done / goal)) if goal else 0
    recent = next((i for i in (state.get("recent_decks", []) or []) if col.decks.name_if_exists(i)), None)
    resume = (f'<button class="small" data-act="study-deck" data-id="{int(recent)}">{icon("play")} '
              f'המשך ב{E(col.decks.name(recent).split("::")[-1])}</button>' if recent else "")
    kpis = (_kpi(str(due["total"]), "ממתינות היום", f'{due["new"]} חדשות · {due["review"]} חזרות', "due")
            + (_kpi(f'{done}<i>/{goal}</i>', "היעד היומי", f"{pct}%", "goal") if goal else _kpi(str(done), "תשובות היום"))
            + _kpi(str(d["streak"]), "ימי לימוד ברצף", "", "streak")
            + _kpi(str(d["minutes"]), "דקות היום", f"עוד {took}" if due["total"] else "", "time")
            + _kpi(f"{ret}%" if ret is not None else "—", "זכירה ב-30 יום", "תשובות נכונות בחזרות" if ret is not None else
                   "מעט מדי חזרות עדיין", "ret"))
    charts = (_bars(data.forecast_days(14), "תחזית – 14 הימים הבאים", first="היום", last="בעוד שבועיים", unit="חזרות")
              + _bars(data.answers_by_day(30), "30 הימים האחרונים", goal=goal, first="לפני חודש", last="היום", unit="תשובות"))
    done_by = data.done_today_by_deck()
    rows = []
    for x in d["decks_due"]:
        left = x["review"] + x["learn"] + x["new"]
        today = done_by.get(x["id"], 0)
        rows.append(f'<div class="drow"><button class="link" data-act="deck" {_attrs(id=x["id"])}>{E(x["name"])}</button>'
                    f'<progress value="{today}" max="{max(1, today + left)}" aria-label="התקדמות היום"></progress>'
                    f'<span class="cnt">{left}</span>'
                    f'<button class="mini" data-act="study-deck" {_attrs(id=x["id"])} aria-label="לימוד">{icon("play")}</button></div>')
    exams = "".join(f'<div class="dline">{E(x)}</div>' for x in d["exams"]) if d.get("exams") else ""
    return (f'<section class="page dboard"><div class="dhead"><div><h1>{E(d["greeting"])}</h1>'
            f'<span class="muted">{E(d["date"])} · {E(d["date_general"])}</span></div><span class="grow"></span>'
            f'{resume}<button class="primary" data-act="study-all">{icon("play")} לימוד יומי · {due["total"]}</button></div>'
            f'<div class="kpis">{kpis}</div><div class="dcharts">{charts}</div>'
            f'<div class="dcols"><section class="card"><h2>חפיסות היום</h2>'
            f'{"".join(rows) or "<p class=muted>אין כרגע שאלות ממתינות.</p>"}</section>'
            f'{f"<section class=card><h2>מבחנים</h2>{exams}</section>" if exams else ""}</div>'
            f'<button class="link focus-details" data-act="dash" data-detail="1">הסקירה הרגילה (לוח עברי, מפת חום) ←</button>'
            f'</section>')
