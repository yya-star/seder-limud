"""What the home screen shows, read from the collection (no HTML here).

Every function returns plain dicts and lists, so the pages (pages.py) only lay
them out, and the tests can check the numbers directly.
"""

from __future__ import annotations

import datetime as dt
from typing import Any

from ..core.config import cfg
from ..core.day import cutoff, reviews_by_day, today
from ..core.decks import pretty
from ..core.text import plain


def _col() -> Any:
    from aqt import mw

    return mw.col


# A card sitting in a filtered deck ("לימוד יומי", "מקום – …") still belongs to its own deck, and its
# own due date is kept in odue: every count by deck or by day reads these (not did / due alone).
HOME_DID = "(case when c.odid != 0 then c.odid else c.did end)"
REAL_DUE = "(case when c.odid != 0 then c.odue else c.due end)"


def exam_root() -> str:
    return (cfg("exam_root") or "מבחנים בלבד").strip()


def is_exam_deck(name: str) -> bool:
    root = exam_root()
    return bool(root) and (name == root or name.startswith(root + "::"))


# ---------------------------------------------------------------- today


def answers_today() -> tuple[int, int]:
    """(answers given today, minutes spent) – manual reschedules don't count."""
    cut = cutoff()
    row = _col().db.first("select count(), coalesce(sum(time), 0) from revlog where id >= ? and ease > 0",
                          (cut - 86400) * 1000)
    return int(row[0] or 0), int(round((row[1] or 0) / 60000))


def streak() -> int:
    """Days in a row with answers, ending today (or yesterday, if nothing yet today)."""
    t = today()
    days = reviews_by_day(t - dt.timedelta(days=400), t)
    d = t if days.get(t) else t - dt.timedelta(days=1)
    n = 0
    while days.get(d):
        n += 1
        d -= dt.timedelta(days=1)
    return n


def due_tree() -> Any:
    return _col().sched.deck_due_tree()


def due_totals(tree: Any) -> dict[str, int]:
    """What is waiting today in all the study decks (exam-only decks left out)."""
    out = {"new": 0, "learn": 0, "review": 0}
    for ch in tree.children:
        if is_exam_deck(ch.name):
            continue
        out["new"] += ch.new_count
        out["learn"] += ch.learn_count
        out["review"] += ch.review_count
    out["total"] = out["new"] + out["learn"] + out["review"]
    return out


def dashboard() -> dict:
    from ..core import hebcal as H

    tree = due_tree()
    done, minutes = answers_today()
    goal = int(cfg("daily_goal") or 0)
    t = today()
    hour = dt.datetime.now().hour
    greeting = ("בוקר טוב" if 5 <= hour < 12 else "צהריים טובים" if hour < 17 else "ערב טוב" if hour < 22
                else "לילה טוב")
    tomorrow, week = forecast() if cfg("show_forecast") else (0, 0)
    return {
        "greeting": greeting,
        "date": H.hebrew_text(t, weekday=True),
        "date_general": f"{t:%d/%m/%Y}",
        "done": done,
        "minutes": minutes,
        "goal": goal,
        "streak": streak(),
        "due": due_totals(tree),
        "decks_due": decks_due(tree),
        "exams": exam_lines(),
        "tomorrow": tomorrow,
        "week": week,
    }


def forecast_days(days: int = 14) -> list[int]:
    """(2.0.36, the dashboard) Reviews due on each of the next `days` days, today first (overdue counts today) –
    study decks only, a filtered card in its own deck, by its own due date."""
    col = _col()
    today_n = col.sched.today
    skip = _exam_deck_ids()
    where = f"{HOME_DID} not in ({','.join(map(str, skip))})" if skip else "1"
    rows = col.db.all(f"select {REAL_DUE} - ?, count() from cards c where c.queue in (2, 3) and {where} "
                      f"and {REAL_DUE} <= ? group by {REAL_DUE}", today_n, today_n + days - 1)
    out = [0] * days
    for off, n in rows:
        out[max(0, int(off))] += int(n)
    return out


def answers_by_day(days: int = 30) -> list[int]:
    """Answers on each of the last `days` days, the oldest first (today last)."""
    t = today()
    by_day = reviews_by_day(t - dt.timedelta(days=days - 1), t)
    return [int(by_day.get(t - dt.timedelta(days=days - 1 - i), 0)) for i in range(days)]


