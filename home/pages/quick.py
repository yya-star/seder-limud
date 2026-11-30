"""Adding many questions at once from a pasted list."""

from __future__ import annotations

from .common import E, icon

HELP = """<details class="qhelp"><summary>איך כותבים? כל הדרכים</summary>
<div class="qhelpbody">
 <p>אפשר לערבב הכול באותה רשימה. שורה שלא הובנה לא נעלמת – היא מופיעה מתחת לתצוגה עם הסבר.</p>
 <table class="qtable">
  <tr><td><code>שאלה – תשובה</code></td><td>שורה אחת. המפריד: מקף, קו <code>|</code>, טאב (מאקסל), או סימן שאלה באמצע.</td></tr>
  <tr><td><code>שאלה | נכונה | שגויה | שגויה</code></td><td>שלושה חלקים ומעלה: שאלת רב ברירה.</td></tr>
  <tr><td><code>שאלה | תשובה | @ יוד פז א</code></td><td>המקום בספר. <code>@</code> אומר שזה מקום, ולא תשובה.</td></tr>
  <tr><td><code>@ יורה דעה פז</code></td><td>שורה לבדה: המקום של כל השורות שאחריה, עד <code>@</code> הבא.</td></tr>
  <tr><td><code>כמה אבות מלאכות?</code><br><code>א. ל״ט *</code><br><code>ב. מ׳</code></td><td>שאלה ואפשרויות בשורות הבאות; הנכונה מסומנת ב-<code>*</code> או ב-✓.</td></tr>
  <tr><td><code>ש: שאלה</code><br><code>ת: תשובה</code><br><code>ט: שגויה</code></td><td>שורות עם תוויות (הפרדה בשורה ריקה בין שאלות). ט: לא חובה – ובלעדיה זו שאלה רגילה.</td></tr>
  <tr><td><code>המשפט עם [[מילה]] להסתרה</code></td><td>שאלת השלמה: המילים בסוגריים מרובעים מוסתרות.</td></tr>
  <tr><td><code>… #תגית #עוד</code></td><td>תגיות בסוף השורה.</td></tr>
 </table>
 <p>אפשר לתקן ישר בתצוגה: לוחצים על שאלה, תשובה או מקום, כותבים ו-Enter – והטקסט מימין מתעדכן. ✕ מוציא שורה.</p>
</div></details>"""


def quick_page(did: int, prefs: dict | None = None) -> str:
    from aqt import mw

    from ...core import features
    from ...questions.quickadd import SEPS
    from .. import data

    prefs = prefs or {}
    col = mw.col
    decks = "".join(
        f'<option value="{d.id}" {"selected" if d.id == did else ""}>{E(d.name.replace("::", " › "))}</option>'
        for d in sorted(col.decks.all_names_and_ids(include_filtered=False), key=lambda d: d.name)
        if not data.is_exam_deck(d.name))
    seps = "".join(f'<option value="{E(v, quote=True)}" {"selected" if v == prefs.get("sep") else ""}>{E(t)}</option>'
                   for v, t in SEPS)
    place = ""
    if features.is_active("places"):
        place = ('<label class="pill">מקום לכולן <input id="sl2-qplace" placeholder="(למי שאין מקום)">'
                 '<span id="sl2-place-res" class="ok"></span></label>')
    from ...questions.notetypes import QA_NAME

    models = sorted((m for m in col.models.all() if len(m["flds"]) >= 2 and m.get("type", 0) == 0),
                    key=lambda m: (m["name"] != QA_NAME, m["name"]))
    types = "".join(f'<option value="{m["id"]}" {"selected" if m["id"] == prefs.get("type") else ""}>{E(m["name"])}</option>'
                    for m in models)
    if not any(m["name"] == QA_NAME for m in models):
        types = f'<option value="0">{E(QA_NAME)}</option>' + types
    exam = ""
    if features.is_active("exams"):
        exam = (f'<label class="check"><input type="checkbox" id="sl2-qexam" {"checked" if prefs.get("exam") else ""}> '
                'למבחנים בלבד</label>')
    sample = ("@ יורה דעה פז\nכמה אבות מלאכות יש? – ל״ט\nמי סידר את המשנה? – רבי יהודה הנשיא\n"
              "כמה ימים נברא העולם? | ששה | שבעה | חמשה\nבשר בחלב – מן התורה? | כן | @ יו״ד פז א\n"
              "השבת נקראת [[אות]] בין ישראל לעמים")
    return f"""
<div class="page quickpage">
 <div class="titlerow"><h1>הוספה מהירה מרשימה</h1><span class="grow"></span><span class="ok" id="sl2-qdone"></span>
  <button class="small" data-act="quick-file">{icon("import")} מקובץ…</button></div>
 <p class="muted">מדביקים שאלות מוורד או מאקסל. התצוגה מימין מתעדכנת תוך כדי כתיבה, ואפשר לתקן בה ישירות.</p>
 {HELP}
 <div class="pills">
  <label class="pill">חפיסה <select id="sl2-qdeck">{decks}</select></label>
  {place}
  <label class="pill">מפריד <select id="sl2-qsep">{seps}</select></label>
  <label class="pill">תגיות לכולן <input id="sl2-qtags" value="{E(prefs.get('tags') or '', quote=True)}" placeholder="(לא חובה)"></label>
  <label class="pill">סוג לשאלה ותשובה <select id="sl2-qtype">{types}</select></label>
 </div>
 <div class="quickgrid">
  <textarea id="sl2-qtext" dir="rtl" placeholder="{E(sample, quote=True)}"></textarea>
  <div class="card qprev" id="sl2-qprev"><p class="muted">התצוגה המקדימה תופיע כאן.</p></div>
 </div>
 <div class="actions">{exam}<span id="sl2-qcount" class="muted"></span><span class="grow"></span>
  <button class="primary" data-act="quick-add" id="sl2-qgo" disabled>{icon("plus")} הוספת השאלות <small>Ctrl+Enter</small></button></div>
</div>"""


