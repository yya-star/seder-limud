"""Finding the note's fields inside the rendered card, so they can be edited there.

Each field's exact HTML is looked for in the card (not inside a tag, with sensible
borders, not overlapping another field) and wrapped in an element marked with the
field's index. No note type or template is changed. Longer fields are placed first,
so a short field can't steal a piece of a longer one. Pure: no Anki here.
"""

from __future__ import annotations

import re

_BLOCK = re.compile(r"<(div|p|br|ul|ol|li|table|h[1-6]|blockquote|hr)\b", re.I)
_SOUND = re.compile(r"\[sound:|\[anki:", re.I)


def _inside_tag(html: str, pos: int) -> bool:
    return html.rfind("<", 0, pos) > html.rfind(">", 0, pos)


def _border(ch: str) -> bool:
    return not ch.isalnum() and ch not in "_\"'="


def find_fields(html: str, values: list[str], skip: set[int] = frozenset()) -> list[tuple[int, int, int]]:
    """[(start, end, field index)] of the fields found in the card's HTML."""
    spans: list[tuple[int, int, int]] = []
    for idx in sorted(range(len(values)), key=lambda i: -len(values[i])):
        val = values[idx]
        if idx in skip or not val.strip() or _SOUND.search(val):
            continue
        start = 0
        while True:
            pos = html.find(val, start)
            if pos < 0:
                break
            end = pos + len(val)
            before = html[pos - 1] if pos > 0 else ">"
            after = html[end] if end < len(html) else "<"
            if (_border(before) and _border(after) and not _inside_tag(html, pos)
                    and not any(not (end <= s or pos >= e) for s, e, _i in spans)):
                spans.append((pos, end, idx))
                break
            start = pos + 1
    return sorted(spans)


def wrap(html: str, values: list[str], skip: set[int] = frozenset()) -> str:
    out, last = [], 0
    for s, e, idx in find_fields(html, values, skip):
        tag = "div" if _BLOCK.search(html[s:e]) else "span"
        out += [html[last:s], f'<{tag} class="slr-f" data-f="{idx}">{html[s:e]}</{tag}>']
        last = e
    out.append(html[last:])
    return "".join(out)