def retention(days: int = 30) -> int | None:
    """Of the review answers in the last `days` days, the % remembered (not "שוב") – None with too few answers."""
    cut = (cutoff() - days * 86400) * 1000
    n, ok = _col().db.first("select count(), sum(case when ease > 1 then 1 else 0 end) from revlog "
                            "where id >= ? and type = 1 and ease > 0", cut) or (0, 0)
    return round(100 * (ok or 0) / n) if n and n >= 10 else None


def seconds_per_answer(days: int = 30) -> float:
    """The average time an answer took in the last `days` days (8 seconds if there's nothing yet)."""
    cut = (cutoff() - days * 86400) * 1000
    avg = _col().db.scalar("select avg(min(time, 60000)) from revlog where id >= ? and ease > 0", cut)
    return round((avg or 8000) / 1000, 1)


def _deck_ids(did: int) -> list[int]:
    try:
        return [int(x) for x in _col().decks.deck_and_child_ids(did)]
    except Exception:
        return [did]


def _exam_deck_ids() -> list[int]:
    return [d.id for d in _col().decks.all_names_and_ids(include_filtered=False) if is_exam_deck(d.name)]


def forecast(did: int = 0) -> tuple[int, int]:
    """(reviews due tomorrow, reviews due in the next 7 days, from tomorrow) – of a deck and its
    sub-decks, or of every study deck (exam-only decks left out). Cards in a filtered deck count
    in their own deck, by their own due date."""
    col = _col()
    today_n = col.sched.today
    if did:
        where = f"{HOME_DID} in ({','.join(map(str, _deck_ids(did)))})"
    else:
        skip = _exam_deck_ids()
        where = f"{HOME_DID} not in ({','.join(map(str, skip))})" if skip else "1"
    rows = col.db.all(
        f"select {REAL_DUE} - ?, count() from cards c where c.queue in (2, 3) and {where} "
        f"and {REAL_DUE} between ? and ? group by {REAL_DUE}", today_n, today_n + 1, today_n + 7)
    by_day = {int(off): int(n) for off, n in rows}
    return by_day.get(1, 0), sum(by_day.values())


def decks_due(tree: Any, limit: int | None = 8) -> list[dict]:
    """Decks (any depth) with something to study today, the leaves first."""
    out: list[dict] = []

    def walk(node: Any, path: str) -> None:
        for ch in node.children:
            name = f"{path}::{ch.name}" if path else ch.name
            if is_exam_deck(name):
                continue
            if ch.children:
                walk(ch, name)
            elif ch.new_count or ch.learn_count or ch.review_count:
                out.append({"id": ch.deck_id, "name": pretty(name), "new": ch.new_count,
                            "learn": ch.learn_count, "review": ch.review_count})

    walk(tree, "")
    out.sort(key=lambda d: -(d["review"] + d["learn"] + d["new"]))
    return out[:limit]


def exam_lines() -> list[str]:
    from ..core import features

    out: list[str] = []
    if features.is_active("schedule"):
        from ..schedule import examdate

        for did in examdate.exams():
            line = examdate.exam_line(int(did))
            if line:
                name = _col().decks.name_if_exists(int(did)) or ""
                out.append(line.replace("📅 מבחן:", f"מבחן על {pretty(name)}:"))
    if features.is_active("places"):
        from ..places import exams

        out += [x.replace("📅 ", "מבחן: ") for x in exams.exam_lines()]
    return out


# ---------------------------------------------------------------- the calendar


