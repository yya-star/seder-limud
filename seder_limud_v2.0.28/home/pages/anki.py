"""The "אנקי" page: the buttons of Anki's own top and bottom bars, in one place."""

from __future__ import annotations

from .common import E, icon


def anki_page() -> str:
    from ..toolbar import BUTTONS

    tiles = "".join(f'<button class="tile" data-act="{a}" title="{E(tip, quote=True)}">{icon(ic)} {E(text)}</button>'
                    for a, text, ic, tip in BUTTONS)
    return f"""
<div class="page ankipage">
 <h1>אנקי</h1>
 <p class="muted">הכפתורים של אנקי עצמו – מהסרגל העליון ומהסרגל התחתון. (אפשר להחזיר את הסרגל העליון בהגדרות ← כפתורים ותפריטים.)</p>
 <div class="tiles">{tiles}</div>
</div>"""
