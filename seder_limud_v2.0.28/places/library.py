"""The books and their structure, and finding a place from text.

    lib = Library(trees_dir)
    lib.resolve("יו״ד צב א")        → ("shulchan_arukh_yoreh_de_ah", "92:1", "שולחן ערוך, יורה דעה סימן צ״ב סעיף א׳")
    lib.resolve("קידושין מא ע״ב")   → ("kiddushin", "41b", "קידושין דף מ״א ע״ב")
    lib.resolve("יו״ד פז א-ב")      → a range: key "87:1..87:2"
    lib.find_in_text("כמבואר ביו״ד סי׳ צב ס״ג")  → places mentioned inside free text

Data: web/trees/index.json lists the books; web/trees/<section>.json holds their
trees (loaded only when a book is used). A tree node is {"f": full name, "k": key,
"s": short name (a numbered item), "c": children}. Book structure comes from
Sefaria-Export. Personal books (see custom.py) are added with add_custom().

Nothing here depends on Anki. The behaviour is checked against "בור סוד" 3.6.1 by
the tests, input by input.
"""

from __future__ import annotations

import html
import json
import os
import re
from typing import Callable

Node = dict
Hit = tuple  # (book id, key, label)

_G = {'א': 1, 'ב': 2, 'ג': 3, 'ד': 4, 'ה': 5, 'ו': 6, 'ז': 7, 'ח': 8, 'ט': 9, 'י': 10, 'כ': 20, 'ך': 20, 'ל': 30,
      'מ': 40, 'ם': 40, 'נ': 50, 'ן': 50, 'ס': 60, 'ע': 70, 'פ': 80, 'ף': 80, 'צ': 90, 'ץ': 90, 'ק': 100, 'ר': 200,
      'ש': 300, 'ת': 400}
_QUOTES = re.compile("[\"'״׳`]")
# words that only say what kind of number follows ("סימן", "דף" …) – dropped when reading a place
FILLER = {"דף", "פרק", "סימן", "סי", "סעיף", "סעי", "ס", "פסוק", "משנה", "מסכת", "עמוד", "סק", "סעיפים", "סימנים",
          "דפים", "הלכה", "הל", "בסימן", "בסעיף", "בדף", "שם", "סע", "סיק", "פס", "פרשת"}
RANGE_SEP = ".."  # a range of places: "87:1..87:2" = סעיפים א–ב
TALMUD = ("talmud", "bavli")
# words that start the inner part of a place (inside a siman / daf) – for grouping
_INNER = ("סעיף", "ע״א", "ע״ב", "הלכה", "משנה", "פסוק")


# ---------------------------------------------------------------- small pure helpers


def is_range(key: str) -> bool:
    return RANGE_SEP in (key or "")


def split_range(key: str) -> tuple[str, str]:
    a, _sep, b = (key or "").partition(RANGE_SEP)
    return a, b


def norm(s: str) -> str:
    """Without quotes, dashes and commas; single spaces."""
    s = _QUOTES.sub("", s or "").replace("-", " ").replace(",", " ")
    return " ".join(s.split())


def num(word: str) -> int:
    """A Hebrew numeral or digits → int; 0 if it isn't a number."""
    w = _QUOTES.sub("", word)
    if w.isdigit():
        return int(w)
    n = 0
    for ch in w:
        if ch not in _G:
            return 0
        n += _G[ch]
    return n


def _walk_find(nodes: list[Node], pred: Callable[[Node], bool]) -> list[Node] | None:
    """The path (list of nodes from the top) to the first node matching pred, depth first."""
    for x in nodes:
        if pred(x):
            return [x]
        sub = _walk_find(x.get("c", []), pred)
        if sub:
            return [x] + sub
    return None


# ---------------------------------------------------------------- the library