def month(offset: int = 0) -> dict:
    """The Hebrew month (this one, or `offset` months away): a grid of days, each with
    what was learnt (past), what is planned (future) and whether it's a day off."""
    from ..core import hebcal as H
    from ..schedule.offdays import current

    t = today()
    y, m, _d = H.from_date(t)
    for _ in range(abs(offset)):  # step month by month in the Hebrew calendar
        order = [mm for mm, _n in H.months_of_year(y)]
        i = order.index(m)
        if offset > 0:
            if i + 1 < len(order):
                m = order[i + 1]
            else:
                y, m = y + 1, 7
        else:
            if i > 0:
                m = order[i - 1]
            else:
                y -= 1
                m = H.months_of_year(y)[-1][0]
    first = H.to_date(y, m, 1)
    n = H.month_length(m, y)
    last = first + dt.timedelta(days=n - 1)
    done = reviews_by_day(first, min(last, t)) if first <= t else {}
    col = _col()
    planned: dict[int, int] = {}
    if last >= t:
        lo = max(0, (first - t).days)
        hi = (last - t).days
        for off, cnt in col.db.all(
                f"select {REAL_DUE} - ?, count() from cards c where c.queue = 2 and {REAL_DUE} between ? and ? "
                f"group by {REAL_DUE}", col.sched.today, col.sched.today + lo, col.sched.today + hi):
            planned[int(off)] = int(cnt)
    days = current()
    cells = []
    for i in range(n):
        d = first + dt.timedelta(days=i)
        off = (d - t).days
        cells.append({"day": H.gematria(i + 1), "date": d.isoformat(), "weekday": (d.weekday() + 1) % 7,
                      "done": done.get(d, 0), "planned": planned.get(off, 0) if off >= 0 else 0,
                      "today": d == t, "off": days.reason(d)})
    return {"title": f"{H.month_name(m, y)} {H.year_text(y)}", "lead": (first.weekday() + 1) % 7,
            "cells": cells, "offset": offset}


def heatmap(weeks: int = 26, ahead: int = -1) -> dict:
    """Answers per day for the last half year, Sunday-first columns – and (heatmap_ahead) the
    reviews planned for the next four weeks, in their own colour."""
    t = today()
    if ahead < 0:
        ahead = 28 if cfg("heatmap_ahead") else 0
    start = t - dt.timedelta(days=weeks * 7 + (t.weekday() + 1) % 7)
    done = reviews_by_day(start, t)
    top = max(done.values() or [1])
    cells = []
    d = start
    while d <= t:
        n = done.get(d, 0)
        cells.append({"date": d.isoformat(), "n": n, "level": 0 if not n else min(4, 1 + int(3 * n / top))})
        d += dt.timedelta(days=1)
    if ahead:
        col = _col()
        planned = {int(off): int(n) for off, n in col.db.all(
            f"select {REAL_DUE} - ?, count() from cards c where c.queue in (2, 3) and {REAL_DUE} between ? and ? "
            f"group by {REAL_DUE}", col.sched.today, col.sched.today + 1, col.sched.today + ahead)}
        ptop = max(planned.values() or [1])
        for off in range(1, ahead + 1):
            n = planned.get(off, 0)
            cells.append({"date": (t + dt.timedelta(days=off)).isoformat(), "n": n, "future": True,
                          "level": 0 if not n else min(4, 1 + int(3 * n / ptop))})
    return {"cells": cells, "max": top, "ahead": ahead}


# ---------------------------------------------------------------- decks


STYLES_KEY = "sederLimudDeckStyle"  # in the collection (syncs): {deck id: {"color": "#hex", "icon": name}}


def deck_styles() -> dict:
    try:
        return dict(_col().get_config(STYLES_KEY, {}) or {})
    except Exception:
        return {}


def set_deck_style(did: int, color: str = "", icon: str = "") -> None:
    styles = deck_styles()
    if color or icon:
        styles[str(did)] = {"color": color, "icon": icon}
    else:
        styles.pop(str(did), None)
    _col().set_config(STYLES_KEY, styles)


def deck_tree(tree: Any | None = None) -> tuple[list[dict], list[dict]]:
    """(study decks, filtered decks) for the sidebar. Exam-only decks are left out;
    filtered decks (custom study, "לימוד יומי"…) go to their own group at the bottom.
    Each deck also says how many questions sit in it directly ("own")."""
    tree = tree or due_tree()
    col = _col()
    # a normal deck counts its questions also while they sit in a filtered deck; a filtered deck, what is in it
    own = dict(col.db.all(f"select {HOME_DID}, count(distinct c.nid) from cards c group by {HOME_DID}"))
    own_f = dict(col.db.all("select did, count(distinct nid) from cards where odid != 0 group by did"))
    filtered_ids = {d.id for d in col.decks.all_names_and_ids() if col.decks.is_filtered(d.id)}
    node = _node_maker(own, own_f, filtered_ids)

    filtered: list[dict] = []

    def find_filtered(n: Any, path: str) -> None:
        for c in n.children:
            full = f"{path}::{c.name}" if path else c.name
            if c.deck_id in filtered_ids:
                x = node(c, path)
                if x:
                    x["name"] = full.replace("::", " › ")
                    filtered.append(x)
            else:
                find_filtered(c, full)

    find_filtered(tree, "")
    normal = [x for x in (node(c, "") for c in tree.children) if x and not x["filtered"]]
    return normal, filtered


