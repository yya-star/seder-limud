"""Adding many questions at once from a pasted list (from Word, Excel or a text file).

What can be pasted – every line or block is read by itself, so the formats can be mixed:

  שאלה – תשובה            one line; the separator can be a tab (Excel), |, –, or a "?" in the middle
  שאלה | נכונה | שגויה …   three parts or more: multiple choice
  שאלה | תשובה | @ מקום   "@" marks a place in the books (without it, a last part that is a place is taken as one)
  @ יורה דעה פז            a line on its own: the place of the lines that follow, until the next "@"
  שאלה? / א. … ב. … *     a question and its options on the next lines; the right one ends with * or ✓
  ש: … / ת: … / ט: …      labelled lines: question, answer, wrong options (optional)
  המשפט עם [[מילה]]        a sentence with words to hide: a "fill in the blank" question
  … #תגית                  tags at the end of a line
  1. / א. / -              list marks at the start of a line are dropped

A line that can't be read is not lost: it comes back in `skipped` with the reason. Each question knows
which lines of the pasted text it came from (`line`), so the screen can edit it in place or take it out
of the text once it was added. Pure – nothing here needs Anki except notes().
"""

from __future__ import annotations

import html
import re
from typing import Any, Callable

SEPS = [("auto", "אוטומטי"), ("\t", "טאב (מאקסל)"), ("|", "קו |"), (" – ", "מקף –"),
        ("?", "סימן שאלה ?"), ("lines", "שאלה בשורה, תשובה בשורה הבאה")]

_SEPARATORS = ["\t", "|", " – ", " — ", " - ", "?"]
_LIST_MARK = re.compile(r"^\s*(?:\d{1,3}[.)]|[א-ת][.)]|[-•·*])\s+")
_TAGS = re.compile(r"(?:\s+#(?=[^\s#]*\D)[^\s#]+)+\s*$")
_Q_LABEL = re.compile(r"^\s*(?:שאלה|ש|Q)\s*:\s*(.*)$", re.I)
_A_LABEL = re.compile(r"^\s*(?:תשובה|ת|A)\s*:\s*(.*)$", re.I)
_W_LABEL = re.compile(r"^\s*(?:טעות|שגויה|שגוי|מסיח|ט|W)\s*:\s*(.*)$", re.I)
_OPTION = re.compile(r"^\s*(?P<mark>[*✓✔+]\s*)?(?P<bullet>(?:[א-ת]|[A-Da-d]|\d{1,2})[.)]\s*|[-•·]\s+)?(?P<text>.+?)"
                     r"(?P<suffix>\s*(?:\*|✓|✔|\((?:נכון|נכונה)\)))?\s*$")
_CLOZE = re.compile(r"\[\[(.+?)\]\]")


def _h(text: str) -> str:
    return html.escape(text.strip()).replace("\n", "<br>")


# ---------------------------------------------------------------- reading the text


def _split(line: str, sep: str = "auto") -> list[str] | None:
    """One line → its parts (question, answer, …) – None when no separator is in it."""
    for s in ([sep] if sep != "auto" else _SEPARATORS):
        if s == "?":
            if "?" in line[:-1]:
                i = line.index("?")
                parts = [line[: i + 1], line[i + 1:]]
            else:
                continue
        elif s in line:
            # only a tab and "|" make multiple-choice lines
            parts = line.split(s) if s in ("\t", "|") else line.split(s, 1)
        else:
            continue
        parts = [p for p in (x.strip().lstrip(":").strip() for x in parts) if p]
        if len(parts) >= 2:
            return parts
        return None
    return None


def _option(line: str) -> tuple[str, bool] | None:
    """A line that is one option of a multiple-choice question → (text, marked as the right one)."""
    m = _OPTION.match(line)
    if not m or not (m.group("mark") or m.group("bullet")):
        return None
    text = m.group("text").strip()
    if not text or _split(text) is not None:  # a "question – answer" line is not an option
        return None
    return text, bool(m.group("mark") or m.group("suffix"))


def _take_tags(line: str) -> tuple[str, list[str]]:
    m = _TAGS.search(line)
    if not m:
        return line, []
    return line[: m.start()].rstrip(), [t.lstrip("#") for t in m.group(0).split()]


