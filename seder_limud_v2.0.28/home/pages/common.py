"""Small pieces shared by every page: escaping, data- attributes, icons, a number box."""

from __future__ import annotations

import html
import json
from typing import Any

E = html.escape


def _attrs(**kw: Any) -> str:
    return " ".join(f'data-{k.replace("_", "-")}="{E(str(v), quote=True)}"' for k, v in kw.items())


def icon(name: str) -> str:
    """Small line icons (same look on every computer, unlike emoji) – core/icons.py."""
    from ...core.icons import svg

    return svg(name)


def _stat(value: Any, text: str, cls: str = "") -> str:
    return f'<div class="stat {cls}"><b>{E(str(value))}</b><span>{E(text)}</span></div>'


def _badges(due: int, new: int) -> str:
    return (f'<span class="badges">{f"<b class=due title=לחזרה>{due}</b>" if due else ""}'
            f'{f"<b class=new title=חדשות>{new}</b>" if new else ""}</span>')


def js_call(fn: str, *args: Any) -> str:
    # window.SL2 && …: a call that arrives while the page is still loading is skipped (the page draws itself)
    return f"window.SL2 && SL2.{fn}({', '.join(json.dumps(a, ensure_ascii=False) for a in args)});"