def _node_maker(own: dict, own_f: dict, filtered_ids: set) -> Any:
    """node(tree node, parent path, inherited style) → the sidebar's dict for a deck and the decks under it."""
    styles = deck_styles() if cfg("deck_colors") else {}

    def node(n: Any, path: str, inherited: dict | None = None) -> dict | None:
        name = f"{path}::{n.name}" if path else n.name
        if is_exam_deck(name):
            return None
        mine = styles.get(str(n.deck_id)) or {}
        style = {**(inherited or {}), **{k: v for k, v in mine.items() if v}}  # a sub-deck wears its parent's
        kids = [x for x in (node(c, name, style) for c in n.children) if x and not x["filtered"]]
        filt = n.deck_id in filtered_ids
        return {"id": n.deck_id, "name": n.name, "full": name, "new": n.new_count, "learn": n.learn_count,
                "review": n.review_count, "children": kids, "collapsed": bool(n.collapsed),
                "own": (own_f if filt else own).get(n.deck_id, 0), "filtered": filt, "style": style}

    node.styles = styles
    return node


def deck_branch(did: int) -> dict | None:
    """(2.0.34) One deck and the decks under it, for a branch opened in a big tree – without the whole tree:
    Anki's due tree from this deck down, and the question counts of its decks only."""
    col = _col()
    name = col.decks.name_if_exists(did)
    if not name:
        return None
    sub = col.sched.deck_due_tree(did)
    if sub is None:
        return None
    ids: list[int] = []

    def walk(n: Any) -> None:
        ids.append(int(n.deck_id))
        for c in n.children:
            walk(c)

    walk(sub)
    marks = ",".join(str(i) for i in ids)
    own = dict(col.db.all(f"select {HOME_DID}, count(distinct c.nid) from cards c where {HOME_DID} in ({marks}) "
                          f"group by {HOME_DID}"))
    own_f = dict(col.db.all(f"select did, count(distinct nid) from cards where odid != 0 and did in ({marks}) group by did"))
    filtered_ids = {i for i in ids if col.decks.is_filtered(i)}
    node = _node_maker(own, own_f, filtered_ids)
    parts = name.split("::")
    inherited: dict = {}
    for i in range(1, len(parts)):  # the colour / icon a parent passes down
        pid = col.decks.id_for_name("::".join(parts[:i]))
        mine = node.styles.get(str(pid)) or {} if pid else {}
        inherited.update({k: v for k, v in mine.items() if v})
    sub.name = parts[-1]
    return node(sub, "::".join(parts[:-1]), inherited)


def deck_cards(did: int, limit: int = 300, sort: str = "added") -> list[dict]:
    """The questions of a deck itself, sorted: added (oldest first), newest, abc (by the first field), or
    field:<name> (by that field's text; questions whose type has no such field go last)."""
    if sort in ("", "added"):
        return _deck_cards(did, limit)
    rows = _deck_cards(did, 2000, raw=True)
    col = _col()
    if sort == "newest":
        rows = rows[::-1]
    else:
        name = sort[6:] if sort.startswith("field:") else ""
        idx: dict[int, int | None] = {}

        def key(r: tuple) -> tuple:
            mid = r[3]
            if mid not in idx:
                flds = (col.models.get(mid) or {}).get("flds", [])
                idx[mid] = next((i for i, f in enumerate(flds) if f["name"] == name), None) if name else 0
            i = idx[mid]
            parts = (r[2] or "").split("\x1f")
            if i is None or i >= len(parts):
                return (1, "")
            return (0, plain(parts[i], 200).strip())

        rows = sorted(rows, key=key)
    return [{"id": r[0], "q": plain((r[2] or "").split("\x1f")[0], 90) or "(ללא שאלה)"} for r in rows[:limit]]