def _starts_row(line: str, sep: str) -> bool:
    """Does this line stand as a question of its own (so it can't be the continuation of a labelled block)?"""
    s = _LIST_MARK.sub("", line, count=1).strip()
    return s.startswith("@") or bool(_CLOZE.search(s)) or _split(_take_tags(s)[0], sep) is not None


def _item(q: str, a: str = "", wrong: list[str] | None = None, *, cloze: bool = False, tags: list[str] | None = None,
          place_text: str = "", line: tuple[int, int] = (0, 0)) -> dict:
    wrong = list(wrong or [])
    return dict(q=q, a=a, wrong=wrong[:5], extra="", mc=bool(wrong) and not cloze, cloze=cloze, tags=list(tags or []),
                place_text=place_text, place=None, place_from="", warn="", dup=False, dup_kind="", line=line)


def _from_parts(parts: list[str], tags: list[str], line: tuple[int, int], resolve: Callable | None) -> dict:
    """The parts of one line; a part starting with "@" – or, in a row of three or more, a last part that reads as
    a place – is the question's place, not an answer."""
    parts = list(parts)
    place_text = ""
    for i, p in enumerate(parts):
        if i >= 1 and p.startswith("@"):
            place_text = p[1:].strip()
            del parts[i]
            break
    else:
        if resolve and len(parts) >= 3 and len(parts[-1]) <= 40:
            hit = resolve(parts[-1])
            if hit and hit[1]:
                place_text = parts.pop()
    if len(parts) < 2:
        parts += [""] * (2 - len(parts))
    return _item(parts[0], parts[1], parts[2:], tags=tags, place_text=place_text, line=line)


def read(text: str, sep: str = "auto", existing: set[str] | None = None, resolve: Callable | None = None
         ) -> tuple[list[dict], list[dict]]:
    """→ (questions, skipped lines). `existing`: normalised questions already in the collection;
    `resolve(text)`: a place in the books → (book, key, label) or None."""
    lines = text.replace("\r\n", "\n").split("\n")
    items: list[dict] = []
    skipped: list[dict] = []
    header = ""
    i = 0
    n = len(lines)

    def skip(at: int, why: str) -> None:
        skipped.append(dict(line=at, text=lines[at].strip(), why=why))

    def add(it: dict) -> None:
        if header and not it["place_text"]:
            it["place_text"], it["place_from"] = header, "header"
        items.append(it)

    if sep == "lines":  # a question line, then its answer lines, a blank line between questions
        block: list[tuple[int, str]] = []
        for k, raw in enumerate(lines + [""]):
            if raw.strip():
                if raw.lstrip().startswith("@") and not block:
                    header = raw.strip().lstrip("@").strip()
                    continue
                block.append((k, raw.strip()))
                continue
            if len(block) >= 2:
                q, rest = _take_tags(block[0][1])
                add(_item(q, "\n".join(x for _k, x in block[1:]), tags=rest, line=(block[0][0], block[-1][0])))
            elif block:
                skip(block[0][0], "חסרה תשובה בשורה הבאה")
            block = []
        return _finish(items, skipped, existing, resolve)

    while i < n:
        raw = lines[i]
        s = raw.strip()
        if not s:
            i += 1
            continue
        if s.startswith("@"):  # the place of what follows
            header = s[1:].strip()
            i += 1
            continue
        qm = _Q_LABEL.match(raw)
        if qm:  # labelled lines
            fields: dict[str, list[str]] = {"q": [qm.group(1).strip()], "a": [], "w": []}
            cur, j = "q", i + 1
            while j < n and lines[j].strip() and not _Q_LABEL.match(lines[j]) and not _starts_row(lines[j], sep):
                am, wm = _A_LABEL.match(lines[j]), _W_LABEL.match(lines[j])
                if am or wm:
                    cur = "a" if am else "w"
                    fields[cur].append((am or wm).group(1).strip())
                elif fields[cur]:  # a line without a label goes on with the field before it
                    fields[cur][-1] += "\n" + lines[j].strip()
                else:
                    fields[cur].append(lines[j].strip())
                j += 1
            qtext, tags = _take_tags(" ".join(fields["q"]).strip())
            answer = "\n".join(x for x in fields["a"] if x)
            if answer:
                add(_item(qtext, answer, [x for x in fields["w"] if x], tags=tags, line=(i, j - 1)))
            else:
                skip(i, "חסרה תשובה (ת: …)")
            i = j
            continue
        line, tags = _take_tags(_LIST_MARK.sub("", raw, count=1).strip())
        if _split(line, sep) is None and not _CLOZE.search(line):  # a question with its options below
            opts, j = [], i + 1
            while j < n and lines[j].strip() and _option(lines[j]):
                opts.append(_option(lines[j]))
                j += 1
            if len(opts) >= 2:
                right = next((k for k, (_t, mark) in enumerate(opts) if mark), None)
                if right is None:
                    skip(i, "לא סומנה התשובה הנכונה – הוסיפו * בסוף האפשרות הנכונה")
                else:
                    texts = [t for t, _m in opts]
                    add(_item(line, texts[right], texts[:right] + texts[right + 1:], tags=tags, line=(i, j - 1)))
                i = j
                continue
        if _CLOZE.search(line):
            add(_item(line, cloze=True, tags=tags, line=(i, i)))
            i += 1
            continue
        parts = _split(line, sep)
        if parts:
            it = _from_parts(parts, tags, (i, i), resolve)
            if it["a"]:
                add(it)
            else:
                skip(i, "חסרה תשובה")
        else:
            skip(i, "אין מפריד בין השאלה לתשובה (– או | או טאב)")
        i += 1
    return _finish(items, skipped, existing, resolve)


