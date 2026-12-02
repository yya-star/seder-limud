"""The "אנקי" page: the buttons of Anki's own top and bottom bars, in one place (the list: home/bar.py)."""

from __future__ import annotations

from .common import E, icon


def anki_page() -> str:
    from ..bar import ACTIONS, ANKI_KEYS

    def tile(k: str) -> str:
        a = ACTIONS[k]
        attrs = " ".join(f'data-{n}="{E(str(v), quote=True)}"' for n, v in a.cmd.items() if n != "a")
        return (f'<button class="tile" data-act="{a.cmd["a"]}" {attrs} title="{E(a.tip, quote=True)}">'
                f'{icon(a.icon)} {E(a.title)}</button>')

    return f"""
<div class="page ankipage">
 <h1>אנקי</h1>
 <p class="muted">הכפתורים של אנקי עצמו – מהסרגל העליון ומהסרגל התחתון. (אפשר להחזיר את הסרגל העליון בהגדרות ← כפתורים ותפריטים.)</p>
 <div class="tiles">{"".join(tile(k) for k in ANKI_KEYS)}</div>
</div>"""