def _deck_cards(did: int, limit: int = 300, raw: bool = False) -> list:
    """The questions of a deck itself (not its sub-decks), first card of each note – also the ones
    sitting in a filtered deck for now (a filtered deck itself: what is in it)."""
    col = _col()
    # by Anki's index on did (fast even with hundreds of decks): the deck's own cards, and – for a normal
    # deck – its cards sitting in a filtered deck right now (found through the few filtered decks' ids)
    n = limit * 4
    if col.decks.is_filtered(did):
        rows = col.db.all("select c.id, c.nid, n.flds, n.mid from cards c join notes n on n.id = c.nid where c.did = ? "
                          "order by c.nid, c.ord limit ?", did, n)
    else:
        sql = ("select * from (select c.id, c.nid, n.flds, n.mid from cards c join notes n on n.id = c.nid "
               "where c.did = ? and c.odid = 0 order by c.nid, c.ord limit ?)")
        args: list = [did, n]
        fids = filtered_deck_ids()
        if fids:
            sql += (f" union all select * from (select c.id, c.nid, n.flds, n.mid from cards c join notes n on n.id = c.nid "
                    f"where c.did in ({','.join(map(str, fids))}) and c.odid = ? order by c.nid, c.ord limit ?)")
            args += [did, n]
        rows = sorted(col.db.all(sql, *args), key=lambda r: (r[1], r[0]))[:n]
    out: list = []
    seen: set = set()
    for row in rows:  # the first card of each note
        cid, nid, flds = row[0], row[1], row[2]
        if nid in seen:
            continue
        seen.add(nid)
        out.append((cid, nid, flds, row[3]) if raw else
                   {"id": cid, "q": plain((flds or "").split("\x1f")[0], 90) or "(ללא שאלה)"})
        if len(out) >= limit:
            break
    return out


def filtered_deck_ids() -> list[int]:
    col = _col()
    return [d.id for d in col.decks.all_names_and_ids() if col.decks.is_filtered(d.id)]


def deck_page(did: int) -> dict:
    from ..core import features

    col = _col()
    name = col.decks.name(did)
    node = col.sched.deck_due_tree(did)
    total = len(col.find_cards(f"did:{did}"))
    info = {"id": did, "name": name.split("::")[-1], "crumbs": " › ".join(name.split("::")[:-1]),
            "full": name, "filtered": bool(col.decks.is_filtered(did)), "total": total,
            "new": node.new_count if node else 0, "learn": node.learn_count if node else 0,
            "review": node.review_count if node else 0, "exam": "", "memory": "",
            "children": [{"id": c.deck_id, "name": c.name} for c in (node.children if node else [])]}
    # (2.0.53) the decks above it, to go back to (name, id) – the deck page's path
    parts = name.split("::")
    info["path"] = [(p, col.decks.id_for_name("::".join(parts[:i + 1])) or 0) for i, p in enumerate(parts[:-1])]
    if features.is_active("schedule") and not info["filtered"]:
        from ..schedule import examdate, memory

        info["exam"] = examdate.exam_line(did).replace("📅 ", "")
        info["memory"] = memory.memory_line(did).replace("🧠 ", "")
    info["tomorrow"], info["week"] = forecast(did) if cfg("show_forecast") else (0, 0)
    info["extras"], info["hard"], info["plan"] = "", 0, ""
    if cfg("deck_extras") and not info["filtered"]:
        info["extras"], info["hard"] = stats_line(did)
        if features.is_active("schedule"):
            from ..schedule import plan

            info["plan"] = plan.plan_line(did)
    return info


# ---------------------------------------------------------------- a deck's quiet numbers (from 1.x)


def leech_lapses() -> int:
    return max(1, int(cfg("leech_lapses") or 4))


