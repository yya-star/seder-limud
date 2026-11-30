"""Importing from "קל לזכור" (מסד_לא_אשכח.sqlite): the questions, their place in the tree,
the review history and the next review.

From "בור סוד" (by its author, with permission), with the writing part adapted to this
add-on: the add-on's question & answer type (hint and notes go to "הערה"), the place
tags of places/, and one deck chosen by the user. The database is opened read-only.

"קל לזכור" doesn't keep the next review – it works it out from the history. INTERVALS
was rebuilt from thousands of real reviews: after a run of full marks the intervals are
about 9, 22, 41, 66, 98, 130, 167 days.

Everything above import_into is pure (no Anki), so it can be tested on its own.
"""

from __future__ import annotations

import html
import re
import sqlite3
import xml.etree.ElementTree as ET
from datetime import date, datetime, timedelta
from typing import Any

GUID_PREFIX = "kl"
TAG = "קל_לזכור"
INTERVALS = [9, 22, 41, 66, 98, 130, 167]
_NS = "{http://schemas.microsoft.com/winfx/2006/xaml/presentation}"


# ---------------------------------------------------------------- קריאת המסד
def connect(path):
    uri = "file:" + str(path).replace("\\", "/").replace("?", "%3F").replace("#", "%23") + "?mode=ro"
    return sqlite3.connect(uri, uri=True)


def _dt(s):
    """'2025-01-02 16:21:51.8768091' -> datetime (שעון מקומי)."""
    s = (s or "").strip().replace("T", " ")
    if not s:
        return None
    if "." in s:
        a, b = s.split(".", 1)
        s = a + "." + re.sub(r"\D.*", "", b)[:6]
    for fmt in ("%Y-%m-%d %H:%M:%S.%f", "%Y-%m-%d %H:%M:%S", "%Y-%m-%d"):
        try:
            return datetime.strptime(s, fmt)
        except ValueError:
            pass
    return None


def read(path):
    """מחזיר רשימת שאלות: dict(id, created, q, a, path, inactive, difficulty, reviews=[(datetime, ציון, זמן)])."""
    con = connect(path)
    try:
        tree = {i: (n, p) for i, n, p in con.execute("select Id, שם, ענף_אב_Id from עץ")}

        def branch(i):
            out, seen = [], set()
            while i and i in tree and i not in seen:
                seen.add(i)
                n, p = tree[i]
                out.append(n)
                i = p
            out.reverse()
            return [x for x in out if x != "ענף_ראשי"]

        revs = {}
        for qid, t, g, ms in con.execute("select שאלה_Id, תאריך_החזרה, ציון, זמן_מחשבה from שאלות_חזרה"):
            d = _dt(t)
            if d:
                revs.setdefault(qid, []).append((d, int(g or 0), int(ms or 0)))
        out = []
        for row in con.execute("select Id, תאריך_יצירה, שאלה, תשובה, רמז, הערות, ענף_Id, לא_פעיל, קושי_לזכור, סדר "
                               "from שאלות_ותשובות order by ענף_Id, סדר, Id"):
            qid, created, q, a, hint, notes, bid, inactive, diff, _order = row
            out.append(dict(id=qid, created=_dt(created), q=q or "", a=a or "", hint=hint or "", notes=notes or "",
                            path=branch(bid), inactive=bool(inactive), difficulty=int(diff or 2),
                            reviews=sorted(revs.get(qid, []))))
        return out
    finally:
        con.close()


def db_key(path):
    """מזהה קצר ויציב למסד (לפי זמן יצירת השאלה הראשונה), כדי שייבוא חוזר לא ייצור כפילויות."""
    con = connect(path)
    try:
        r = con.execute("select min(תאריך_יצירה) from שאלות_ותשובות").fetchone()
    finally:
        con.close()
    d = _dt(r[0] if r else "")
    return d.strftime("%y%m%d%H%M%S") if d else "0"


