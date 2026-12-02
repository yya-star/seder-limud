"""Small pieces shared by every page: escaping, data- attributes, icons, a number box."""

from __future__ import annotations

import html
import json
from typing import Any

E = html.escape


def _attrs(**kw: Any) -> str:
    return " ".join(f'data-{k.replace("_", "-")}="{E(str(v), quote=True)}"' for k, v in kw.items())


def picture(body: str, style: str = "") -> str:
    """(2.0.54) A page that only shows – the previews of the design center and of the bar's editor: the home page's CSS
    and the looks, and nothing in it reacts to the mouse."""
    from ...core.qt import addon_url
    from ...theme.palettes import style as looks

    css = "".join(f'<link rel="stylesheet" href="{addon_url(p)}">' for p in ("home/web/home.css", "home/web/designs.css"))
    return (f'<!doctype html><html dir="rtl"><head><meta charset="utf-8">{css}{looks("home")}'
            f'<style>html,body{{margin:0;overflow:hidden}} #sl2, #sl2 *{{pointer-events:none!important}} {style}</style>'
            f'</head><body>{body}</body></html>')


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