def deck_stats(did: int) -> dict:
    """Retention in the last 30 days (reviews, not learning), questions forgotten again and again,
    and the new questions still to learn with this deck's new-a-day."""
    col = _col()
    dids = ",".join(map(str, _deck_ids(did)))
    since = (cutoff() - 30 * 86400) * 1000
    total, ok = col.db.first(
        f"select count(), sum(case when r.ease > 1 then 1 else 0 end) from revlog r join cards c on c.id = r.cid "
        f"where {HOME_DID} in ({dids}) and r.type = 1 and r.id > ?", since) or (0, 0)
    hard = col.db.scalar(f"select count() from cards c where {HOME_DID} in ({dids}) and c.lapses >= ? and c.queue != -1",
                         leech_lapses()) or 0
    new_left = col.db.scalar(f"select count() from cards c where {HOME_DID} in ({dids}) and c.type = 0 and c.queue >= 0") or 0
    try:
        per_day = int(col.decks.config_dict_for_deck_id(did)["new"]["perDay"])
    except Exception:
        per_day = 0
    return {"retention": (100 * (ok or 0) / total) if total else None, "reviews30": int(total or 0),
            "hard": int(hard), "new_left": int(new_left), "new_per_day": per_day}


def _study_days_a_week() -> int:
    from ..core import features

    if features.is_active("schedule"):
        try:
            return max(1, len(cfg("study_days") or []))
        except Exception:
            return 7
    return 7


def stats_line(did: int) -> tuple[str, int]:
    """One quiet line, and how many questions are forgotten again and again."""
    import math

    s = deck_stats(did)
    bits = []
    if s["retention"] is not None and s["reviews30"] >= 10:
        bits.append(f"זכירה {s['retention']:.0f}% בחודש האחרון")
    if s["new_left"]:
        if s["new_per_day"]:
            days = math.ceil(s["new_left"] / s["new_per_day"] * 7 / _study_days_a_week())
            bits.append(f"{s['new_left']} חדשות – סיום בעוד כ-{days} ימים")
        else:
            bits.append(f"{s['new_left']} חדשות")
    return " · ".join(bits), s["hard"]


def leeches(did: int, limit: int = 300) -> list[dict]:
    """Questions of the deck (and its sub-decks) forgotten again and again, the most forgotten first."""
    col = _col()
    dids = ",".join(map(str, _deck_ids(did)))
    rows = col.db.all(
        f"select c.id, n.flds, c.lapses from cards c join notes n on n.id = c.nid where {HOME_DID} in ({dids}) "
        f"and c.lapses >= ? and c.queue != -1 order by c.lapses desc limit ?", leech_lapses(), limit)
    return [{"id": cid, "q": plain((flds or "").split("\x1f")[0], 110) or "(ללא שאלה)", "lapses": int(lapses)}
            for cid, flds, lapses in rows]


# ---------------------------------------------------------------- a question


def card_page(cid: int) -> dict:
    from ..core import features

    col = _col()
    card = col.get_card(cid)
    note = card.note()
    model = note.note_type()
    names = [f["name"] for f in model["flds"]]
    deck = col.decks.name(card.odid or card.did)
    place = ""
    places: list[tuple[str, str]] = []
    if features.is_active("places"):
        from ..places import store, tags

        places = tags.places_of(note.tags)
        place = " · ".join(store.place_label(b, k) for b, k in places)
    if card.queue == -1:
        when = "מושהית"
    elif card.type == 0:
        when = "חדשה – עוד לא נלמדה"
    elif card.queue in (1, 3):
        when = "בשלבי למידה – היום"
    else:
        left = card.due - col.sched.today
        when = ("היום" if left <= 0 else "מחר" if left == 1 else f"בעוד {left} ימים") + (
            f" (באיחור {-left} ימים)" if left < 0 else "")
    reps = col.db.scalar("select count() from revlog where cid = ? and ease > 0", cid) or 0
    return {"id": cid, "nid": note.id, "deck": pretty(deck), "deck_id": card.odid or card.did,
            "fields": [{"name": n, "html": note.fields[i]} for i, n in enumerate(names)],
            "place": place, "places": places, "when": when, "reps": int(reps), "lapses": card.lapses,
            "suspended": card.queue == -1, "model": model["name"]}