def _finish(items: list[dict], skipped: list[dict], existing: set[str] | None, resolve: Callable | None
            ) -> tuple[list[dict], list[dict]]:
    """Places resolved, questions already in the collection (or twice in the list) marked."""
    seen: set[str] = set()
    for it in items:
        if it["place_text"] and resolve:
            hit = resolve(it["place_text"])
            if hit and hit[1]:
                it["place"] = hit
                it["place_from"] = it["place_from"] or "row"
            else:
                it["warn"] = f"המקום \"{it['place_text']}\" לא זוהה"
        key = normal(it["q"])
        if existing and key in existing:
            it["dup"], it["dup_kind"] = True, "collection"
        elif key in seen:
            it["dup"], it["dup_kind"] = True, "list"
        seen.add(key)
    return items, skipped


# ---------------------------------------------------------------- the old entry points (rows of parts)


def parse(text: str, sep: str = "auto") -> list[list[str]]:
    """[[question, answer, (wrong…)]] – kept for callers that only want the parts."""
    items, _skipped = read(text, sep)
    return [[it["q"], it["a"], *it["wrong"]] for it in items if not it["cloze"]]


def normal(text: str) -> str:
    """A question's text for comparing (no marks, spaces or punctuation differences)."""
    t = re.sub(r"<[^>]+>", " ", html.unescape(text or ""))
    t = re.sub(r"[֑-ׇ]", "", t)  # niqqud / te'amim
    return " ".join(re.sub(r"[^\w\s]", " ", t).split()).lower()


def analyze(rows: list[list[str]], existing: set[str] | None = None, resolve: Any = None) -> list[dict]:
    """Rows of parts → questions (see read()). A last part that reads as a place is the row's place."""
    items = [_from_parts([p for p in parts if p] if len(parts) > 2 else list(parts), [], (k, k), resolve)
             for k, parts in enumerate(rows)]
    return _finish(items, [], existing, resolve)[0]


def existing_questions(col: Any) -> set[str]:
    """The first field of every note, normalised (for "already in the collection")."""
    return {normal((flds or "").split("\x1f")[0]) for flds, in col.db.all("select flds from notes")}


# ---------------------------------------------------------------- editing the text from the table


def to_line(it: dict) -> str:
    """One question as one line the reader understands (what the table writes back after an edit)."""
    clean = lambda s: " ".join(str(s).replace("|", "/").split())
    if it["cloze"]:
        out = clean(it["q"])
    else:
        out = " | ".join(clean(x) for x in [it["q"], it["a"], *it["wrong"]])
    if it["place_text"] and it["place_from"] != "header":
        out += " | @ " + clean(it["place_text"])
    return out + "".join(" #" + t for t in it["tags"])