# ---------------------------------------------------------------- טקסט עשיר (FlowDocument) -> HTML
def xaml_to_html(src):
    src = (src or "").strip()
    if not src:
        return ""
    if not src.startswith("<"):
        return html.escape(src).replace("\n", "<br>")
    try:
        root = ET.fromstring(src)
    except ET.ParseError:
        txt = re.sub(r"<[^>]+>", " ", src)
        return html.escape(" ".join(txt.split()))

    def style(el, inherit):
        st = dict(inherit)
        w = el.get("FontWeight")
        if w:
            st["b"] = w.lower() in ("bold", "semibold", "extrabold", "black", "heavy", "demibold", "ultrabold")
        s = el.get("FontStyle")
        if s:
            st["i"] = s.lower() in ("italic", "oblique")
        dec = el.get("TextDecorations")
        if dec is not None:
            st["u"] = "underline" in dec.lower()
        col = el.get("Foreground")
        if col:
            c = _color(col)
            st["c"] = None if c in ("#000000",) else c
        bg = el.get("Background")
        if bg:
            c = _color(bg)
            st["bg"] = None if c in ("#ffffff",) else c
        return st

    def wrap(text, st):
        if not text:
            return ""
        t = html.escape(text.replace("''", '"'), quote=False)
        if st.get("b"):
            t = f"<b>{t}</b>"
        if st.get("i"):
            t = f"<i>{t}</i>"
        if st.get("u"):
            t = f"<u>{t}</u>"
        css = []
        if st.get("c"):
            css.append("color:" + st["c"])
        if st.get("bg"):
            css.append("background-color:" + st["bg"])
        if css:
            t = f'<span style="{";".join(css)}">{t}</span>'
        return t

    def inline(el, st):
        parts = [wrap(el.text, st)]
        for ch in el:
            tag = ch.tag.replace(_NS, "")
            if tag == "LineBreak":
                parts.append("<br>")
            elif tag in ("Run", "Span", "Bold", "Italic", "Underline", "Hyperlink"):
                cst = style(ch, st)
                if tag == "Bold":
                    cst["b"] = True
                elif tag == "Italic":
                    cst["i"] = True
                elif tag == "Underline":
                    cst["u"] = True
                parts.append(inline(ch, cst))
            else:
                parts.append(inline(ch, st))
            parts.append(wrap(ch.tail, st))
        return "".join(parts)

    paras = []

    def blocks(el, st):
        for ch in el:
            tag = ch.tag.replace(_NS, "")
            if tag == "Paragraph":
                body = inline(ch, style(ch, st)).strip()
                if body:
                    paras.append(body)
            elif tag in ("List", "ListItem", "Section", "BlockUIContainer", "Table", "TableRowGroup", "TableRow",
                         "TableCell"):
                blocks(ch, style(ch, st))
    blocks(root, style(root, {}))
    if not paras:
        return ""
    if len(paras) == 1:
        return paras[0]
    return "".join(f"<div>{p}</div>" for p in paras)


def _color(v):
    v = v.strip().lower()
    if re.fullmatch(r"#[0-9a-f]{8}", v):
        return "#" + v[3:]
    if re.fullmatch(r"#[0-9a-f]{6}", v):
        return v
    return v


def plain(html_text):
    return " ".join(html.unescape(re.sub(r"<[^>]+>", " ", html_text or "")).split())


# ---------------------------------------------------------------- מקום בעץ
_PART = {"אורח חיים": "אורח חיים", "יורה דעה": "יורה דעה", "אבן העזר": "אבן העזר", "חושן משפט": "חושן משפט"}
_SKIP = re.compile(r"^(הלכה ומנהג|טור ושו.?.?ע ונו.?.?כ|ספרים|כללי)$")


def _clean_node(name):
    """'סעיפים א' ב'' -> 'א'; 'סעיפים י''א-י''ב' -> 'יא'; 'סימן שיט' -> 'שיט'."""
    s = (name or "").replace("''", "\"").strip()
    s = re.sub(r"^(סימנים|סימן|סעיפים|סעיף|דף|עמוד|פרק|הלכה|משנה)\s+", "", s)
    return re.split(r"[\s\-–,]+", s.strip())[0]


def place_text(path, answer_plain=""):
    """נתיב בעץ של קל לזכור -> טקסט ש-Library.resolve מבין (למשל 'שולחן ערוך אורח חיים שיט ג')."""
    names = [n for n in path if not _SKIP.match(n.replace("\"", "'"))]
    out = []
    for n in names:
        n2 = n.replace("שלחן", "שולחן")
        if n2 in ("שולחן ערוך", "טור"):
            out.append(n2)
        elif n2 in _PART:
            out.append(n2)
        elif n2.startswith("הלכות "):
            continue
        else:
            out.append(_clean_node(n2) if re.match(r"^(סימנים|סימן|סעיפים|סעיף|דף|עמוד|פרק|הלכה|משנה)\s", n2) else n2)
    text = " ".join(out)
    # ענף כללי בלי סימן ("סימן סעיף בשו"ע"): התשובה עצמה היא המקום, למשל "רמג א"
    if not re.search(r"\b(אורח חיים|יורה דעה|אבן העזר|חושן משפט)\b", text) and re.fullmatch(
            r"[א-ת\"'״׳]{1,5}\s+[א-ת\"'״׳]{1,4}", answer_plain.strip()):
        text = "שולחן ערוך אורח חיים " + answer_plain.strip()
    return text