_DUP = {"collection": "כבר קיימת", "list": "חוזרת ברשימה"}


def _cell(n: int, field: str, text: str) -> str:
    return (f'<span class="ed" contenteditable="true" spellcheck="false" data-row="{n}" data-f="{field}" '
            f'data-orig="{E(text, quote=True)}">{E(text)}</span>')


def preview_html(items: list[dict], skipped: list[dict] | None = None) -> tuple[str, str]:
    """(the table – a box to leave a row out, cells to edit, ✕ to take a row out – and the count line)."""
    skipped = skipped or []
    if not items and not skipped:
        return '<p class="muted">לא זוהו עדיין שאלות.</p>', ""
    trs = []
    for n, it in enumerate(items[:300]):
        if it["cloze"]:
            kind, a = "השלמה", '<span class="muted">(המילים בסוגריים מוסתרות)</span>'
        else:
            kind = "רב ברירה" if it["mc"] else "שאלה ותשובה"
            a = _cell(n, "a", it["a"]) + (f" <small>(+{len(it['wrong'])} מסיחים)</small>" if it["mc"] else "")
        shown = it["place"][2] if it["place"] else it["place_text"]
        cls = "fromheader" if it["place_from"] == "header" else ""
        place = f'<span class="{cls}" title="{"המקום מהכותרת @" if cls else ""}">{_cell(n, "place", shown)}</span>'
        if it["warn"]:
            place += f'<div class="warn">{E(it["warn"])}</div>'
        dup = f'<span class="dup">{_DUP.get(it["dup_kind"], "קיימת")}</span> ' if it["dup"] else ""
        tags = "".join(f'<span class="tagchip">#{E(t)}</span>' for t in it["tags"])
        trs.append(f'<tr class="{"off" if it["dup"] else ""}"><td><input type="checkbox" data-row="{n}" '
                   f'{"" if it["dup"] else "checked"}></td><td>{dup}{_cell(n, "q", it["q"])} {tags}<div class="qkind">{kind}</div></td><td>{a}</td>'
                   f'<td class="muted">{place}</td>'
                   f'<td><button class="qdel" data-act="quick-del" data-row="{n}" title="להוציא את השורה" aria-label="הוצאה">✕</button></td></tr>')
    table = ""
    if items:
        table = (f'<table class="qtable"><tr><th></th><th>שאלה</th><th>תשובה</th><th>מקום</th><th></th></tr>'
                 f'{"".join(trs)}</table>')
        if len(items) > 300:
            table += f'<p class="muted">ועוד {len(items) - 300}…</p>'
    if skipped:
        rows = "".join(f'<li><b>שורה {s["line"] + 1}:</b> <span dir="auto">{E(s["text"][:90])}</span> – {E(s["why"])}</li>'
                       for s in skipped[:30])
        table += f'<div class="qskipped"><b>{len(skipped)} שורות לא זוהו</b> (לא יתווספו):<ul>{rows}</ul></div>'
    mc = sum(1 for it in items if it["mc"])
    cz = sum(1 for it in items if it["cloze"])
    dups = sum(1 for it in items if it["dup"])
    placed = sum(1 for it in items if it["place"])
    bits = ([f"זוהו {len(items)} שאלות"] if items else ["לא זוהו שאלות"]) + ([f"{mc} רב ברירה"] if mc else []) \
        + ([f"{cz} השלמה"] if cz else []) + ([f"{placed} עם מקום"] if placed else []) \
        + ([f"{dups} כבר קיימות או חוזרות (לא יתווספו)"] if dups else []) + ([f"{len(skipped)} שורות לא זוהו"] if skipped else [])
    return table, " · ".join(bits)
