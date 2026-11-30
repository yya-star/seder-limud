"""The first time the home screen opens: choosing a look (then a short tour)."""

from __future__ import annotations

from .common import E, _attrs


def welcome_page() -> str:
    from ...theme.looks import NAMES

    cards = "".join(
        f'<button class="lookcard" data-act="welcome-look" {_attrs(look=k)}>'
        f'<div class="lookmini {k}"><div class="m-top"><i></i></div><div class="m-body"><div class="m-side"><i></i><i></i><i></i></div>'
        f'<div class="m-main"><div class="m-paper"><i></i><i></i></div></div></div></div>'
        f'<b>{E(name)}</b><span>{E(desc)}</span></button>'
        for k, name, desc in NAMES)
    return f"""
<div class="page welcome">
 <h1>ברוכים הבאים לסדר לימוד</h1>
 <p class="muted">איך תרצו שהתוסף ייראה? הבחירה צובעת את דף הבית, את מסך הלימוד ואת החלונות.
  אפשר להחליף בכל רגע בכפתור "מראה" שלמעלה.</p>
 <div class="looks">{cards}</div>
 <div class="actions"><span class="grow"></span><button class="link" data-act="welcome-skip">אחר כך</button></div>
</div>"""