def search(text: str, limit: int = 60) -> list[dict]:
    text = " ".join((text or "").split())
    if len(text) < 2:
        return []
    col = _col()
    # every word, anywhere (Anki's own search); if the text isn't valid search syntax – as one phrase
    cids: Any = []
    for q in (text, '"' + text.replace('"', " ").strip() + '"'):
        try:
            cids = col.find_cards(q)
            break
        except Exception:
            continue
    if not cids:
        return []
    ids = ",".join(map(str, list(cids)[:5000]))
    rows = col.db.all(f"select c.id, c.nid, n.flds, {HOME_DID} from cards c join notes n on n.id = c.nid "
                      f"where c.id in ({ids})")
    by_id = {r[0]: r for r in rows}
    out, seen = [], set()
    for cid in cids:
        r = by_id.get(cid)
        if r is None or r[1] in seen:
            continue
        seen.add(r[1])
        out.append({"id": cid, "q": plain((r[2] or "").split("\x1f")[0], 110) or "(ללא שאלה)",
                    "deck": pretty(col.decks.name(r[3]))})
        if len(out) >= limit:
            break
    return out


def studied(day: dt.date | None = None) -> dict:
    """What was answered on a day (with the last answer) and what is planned for it."""
    from ..core.day import day_bounds
    from ..core import hebcal as H

    col = _col()
    day = day or today()
    t = today()
    s, e = day_bounds(day) if day <= t else (0, 0)
    ease_name = {1: "שוב", 2: "קשה", 3: "טוב", 4: "קל"}
    rows = col.db.all("select cid, max(id), ease from revlog where id >= ? and id < ? and ease > 0 group by cid",
                      s, e) if day <= t else []
    learnt = []
    for cid, _rid, ease in rows:
        try:
            c = col.get_card(cid)
        except Exception:
            continue
        learnt.append({"id": cid, "q": plain(c.note().fields[0], 110) or "(ללא שאלה)",
                       "ease": ease_name.get(ease, "")})
    off = (day - t).days
    planned = []
    if off >= 0:
        for cid, flds in col.db.all(
                f"select c.id, n.flds from cards c join notes n on n.id = c.nid where c.queue = 2 "
                f"and {REAL_DUE} = ? limit 300", col.sched.today + off):
            planned.append({"id": cid, "q": plain((flds or "").split("\x1f")[0], 110) or "(ללא שאלה)"})
    return {"date": day.isoformat(), "title": H.hebrew_text(day, weekday=True), "learnt": learnt,
            "planned": planned, "is_today": day == t}


_last_review: dict[str, Any] = {"key": None, "value": {}}


def last_review_by_deck() -> dict[int, int]:
    """Most recent rated review per original deck, including filtered cards. The query reads all of the review
    history, so (2.0.35) it is kept until something changes: a new review (the newest revlog id – one index look-up),
    a card moved to another deck (the cards' newest mod), another profile."""
    col = _col()
    key = (id(col), col.db.scalar("select max(id) from revlog"), col.db.scalar("select max(mod) from cards"))
    if _last_review["key"] != key:
        _last_review["value"] = dict(col.db.all(
            f"select {HOME_DID}, max(r.id) from revlog r join cards c on c.id = r.cid "
            f"where r.ease > 0 group by {HOME_DID}"))
        _last_review["key"] = key
    return dict(_last_review["value"])


def with_last_review(nodes: list[dict], last: dict[int, int] | None = None) -> None:
    """Each deck dict gets "last_review": the newest review in it or in the decks under it (ms, 0 = never)."""
    last = last_review_by_deck() if last is None else last

    def latest(n: dict) -> int:
        n["last_review"] = max([last.get(n["id"], 0)] + [latest(c) for c in n["children"]])
        return n["last_review"]

    for n in nodes:
        latest(n)


def find_decks(text: str, limit: int = 60) -> list[dict]:
    """Decks whose name (any level) has the text – the library's search."""
    text = (text or "").strip().lower()
    if not text:
        return []
    roots, _f = deck_tree()
    out: list[dict] = []

    def walk(n: dict) -> None:
        if text in n["full"].lower():
            out.append(n)
        for c in n["children"]:
            walk(c)

    for n in roots:
        walk(n)
    return out[:limit]


def cards_new_and_due(cids: list[int]) -> tuple[int, int]:
    """(new, reviews due today) among these cards – a place's page."""
    col = _col()
    ids = ",".join(map(str, cids)) or "0"
    new = col.db.scalar(f"select count() from cards where id in ({ids}) and queue = 0") or 0
    due = col.db.scalar(f"select count() from cards where id in ({ids}) and queue = 2 and due <= ?", col.sched.today) or 0
    return int(new), int(due)


