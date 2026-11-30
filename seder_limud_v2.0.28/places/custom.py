"""Personal books: a book you define yourself (name, section in the tree, structure),
shown in the tree like any other book.

The structure is written as an outline – a line per item, indented (two spaces or a
tab) under its parent. A line like "פרק ג" is a numbered item (a small box in the
tree); any other line ("הלכות שמיטה") is a heading. The books are kept in the
collection's config under the key "בור סוד" used, so they sync and survive.
Nothing here depends on Anki.
"""

from __future__ import annotations

import re
from typing import Iterator

from .library import Node

CONFIG_KEY = "seforim_custom_books"
_G = {'א': 1, 'ב': 2, 'ג': 3, 'ד': 4, 'ה': 5, 'ו': 6, 'ז': 7, 'ח': 8, 'ט': 9, 'י': 10, 'כ': 20, 'ל': 30, 'מ': 40,
      'נ': 50, 'ס': 60, 'ע': 70, 'פ': 80, 'צ': 90, 'ק': 100, 'ר': 200, 'ש': 300, 'ת': 400}
_NUM_LINE = re.compile(r"^(\S+)\s+([א-ת\"'״׳]{1,6}|\d{1,4})$")


def is_numeral(tok: str) -> bool:
    """A Hebrew numeral (up to 4 letters in descending order: קפ״ג, י״ד, ט״ו) or digits."""
    t = re.sub("[\"'״׳]", "", tok)
    if t.isdigit():
        return True
    if not t or len(t) > 4 or any(ch not in _G for ch in t):
        return False
    if t.endswith(("טו", "טז")):
        t = t[:-2] + "י"
    vals = [_G[ch] for ch in t]
    return all(a >= b for a, b in zip(vals, vals[1:]))


def short_of(text: str) -> str | None:
    """"פרק ג׳" → "ג׳" (a numbered item). Any other line stays a heading (None)."""
    m = _NUM_LINE.match(text.strip())
    return m.group(2) if m and is_numeral(m.group(2)) else None


def all_keys(tree: list[Node]) -> Iterator[str]:
    for n in tree:
        yield n["k"]
        yield from all_keys(n.get("c", []))


def outline_text(tree: list[Node], depth: int = 0) -> str:
    out = []
    for n in tree:
        out.append("  " * depth + n["f"])
        if n.get("c"):
            out.append(outline_text(n["c"], depth + 1))
    return "\n".join(x for x in out if x)


def parse_outline(text: str, old_tree: list[Node] | None = None) -> list[Node]:
    """Outline → tree. An item that already existed (same name on the same path) keeps
    its key, so its questions stay in place."""
    old: dict[tuple[str, ...], str] = {}

    def index(nodes: list[Node], path: tuple[str, ...]) -> None:
        for n in nodes:
            p = path + (n["f"],)
            old[p] = n["k"]
            index(n.get("c", []), p)

    index(old_tree or [], ())
    counter = max([int(k[1:]) for k in all_keys(old_tree or []) if k[1:].isdigit()] or [0])
    root: Node = {"c": []}
    stack: list[tuple[int, Node, tuple[str, ...]]] = [(-1, root, ())]
    for raw in (text or "").replace("\t", "  ").splitlines():
        if not raw.strip():
            continue
        stripped = raw.lstrip(" -•")
        indent = (len(raw) - len(raw.lstrip(" "))) // 2 + (len(raw.lstrip(" ")) - len(stripped))
        name = " ".join(stripped.split())[:80]
        while stack[-1][0] >= indent:
            stack.pop()
        parent, ppath = stack[-1][1], stack[-1][2]
        path = ppath + (name,)
        key = old.get(path)
        if key is None:
            counter += 1
            key = f"n{counter}"
        node: Node = {"f": name, "k": key}
        s = short_of(name)
        if s:
            node["s"] = s
        parent.setdefault("c", []).append(node)
        stack.append((indent, node, path))
    return root["c"]


def generate(count: int, name: str, sub: int = 0, sub_name: str = "הלכה") -> str:
    """An outline of `count` numbered items, each with `sub` numbered items inside."""
    from ..schedule.hebcal import gematria

    lines = []
    for i in range(1, min(999, count) + 1):
        lines.append(f"{name} {gematria(i)}")
        lines += [f"  {sub_name} {gematria(j)}" for j in range(1, min(200, sub) + 1)]
    return "\n".join(lines)


def index_entry(book: dict) -> dict:
    """A personal book as an entry of the library's index."""
    return {"id": book["id"], "he": book["he"], "full": book["he"], "kind": "custom",
            "sec": book.get("sec") or "custom", "sec_he": book.get("sec_he") or "אישי",
            "grp": book.get("grp") or ("ספרים אישיים" if book.get("sec") not in (None, "", "custom") else ""),
            "alias": []}