class Library:
    def __init__(self, trees_dir: str) -> None:
        self.dir = trees_dir
        with open(os.path.join(trees_dir, "index.json"), encoding="utf-8") as f:
            self.index: list[dict] = json.load(f)
        self.books: dict[str, dict] = {b["id"]: b for b in self.index}
        self._sections: dict[str, dict] = {}
        self._custom: dict[str, list[Node]] = {}
        self._described: dict[str, dict[str, tuple[str, tuple]]] = {}
        self.last_fuzzy: tuple[str, str] | None = None
        self.names: list[tuple[str, dict]] = []  # (normalised name, book), longest first
        for b in self.index:
            names = {b["full"], *b.get("alias", [])}
            if b.get("kind") != "yerushalmi":  # "ברכות" alone is Bavli; Yerushalmi needs "ירושלמי ברכות"
                names.add(b["he"])
            if b["sec"] == "sa":
                names |= {"שו״ע " + n for n in list(names)} | {"שולחן ערוך " + b["he"]}
            self.names += [(norm(n), b) for n in names if norm(n)]
        self._sort_names()

    def _sort_names(self) -> None:
        self.names.sort(key=lambda x: -len(x[0]))

    # ---- books

    def add_custom(self, entries_and_trees: list[tuple[dict, list[Node]]]) -> None:
        """Personal books: [(index entry, tree)]."""
        for entry, tree in entries_and_trees:
            self.index.append(entry)
            self.books[entry["id"]] = entry
            self._custom[entry["id"]] = tree
            self._described.pop(entry["id"], None)
            if norm(entry["full"]):
                self.names.append((norm(entry["full"]), entry))
        self._sort_names()

    def learn(self, alias: str, book_id: str) -> None:
        """An abbreviation of yours for a book ("יד" = יורה דעה) – recognised from now on."""
        a = norm(alias)
        if a and book_id in self.books and not any(n == a for n, _b in self.names):
            self.names.append((a, self.books[book_id]))
            self._sort_names()

    def tree(self, book_id: str) -> list[Node]:
        if book_id in self._custom:
            return self._custom[book_id]
        sec = self.books[book_id]["sec"]
        if sec not in self._sections:
            with open(os.path.join(self.dir, sec + ".json"), encoding="utf-8") as f:
                self._sections[sec] = json.load(f)
        return self._sections[sec][book_id]["tree"]

    def path(self, book_id: str, key: str) -> list[Node] | None:
        return _walk_find(self.tree(book_id), lambda x: x["k"] == key)

    # ---- describing a key

    def describe(self, book_id: str, key: str) -> tuple[str, tuple] | None:
        """(the place's name without the book, its order in the tree) or None."""
        if book_id not in self.books:
            return None
        if is_range(key):
            return self._describe_range(book_id, key)
        if book_id not in self._described:
            musar = self.books[book_id].get("kind") == "musar"
            m: dict[str, tuple[str, tuple]] = {}

            def walk(nodes: list[Node], acc: list[Node], order: tuple) -> None:
                for i, x in enumerate(nodes):
                    a, o = acc + [x], order + (i,)
                    if x["k"] not in m:
                        # a level is named when it is numbered ("s"), is the place itself, or in musar books
                        parts = [n["f"] for j, n in enumerate(a) if n.get("s") or j == len(a) - 1 or musar]
                        m[x["k"]] = (" ".join(parts), o)
                    walk(x.get("c", []), a, o)

            walk(self.tree(book_id), [], ())
            self._described[book_id] = m
        return self._described[book_id].get(key)

    def _describe_range(self, book_id: str, key: str) -> tuple[str, tuple] | None:
        a, b = split_range(key)
        da, db = self.describe(book_id, a), self.describe(book_id, b)
        if not da or not db:
            return None
        pa, pb = da[0].split(), db[0].split()
        i = 0
        while i < min(len(pa), len(pb)) and pa[i] == pb[i]:
            i += 1
        tail = " ".join(pb[i:]) or db[0]
        for w in ("סעיף", "פסוק", "הלכה", "משנה", "סימן", "דף"):  # "סעיף א׳–ב׳", not "סעיף א׳–סעיף ב׳"
            if tail.startswith(w + " ") and w in pa:
                tail = tail[len(w) + 1:]
        return da[0] + "–" + tail, da[1]

    def label(self, book: dict, path: list[Node]) -> str:
        parts = [book["full"]]
        for i, n in enumerate(path):
            if n.get("s") or i == len(path) - 1 or book.get("kind") == "musar":
                parts.append(n["f"])
        return " ".join(parts)

    def place_label(self, book_id: str, key: str) -> str:
        """"שולחן ערוך, יורה דעה סימן צ״ב סעיף א׳" – the book and the place."""
        b = self.books.get(book_id, {})
        d = self.describe(book_id, key) if key else None
        return (b.get("full", "") + (" " + d[0] if d else "")).strip()

    def expand(self, book_id: str, key: str) -> list[str]:
        """The keys of a place: [key]; for a range, every place from the first to the last at that level."""
        if not is_range(key):
            return [key]
        a, b = split_range(key)
        pa = self.path(book_id, a)
        if not pa:
            return [a]
        siblings = pa[-2].get("c", []) if len(pa) > 1 else self.tree(book_id)
        keys = [x["k"] for x in siblings]
        if a in keys and b in keys and keys.index(b) >= keys.index(a):
            return keys[keys.index(a):keys.index(b) + 1]
        # the two ends sit under different parents (e.g. יו״ד פ״ז in הלכות בשר בחלב and ק״י in הלכות
        # תערובות): every place at the same depth between them, in the tree's order
        depth = len(pa)
        flat: list[str] = []

        def walk(nodes: list[Node], d: int) -> None:
            for n in nodes:
                if d == depth:
                    flat.append(n["k"])
                else:
                    walk(n.get("c", []), d + 1)

        walk(self.tree(book_id), 1)
        flat = list(dict.fromkeys(flat))
        if a in flat and b in flat and flat.index(b) >= flat.index(a):
            return flat[flat.index(a):flat.index(b) + 1]
        return [a, b]

    def keys_under(self, book_id: str, key: str) -> set[str]:
        """Every key in the subtree of a node (the node included). "" = the whole book."""
        out: set[str] = set()

        def walk(nodes: list[Node], inside: bool) -> None:
            for n in nodes:
                hit = inside or n.get("k") == key
                if hit:
                    out.add(n.get("k"))
                walk(n.get("c", []), hit)

        walk(self.tree(book_id), not key)
        if key:
            out.add(key)
        return out

    def group_of(self, book_id: str, key: str) -> tuple[str, str]:
        """(group key, group name): the siman / daf / chapter a place belongs to."""
        d = self.describe(book_id, key)
        words = (d[0] if d else key).split()
        cut = next((i for i, w in enumerate(words) if i > 0 and w in _INNER), len(words))
        name = " ".join(words[:cut]) or key
        gkey = re.split(r"[:_]", key)[0]
        m = re.match(r"^(\d+)[ab]$", gkey)  # a daf: 66a / 66b → 66
        return (m.group(1) if m else gkey), name

    # ---- reading text

    def find_book(self, text: str) -> tuple[dict | None, str]:
        """(book, the rest of the text). The book's name (or alias) must start the text;
        otherwise the first word is tried as an abbreviation whose letters appear in
        order in a one-word name ("יד" ~ "יוד")."""
        t = norm(text)
        self.last_fuzzy = None
        for n, b in self.names:
            if t == n or t.startswith(n + " "):
                return b, t[len(n):].strip()
        first, _sp, rest = t.partition(" ")
        if len(first) >= 2:
            best = None
            for n, b in self.names:
                if " " in n or len(n) > 12 or n[0] != first[0]:
                    continue
                it = iter(n)
                if all(ch in it for ch in first) and (best is None or len(n) < len(best[0])):
                    best = (n, b)
            if best:
                self.last_fuzzy = (first, best[1]["id"])
                return best[1], rest.strip()
        return None, t

    def resolve(self, text: str) -> Hit | None:
        """Text → (book id, key, full label) or None. Ranges too: "יו״ד פז א-ב"."""
        raw = _QUOTES.sub("", text or "").strip()
        m = re.match(r"^(.*\S)\s*[-–]\s*([א-ת]{1,4}|\d{1,3})\s*([.:]|עא|עב)?$", raw)
        if m and " " in m.group(1).strip():
            hit = self._resolve_range(m.group(1), m.group(2), m.group(3) or "")
            if hit:
                return hit
        return self._resolve_one(text)

    def resolve_loose(self, text: str) -> Hit | None:
        """resolve(), and if it finds no exact place, the ways people also write Mishnah:
        "משניות ברכות…", "מסכת ברכות פרק ב משנה ג", "ברכות א:ב", "פאה א א" (a tractate and
        two numbers, which can only be a Mishnah)."""
        hit = self.resolve(text)
        if hit and hit[1]:
            return hit
        for v in loose_variants(text):
            h = self.resolve(v)
            if h and h[1]:
                return h
        return hit

    def _resolve_range(self, first: str, last_num: str, amud: str) -> Hit | None:
        start = self._resolve_one(first)
        if not (start and start[1]):
            return None
        parts = first.split()
        end = self._resolve_one(" ".join(parts[:-1] + [last_num + amud]))
        if (not end or end[0] != start[0]) and start[0] and self.books[start[0]]["kind"] in TALMUD:
            end = self._resolve_one(" ".join(parts[:-1] + [last_num]))
        if end and end[0] == start[0] and end[1] and end[1] != start[1]:
            key = start[1] + RANGE_SEP + end[1]
            if len(self.expand(start[0], key)) > 1:
                d = self.describe(start[0], key)
                return start[0], key, self.books[start[0]]["full"] + " " + d[0] if d else start[2]
        return None

    def _numbers(self, book: dict, rest: str) -> tuple[list[int], str | None]:
        """The numbers in the rest of a place ("צב א" → [92, 1]) and the amud ("a"/"b")."""
        words = [w for w in rest.split() if w not in FILLER]
        if book["kind"] in ("rambam", "mishnah", "yerushalmi"):  # "פ״ב ה״א" = פרק ב הלכה א
            words = [w[1:] if len(w) in (2, 3) and w[0] in "פהמ" and num(w[1:]) else w for w in words]
        if words and words[0] in ("רס", "ריש", "ראש"):  # ר״ס ש״ח = the beginning of siman ש״ח = סעיף א
            words = words[1:] + ["א"]
        words = ["א" if w in ("רס", "ריש", "ראש") else w for w in words]
        split: list[str] = []
        for w in words:
            split += [w[:-1], w[-1]] if len(w) > 1 and w[-1] in ".:" else [w]
        amud, nums = None, []
        for w in split:
            if w in ("עא", "."):
                amud = "a"
            elif w in ("עב", ":"):
                amud = "b"
            else:
                nums.append(num(w))
        return nums, amud

    def _custom_path(self, book: dict, nums: list[int]) -> list[Node] | None:
        """In a personal book keys are internal, so look for the numbers in the
        short names ("פרק ג" = 3), level by level."""
        nodes, acc = self.tree(book["id"]), []
        for n in nums[:3]:
            hit = _walk_find_numbered(nodes, n)
            if not hit:
                return None
            acc += hit
            nodes = hit[-1].get("c", [])
        return acc or None

    def _resolve_one(self, text: str) -> Hit | None:
        book, rest = self.find_book(text)
        if not book:
            return None
        if not rest:
            return book["id"], "", book["full"]
        nums, amud = self._numbers(book, rest)
        path = None
        if nums and all(nums):
            if book["kind"] == "custom":
                path = self._custom_path(book, nums)
            else:
                key = f"{nums[0]}{amud or ''}" if book["kind"] in TALMUD else ":".join(str(n) for n in nums[:2])
                path = self.path(book["id"], key)
        if path is None and book["id"] == "shulchan_arukh_yoreh_de_ah" and nums and nums[0] == 169:
            path = self.path(book["id"], "168")  # קס״ח–קס״ט are one siman
        if path is None:  # the name of a topic / parasha / chapter, e.g. "הלכות שבת"
            want = norm(rest)
            path = _walk_find(self.tree(book["id"]), lambda x: not x.get("s") and bool(want) and want in norm(x["f"]))
        if path is None:
            return None
        return book["id"], path[-1]["k"], self.label(book, path)

    def find_source(self, text: str) -> Hit | None:
        """The place a source field points to – also with extra words around it ("ראה בזה בשו״ע יו״ד סי׳ צב
        ס״ג ובנו״כ") and with other separators than spaces ("יו״ד,צב,ג", "ברכות/ב.", "שו\"ע-או\"ח-א"). An exact
        place first, then the first place found inside the text; None if there is none (a whole book alone
        is not a place)."""
        raw = re.sub(r"<[^>]+>", " ", html.unescape(text or ""))
        raw = re.sub(r"[֑-ׇ]", "", raw)  # nikud and te'amim
        # separators → spaces; ':' and '.' stay where they mark a daf / amud or "א:ב" (between two numbers)
        clean = re.sub(r"[,;|/\\()\[\]{}_–—]+", " ", raw)
        clean = re.sub(r"(?<![א-ת\d])[.:](?![א-ת\d])", " ", clean)
        clean = re.sub(r":(?=\s|$)", " ", clean)  # "מקור: …"
        clean = re.sub(r"(?<=[א-ת])-(?=[א-ת])", " ", clean)  # שו"ע-או"ח-א
        clean = " ".join(clean.split())
        spaced = re.sub(r"(?<=[א-ת\d]):(?=[א-ת\d])", " ", clean)  # "א:ב" → "א ב" inside a longer text
        for candidate in (clean, raw.strip()):
            if not candidate:
                continue
            hit = self.resolve_loose(candidate)
            if hit and hit[1]:
                return hit
        for candidate in (clean, spaced, raw):
            for hit in self.find_in_text(candidate, limit=3):
                if hit[1]:
                    return hit
        return None

    def find_in_text(self, text: str, limit: int = 3) -> list[Hit]:
        """Places mentioned in free text ("כמבואר ביו״ד סי׳ צב ס״ג"), in order. For every
        book name found in the text, the 1–4 words after it are tried, longest first."""
        t = re.sub(r"<[^>]+>", " ", html.unescape(text or ""))
        t = re.sub(r"[֑-ׇ]", "", t)  # nikud and te'amim
        words = ["הלכות" if w == "הל" else w for w in norm(t).split()]
        found: list[Hit] = []
        seen: set[tuple[str, str]] = set()
        i = 0
        while i < len(words) and len(found) < limit:
            hit = self._hit_at(words, i)
            if hit:
                r, nxt = hit
                if (r[0], r[1]) not in seen:
                    seen.add((r[0], r[1]))
                    found.append(r)
                i = nxt
            else:
                i += 1
        return found

    def _hit_at(self, words: list[str], i: int) -> tuple[Hit, int] | None:
        for n, b in self.names:
            nw = n.split()
            if len(n) < 3 and len(nw) == 1 and b.get("kind") not in TALMUD:
                continue  # very short names (except tractates) only in an explicit context
            w0 = words[i]
            # the name itself, or with a one-letter prefix (ו/ה/ב/ל/מ/ש/ד): "ביו״ד"
            if w0 != nw[0] and not (len(w0) == len(nw[0]) + 1 and w0[0] in "והבלמשד" and w0[1:] == nw[0]):
                continue
            if words[i + 1:i + len(nw)] != nw[1:]:
                continue
            j = i + len(nw)
            for k in range(4, 0, -1):
                tail = words[j:j + k]
                if not tail or not any(num(x.strip(".:")) or x in (".", ":") for x in tail):
                    continue
                r = self.resolve(n + " " + " ".join(tail))
                if r and r[1]:
                    return r, j + k
        return None