def first_fields(cids: list[int]) -> dict[int, str]:
    """{card id: the note's first field (HTML)} – a list of questions."""
    ids = ",".join(map(str, cids)) or "0"
    rows = _col().db.all(f"select c.id, n.flds from cards c join notes n on n.id = c.nid where c.id in ({ids})")
    return {int(cid): (flds or "").split("\x1f")[0] for cid, flds in rows}


def notes_tagged_in_book(book: str) -> list[tuple[int, str]]:
    """[(note id, tags)] of the notes with a place in this book – the books tree."""
    from ..places import tags

    return _col().db.all("select id, tags from notes where tags like ?", f"%{tags.PREFIX}{book}::%")


def first_card_and_question(nids: set[int]) -> dict[int, tuple[int, str]]:
    """{note id: (its first card, its question as plain text)} – the books tree's questions."""
    if not nids:
        return {}
    rows = _col().db.all(f"select c.id, n.id, n.flds from cards c join notes n on n.id = c.nid where c.ord = 0 and n.id in "
                         f"({','.join(map(str, nids))})")
    return {nid: (cid, plain((flds or "").split("\x1f")[0], 80) or "(ללא שאלה)") for cid, nid, flds in rows}


def book_counts() -> dict[str, int]:
    """{book: questions with a place in it} – the library's books."""
    from ..places import tags

    count: dict[str, int] = {}
    for t, in _col().db.all("select tags from notes where tags like ?", f"%{tags.PREFIX}%"):
        for b in {b for b, _k in tags.places_of(t.split())}:
            count[b] = count.get(b, 0) + 1
    return count


def done_today_by_deck() -> dict[int, int]:
    """Questions answered today per original deck (the study center's progress) – one indexed range of revlog."""
    from ..core.day import day_bounds, today

    start, end = day_bounds(today())
    return dict(_col().db.all(
        f"select {HOME_DID}, count(distinct r.cid) from revlog r join cards c on c.id = r.cid "
        f"where r.id >= ? and r.id < ? and r.ease > 0 group by {HOME_DID}", start, end))


def workspace_rows(did: int, limit: int, offset: int, text: str = "") -> list:
    """One representative card per note for the requested deck page; text: only notes that have it (2.0.35)."""
    col = _col()
    filtered = col.decks.is_filtered(did)
    where = "c.did = ?" if filtered else "((c.did = ? and c.odid = 0) or c.odid = ?)"
    args: list = [did] if filtered else [did, did]
    join = ""
    if text.strip():
        join = " join notes n on n.id = c.nid"
        where += " and n.flds like ?"
        args.append(f"%{text.strip()}%")
    return col.db.all(f"select min(c.id), c.nid from cards c{join} where {where} group by c.nid "
                      "order by c.nid limit ? offset ?", *args, limit, offset)


# ---------------------------------------------------------------- (2.0.54) small reads that were in other files of home
# (the rule: SQL only here – actions, commands and pages ask for what they need)


def new_cards_in_deck(did: int, limit: int) -> list[int]:
    """The deck's own new questions, in Anki's order (by due, then the card's order in the note)."""
    return _col().db.list("select id from cards where did = ? and queue = 0 order by due, ord limit ?", did, limit)


def cards_with_tag_part(part: str) -> list[tuple[int, int, str]]:
    """(card id, deck id, the note's tags) of the cards whose note's tags contain this text – not in a filtered deck."""
    return _col().db.all("select c.id, c.did, n.tags from cards c join notes n on n.id = c.nid "
                         "where n.tags like ? and c.odid = 0", f"%{part}%")


def used_note_types() -> set[int]:
    """The ids of the note types that have at least one note."""
    return {mid for mid, in _col().db.all("select distinct mid from notes")}


def notes_of_cards(cids: list[int]) -> dict[int, tuple[int, str]]:
    """card id → (its note's id, the note's tags)."""
    if not cids:
        return {}
    return {cid: (nid, t) for cid, nid, t in _col().db.all(
        "select c.id, n.id, n.tags from cards c join notes n on n.id = c.nid where c.id in (%s)"
        % ",".join(str(int(c)) for c in cids))}


def card_exists(cid: int) -> bool:
    return bool(_col().db.scalar("select 1 from cards where id = ?", int(cid)))