def candidates(path, answer_plain=""):
    """טקסטים לנסות לפי הסדר: הנתיב המלא, ואז בלי הרמה האחרונה (למשל סימן בלי סעיף)."""
    full = place_text(path, answer_plain)
    yield full
    for cut in range(1, min(3, len(path))):
        t = place_text(path[:-cut])
        if t and t != full:
            yield t


# ---------------------------------------------------------------- תזמון
def ease(grade):
    """ציון קל לזכור (0–5; 0 = לא סומן ציון) -> כפתור באנקי (1 שוב, 2 קשה, 3 טוב, 4 קל)."""
    return {1: 1, 2: 1, 3: 2, 4: 3, 5: 3}.get(grade, 3)


def passed(grade):
    return grade == 0 or grade >= 3


def schedule(reviews, difficulty=2):
    """reviews: [(datetime, ציון, ...)] ממוינות. מחזיר (מרווח בימים, תאריך החזרה הבאה, רמה, מספר נפילות)
    או None לשאלה שעוד לא נשאלה."""
    if not reviews:
        return None
    level, lapses = 0, 0
    for r in reviews:
        if passed(r[1]):
            level += 1
        else:
            level = 0
            lapses += 1
    last_dt, last_g = reviews[-1][0], reviews[-1][1]
    if level == 0:
        ivl = 1
    else:
        ivl = INTERVALS[min(level, len(INTERVALS)) - 1]
        if last_g == 3:
            ivl = max(1, round(ivl * 0.5))
        elif last_g == 4:
            ivl = max(1, round(ivl * 0.8))
        if difficulty >= 4:
            ivl = max(1, round(ivl * 0.6))
        elif difficulty == 3:
            ivl = max(1, round(ivl * 0.8))
    return ivl, last_dt.date() + timedelta(days=ivl), level, lapses


