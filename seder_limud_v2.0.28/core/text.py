"""Turning card HTML into short plain text (for lists and tables)."""

from __future__ import annotations

import html
import re

_TAG = re.compile(r"<[^>]+>")


def plain(html_text: str, limit: int = 200) -> str:
    t = re.sub(r"<br\s*/?>|</div>|</p>|</li>", " ", html_text or "", flags=re.I)
    t = re.sub(r"<(style|script)[^>]*>.*?</\1>", " ", t, flags=re.I | re.S)
    t = html.unescape(_TAG.sub("", t))
    t = " ".join(t.split())
    return t[:limit] + ("…" if len(t) > limit else "")