def _walk_find_numbered(nodes: list[Node], n: int) -> list[Node] | None:
    """The path to the first numbered node whose short name is n, looking inside
    unnumbered (title) nodes but not inside numbered ones."""
    for x in nodes:
        if x.get("s") and num(x["s"]) == n:
            return [x]
        if not x.get("s") and "c" in x:
            sub = _walk_find_numbered(x["c"], n)
            if sub:
                return [x] + sub
    return None


def book_display(b: dict) -> tuple[str, str]:
    """(short, full) name of a book for lists: ("יו״ד", "שו״ע יורה דעה")."""
    if b.get("kind") == "shulchan_arukh":
        al = [a for a in b.get("alias", []) if "״" in a and len(a) <= 5]
        return (al[0] if al else b["he"]), "שו״ע " + b["he"]
    return b["he"], b.get("full") or b["he"]


def short_label(lib: Library, book_id: str, key: str) -> str:
    """"יו״ד · צ״ב א׳" – compact, for tables."""
    b = lib.books.get(book_id)
    if not b:
        return ""
    d = lib.describe(book_id, key)
    out: list[str] = []
    for w in (d[0] if d else key).split():
        if w in {"סימן", "סעיף", "פרק", "הלכה", "משנה", "פסוק", "דף"}:
            continue
        if w == "ע״א" and out:
            out[-1] += "."
        elif w == "ע״ב" and out:
            out[-1] += ":"
        else:
            out.append(w)
    return book_display(b)[0] + " · " + " ".join(out)