def spread(overdue_count, per_day=25, max_days=10):
    """לכמה ימים לפזר שאלות שהמועד שלהן כבר עבר."""
    if overdue_count <= 0:
        return 1
    return max(1, min(max_days, -(-overdue_count // per_day)))


def plan(questions, today=None):
    """לכל שאלה: dict(due_date או None, ivl, reps, lapses). שאלות באיחור מפוזרות על כמה ימים, הוותיקות קודם."""
    today = today or date.today()
    res, late = {}, []
    for q in questions:
        s = schedule(q["reviews"], q["difficulty"])
        if s is None:
            res[q["id"]] = dict(due=None, ivl=0, reps=0, lapses=0)
            continue
        ivl, due, level, lapses = s
        res[q["id"]] = dict(due=due, ivl=ivl, reps=len(q["reviews"]), lapses=lapses)
        if due < today and not q["inactive"]:
            late.append((due, q["id"]))
    late.sort()
    days = spread(len(late))
    for i, (_d, qid) in enumerate(late):
        res[qid]["due"] = today + timedelta(days=i * days // max(1, len(late)))
        res[qid]["late"] = True
    return res


# ---------------------------------------------------------------- writing into the collection


def _free_id(col: Any, table: str, want: int) -> int:
    i = int(want)
    while col.db.scalar(f"select 1 from {table} where id = ?", i):
        i += 1
    return i


def _ms(d: datetime) -> int:
    return int(d.timestamp() * 1000)


def import_into(col: Any, path: str, did: int, today: date | None = None, progress: Any = None) -> dict:
    """Import the database. → numbers for the summary. Importing again skips what was
    already imported (by guid).

    The imported cards get their state from the history once (as Anki's own importer does
    for a deck with scheduling): an imported card is new to the collection, so nothing the
    scheduler decided is overridden. Cards already in the collection are never touched."""
    from ..places import store, tags as ptags
    from ..questions.notetypes import QA_A, QA_NOTE, QA_Q, ensure_qa_model

    model = ensure_qa_model()
    today = today or date.today()
    key = db_key(path)
    qs = read(path)
    sched = plan(qs, today)
    stats = dict(total=len(qs), added=0, skipped=0, placed=0, reviews=0, new=0, suspended=0, late=0)
    sched_today = col.sched.today
    for n, q in enumerate(qs):
        if progress and n % 50 == 0:
            progress(n, len(qs))
        guid = f"{GUID_PREFIX}{key}-{q['id']}"
        if col.db.scalar("select 1 from notes where guid = ?", guid):
            stats["skipped"] += 1
            continue
        note = col.new_note(model)
        note.guid = guid
        ah = xaml_to_html(q["a"])
        note[QA_Q] = xaml_to_html(q["q"])
        note[QA_A] = ah
        extra = [f"<div><b>{lab}:</b> {xaml_to_html(v)}</div>" for lab, v in (("רמז", q["hint"]), ("הערות", q["notes"]))
                 if v.strip()]
        note[QA_NOTE] = "".join(extra)
        tag_list = [TAG]
        res = None
        for t in candidates(q["path"], plain(ah)):
            res = store.resolve(t)
            if res and res[1]:
                break
        if res and res[1]:
            tag_list.insert(0, ptags.make_tag(res[0], res[1]))
            stats["placed"] += 1
        note.tags = tag_list
        col.add_note(note, did)
        stats["added"] += 1
        cid0 = col.db.scalar("select id from cards where nid = ? order by ord limit 1", note.id)
        # ids by the original date, so "added today" and the statistics don't count them as today's
        created = q["created"] or (q["reviews"][0][0] if q["reviews"] else None)
        cid = cid0
        if created:
            nid = _free_id(col, "notes", _ms(created))
            col.db.execute("update notes set id = ? where id = ?", nid, note.id)
            col.db.execute("update cards set nid = ? where nid = ?", nid, note.id)
            cid = _free_id(col, "cards", _ms(created))
            col.db.execute("update cards set id = ? where id = ?", cid, cid0)
        prev_ivl, last_rid = 0, 0
        for i, (when, g, think) in enumerate(q["reviews"]):
            s = schedule(q["reviews"][:i + 1], q["difficulty"])
            ivl = s[0] if s else 0
            rid = _free_id(col, "revlog", _ms(when))
            col.db.execute("insert into revlog (id, cid, usn, ease, ivl, lastIvl, factor, time, type) "
                           "values (?, ?, -1, ?, ?, ?, 2500, ?, ?)",
                           rid, cid, ease(g), ivl, prev_ivl, max(0, min(int(think), 60000)), 0 if i == 0 else 1)
            prev_ivl, last_rid = ivl, rid
            stats["reviews"] += 1
        p = sched[q["id"]]
        if p["due"] is None:
            stats["new"] += 1
            if q["inactive"]:
                col.db.execute("update cards set queue = -1, usn = -1 where id = ?", cid)
                stats["suspended"] += 1
            continue
        due = p["due"] if not q["inactive"] else max(p["due"], today)
        queue = -1 if q["inactive"] else 2
        col.db.execute("update cards set type = 2, queue = ?, ivl = ?, due = ?, factor = 2500, reps = ?, lapses = ?, "
                       "left = 0, data = ?, usn = -1 where id = ?", queue, p["ivl"], sched_today + (due - today).days,
                       p["reps"], p["lapses"], '{"lrt":%d}' % (last_rid // 1000), cid)
        stats["late"] += 1 if p.get("late") else 0
        stats["suspended"] += 1 if queue == -1 else 0
    return stats


def imported_cards(col: Any) -> list[int]:
    return col.db.list("select c.id from cards c join notes n on n.id = c.nid where n.guid like ? and n.tags like ?",
                       f"{GUID_PREFIX}%-%", f"% {TAG} %")


def remove_import(col: Any) -> tuple[int, int]:
    """Undo an import: the imported questions and their review history. → (notes, reviews)."""
    cids = imported_cards(col)
    if not cids:
        return 0, 0
    ids = ",".join(str(int(c)) for c in cids)
    nids = col.db.list(f"select distinct nid from cards where id in ({ids})")
    revs = col.db.scalar(f"select count() from revlog where cid in ({ids})")
    col.db.execute(f"delete from revlog where cid in ({ids})")
    col.remove_notes(nids)
    return len(nids), revs
