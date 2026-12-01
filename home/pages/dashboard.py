"""The overview: goal, waiting, streak, minutes, the Hebrew calendar or heatmap, today's decks, exams."""

from __future__ import annotations

from .. import data
from .common import E, _attrs, _stat, icon


def dashboard(force_overview: bool = False) -> str:
    from ...core.config import cfg
    from .layouts import daily, library

    style = cfg("home_style")
    if not force_overview:
        # the start screen: only start_view (2.0.34 – the look of the parts, home_style, no longer picks a screen)
        start = cfg("start_view")
        if start == "studio":  # (29-Astra) the study center
            from .studio import dashboard as studio

            return studio()
        if start == "daily":
            return daily()
        if start == "library":
            return library()
        if start == "dashboard":  # (2.0.36) big numbers, charts, goals – "לוח בקרה"
            from .designs import dashboard_home

            return dashboard_home()
        if start == "table":  # (2.0.35) the deck table – "שולחן עבודה"
            from .layouts import deck_table

            return deck_table()
        if start == "focus":
            from .designs import focus_home

            return focus_home()
    d = data.dashboard()
    goal = d["goal"]
    pct = min(100, round(100 * d["done"] / goal)) if goal else 0
    ring = (f'<div class="stat goal"><div class="ring" style="--p:{pct}"><i>{pct}%</i></div>'
            f'<div><b>{d["done"]} / {goal}</b><span>יעד יומי</span></div></div>') if goal else \
        _stat(d["done"], "תשובות היום")
    due = d["due"]
    decks = "".join(
        f'<div class="line"><button class="link" data-act="deck" {_attrs(id=x["id"])}>{E(x["name"])}</button>'
        f'<span class="cnt due">{x["review"] + x["learn"] or ""}</span><span class="cnt new">{x["new"] or ""}</span>'
        f'<button class="small" data-act="study-deck" {_attrs(id=x["id"])}>{icon("play")} לימוד</button></div>'
        for x in d["decks_due"]) or '<p class="muted">אין מה ללמוד היום. ישר כוח!</p>'
    exams = "".join(f'<div class="note">{E(x)}</div>' for x in d["exams"])
    from ...core.config import cfg

    forecast = (_stat(d["tomorrow"], "חזרות מחר", "soft") + _stat(d["week"], "חזרות השבוע", "soft")
                if cfg("show_forecast") else "")
    activity = heatmap_html() if cfg("dash_activity_view") == "heatmap" else month_html(0)
    other = "לוח עברי" if cfg("dash_activity_view") == "heatmap" else "מפת חום"
    from .designs import overview_heading
    heading = overview_heading(style, d)
    return f"""
<div class="page dash">
 {heading}
 <div class="hello"><h1>{E(d["greeting"])}</h1><span>{E(d["date"])} · {E(d["date_general"])}</span></div>
 <div class="stats">{ring}{_stat(due["total"], "ממתינות להיום", "green")}{forecast}{_stat(d["streak"], "ימי לימוד ברצף", "gold")}{_stat(d["minutes"], "דקות לימוד היום")}</div>
 <div class="cols">
  <section class="card wide"><div class="card-head"><h2>לוח הלימוד</h2>
   <button class="link" data-act="studied">מה למדתי היום</button>
   <button class="small" data-act="activity-view">{other}</button></div>
   <div id="sl2-activity">{activity}</div></section>
  <section class="card"><div class="card-head"><h2>ממתינות היום</h2></div>{decks}{exams}</section>
 </div>
</div>"""


def month_html(offset: int) -> str:
    m = data.month(offset)
    heads = "".join(f"<span class='wd'>{x}</span>" for x in "אבגדהוש")
    cells = "<span></span>" * m["lead"]
    for c in m["cells"]:
        cls = ["day"]
        tip = []
        if c["today"]:
            cls.append("today")
        if c["off"]:
            cls.append("off")
            tip.append(c["off"])
        if c["done"]:
            cls.append("done" if c["done"] < 30 else "done2")
            tip.append(f"נלמדו {c['done']}")
        elif c["planned"]:
            cls.append("plan")
            tip.append(f"מתוכננות {c['planned']}")
        n = c["done"] or c["planned"] or ""
        cells += (f'<button class="{" ".join(cls)}" data-act="studied" {_attrs(date=c["date"])} '
                  f'title="{E(" · ".join(tip), quote=True)}">{E(c["day"])}<small>{n}</small></button>')
    return f"""
<div class="month"><div class="mhead">
 <button class="small" data-act="month" {_attrs(offset=m["offset"] - 1)} aria-label="החודש הקודם">›</button>
 <b>{E(m["title"])}</b>
 <button class="small" data-act="month" {_attrs(offset=m["offset"] + 1)} aria-label="החודש הבא">‹</button></div>
 <div class="grid">{heads}{cells}</div>
 <p class="legend"><i class="k done"></i> נלמד <i class="k plan"></i> מתוכנן <i class="k off"></i> יום חופש</p></div>"""


def heatmap_html() -> str:
    h = data.heatmap()
    cells = "".join(
        f'<i class="{"f" if c.get("future") else "h"}{c["level"]}" '
        f'title="{E(c["date"])}: {c["n"]}{" מתוכננות" if c.get("future") else ""}"></i>' for c in h["cells"])
    ahead = " · <i class='k f3'></i> מתוכנן לארבעת השבועות הבאים" if h.get("ahead") else ""
    return f'<div class="heat">{cells}</div><p class="legend">חצי שנה אחורה · כל ריבוע הוא יום{ahead}</p>'