# ---------------------------------------------------------------- a place from a deck's name
# the first word of a deck name (after the parent deck) → a part of the Shulchan Aruch, and maybe a topic
_DECK_PARTS = [
    ("איסור והיתר", "יו״ד", ""), ("יורה דעה", "יו״ד", ""), ("יו״ד", "יו״ד", ""),
    ("נדה", "יו״ד", "הלכות נדה"), ("שבת", "או״ח", "הלכות שבת"), ("אורח חיים", "או״ח", ""),
    ("או״ח", "או״ח", ""), ("אבן העזר", "אה״ע", ""), ("אה״ע", "אה״ע", ""), ("חושן משפט", "חו״מ", ""),
    ("חו״מ", "חו״מ", ""),
]


def suggest(lib: Library, deck_name: str, parent: str = "") -> tuple[str, str]:
    """(place text, certainty) suggested by a deck's name, or ("", "").
    certainty "sure" = a full place from the deck; "topic" = only a topic."""
    parts = [p for p in deck_name.split("::") if p]
    if parent and parts and norm(parts[0]) == norm(parent):
        parts = parts[1:]
    if not parts:
        return "", ""
    first = norm(parts[0])
    for name, part, topic in _DECK_PARTS:
        if first != norm(name):
            continue
        nums = []
        for p in parts[1:]:
            words = [w for w in norm(p).split() if w not in FILLER]
            if len(words) == 1 and num(words[0]):
                nums.append(words[0])
            else:
                break
        if nums:
            text = f"{part} {' '.join(nums)}"
            if lib.resolve(text):
                return text, "sure"
        return (f"{part} {topic}", "topic") if topic else (part, "topic")
    direct = " ".join(parts)  # maybe the deck's name is itself a place ("קידושין::מ״א")
    if lib.resolve(direct):
        return direct, "sure"
    return "", ""


def loose_variants(text: str) -> list[str]:
    """Other spellings of a place to try (pure): Mishnah wordings, "א:ב", "מסכת"."""
    t = " ".join((text or "").replace("׳", "'").replace("״", '"').split())
    if not t:
        return []
    t = re.sub(r"\bמשניות\b", "משנה", t)
    t = re.sub(r"\bמסכת(ות)?\s+", "", t)
    t = re.sub(r"(?<=\S):(?=\S)", " ", t)  # "א:ב" → "א ב"
    t = re.sub(r"\s+(עד|ועד)\s+", " - ", t)  # "פז עד קי" → "פז - קי"
    m = re.search(r"\bפרק\s+(\S+)\s+משנה\s+(\S+)", t)
    if m:
        t = (t[:m.start()] + f"{m.group(1)} {m.group(2)}" + t[m.end():]).strip()
        if not t.startswith("משנה "):
            t = "משנה " + t
    t = re.sub(r"\bפרק\s+", "", t) if t.startswith("משנה ") else t
    out = [t]
    if not t.startswith("משנה "):
        out.append("משנה " + t)
    return [x for x in dict.fromkeys(out) if x != text]