def edit(text: str, sep: str, row: int, field: str, value: str, existing: set[str] | None = None,
         resolve: Callable | None = None) -> str:
    """The text after one cell of the table was changed (field q / a / place) or the row was taken out (del)."""
    items, _ = read(text, sep, existing, resolve)
    if not 0 <= row < len(items):
        return text
    it = items[row]
    lines = text.replace("\r\n", "\n").split("\n")
    a, b = it["line"]
    value = " ".join(value.split())
    if field == "del":
        new: list[str] = []
    else:
        if field == "q":
            it["q"] = value
        elif field == "a":
            it["a"] = value
        elif field == "place":
            it["place_text"], it["place_from"] = value, "row"
        new = [to_line(it)] if (it["q"] and (it["a"] or it["cloze"])) else []
    lines[a:b + 1] = new
    return "\n".join(lines)


def without(text: str, items: list[dict]) -> str:
    """The text with the lines of these questions taken out (what is left after adding them)."""
    lines = text.replace("\r\n", "\n").split("\n")
    drop = {k for it in items for k in range(it["line"][0], it["line"][1] + 1)}
    kept = [ln for k, ln in enumerate(lines) if k not in drop]
    out: list[str] = []
    for ln in kept:  # no run of blank lines, no blank line at the start
        if ln.strip() or (out and out[-1].strip()):
            out.append(ln)
    while out and not out[-1].strip():
        out.pop()
    return "\n".join(out)


def cloze_text(text: str) -> str:
    """"המשפט עם [[מילה]] ועוד [[אחת]]" → "…{{c1::מילה}}…{{c2::אחת}}" (each blank its own card)."""
    n = 0

    def sub(m: re.Match) -> str:
        nonlocal n
        n += 1
        return "{{c%d::%s}}" % (n, m.group(1))

    return _CLOZE.sub(sub, text)


# ---------------------------------------------------------------- from a file


def from_file(name: str, raw: bytes) -> str:
    """The text of a list file: .txt / .md as they are, .csv / .tsv as "שאלה | תשובה | …" lines.
    Encodings tried: UTF-8 (with or without BOM), UTF-16, Windows Hebrew."""
    import csv
    import io

    text = None
    for enc in ("utf-8-sig", "utf-16", "cp1255"):
        try:
            text = raw.decode(enc)
            break
        except (UnicodeDecodeError, UnicodeError):
            continue
    text = (text if text is not None else raw.decode("utf-8", "replace")).replace("\r\n", "\n")
    if name.lower().endswith((".csv", ".tsv")):
        try:
            dialect = csv.Sniffer().sniff(text[:4096], delimiters=",;\t")
        except csv.Error:
            dialect = csv.excel_tab if name.lower().endswith(".tsv") else csv.excel
        rows = [[c.strip() for c in row if c.strip()] for row in csv.reader(io.StringIO(text), dialect)]
        text = "\n".join(" | ".join(r) for r in rows if r)
    return text.strip("\n")


# ---------------------------------------------------------------- the notes


def notes(items: list[dict], tags: list[str], qa_model: dict | None = None,
          default_place: tuple[str, str] | None = None) -> list[Any]:
    """New (not yet added) notes: question & answer (in qa_model, or the add-on's own), multiple choice,
    or fill in the blank. A question's place becomes its place tag; `default_place` is for those without."""
    from aqt import mw

    from ..places import tags as ptags
    from ..core.notetypes import F_CORRECT, F_Q, F_WRONG, ensure_cloze_model, ensure_model, ensure_qa_model

    qa = qa_model or ensure_qa_model()
    mc = ensure_model() if any(it["mc"] for it in items) else None
    cz = ensure_cloze_model() if any(it["cloze"] for it in items) else None
    out = []
    for it in items:
        if it["cloze"] and cz:
            note = mw.col.new_note(cz)
            note.fields[0] = _h(cloze_text(it["q"]))
        elif it["mc"] and mc:
            note = mw.col.new_note(mc)
            note[F_Q] = _h(it["q"])
            note[F_CORRECT] = _h(it["a"])
            for f, w in zip(F_WRONG, it["wrong"]):
                note[f] = _h(w)
        else:
            note = mw.col.new_note(qa)
            note.fields[0] = _h(it["q"])
            if len(note.fields) > 1:
                note.fields[1] = _h(" ".join(x for x in (it["a"], it["extra"]) if x))
        place = it["place"] or default_place
        note.tags = list(tags) + list(it["tags"]) + ([ptags.make_tag(place[0], place[1])] if place else [])
        out.append(note)
    return out
