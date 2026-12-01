"""(29-Astra) The study center: resume the last deck, and today's decks with their progress – the same deck actions
as the sidebar. The numbers come from data.py (no queries in the page)."""
from .. import data, state
from .common import E, icon
from .layouts import button

EMPTY = '<p class="muted">אין כרגע שאלות ממתינות.</p>'


def dashboard() -> str:
    col = data._col()
    recent = state.get("recent_decks", []) or []
    last = next((i for i in recent if col.decks.name_if_exists(i)), None)
    finished = data.done_today_by_deck()
    rows = []
    for d in data.decks_due(data.due_tree(), limit=None):
        did = d["id"]
        left = d["review"] + d["learn"] + d["new"]
        done = finished.get(did, 0)
        rows.append(f'<div class="studio-row"><div><strong>{E(d["name"])}</strong>'
                    f'<small>{done} נלמדו היום · {left} ממתינות</small>'
                    f'<progress value="{done}" max="{max(1, done + left)}" aria-label="התקדמות"></progress></div>'
                    f'{button("study-deck", "לימוד", id=did)}'
                    f'<details><summary aria-label="עוד פעולות">⋯</summary><div>{button("deck", "פתיחת חפיסה", id=did)}'
                    f'{button("add", "הוספת שאלה", deck=did)}</div></details></div>')
    name = col.decks.name(last) if last else "לימוד יומי"
    act = f'data-act="study-deck" data-id="{int(last)}"' if last else 'data-act="study-all"'
    label = "המשך בחפיסה האחרונה" if last else "התחל ללמוד"
    return (f'<section class="page studio"><h1>מרכז הלימוד</h1><section class="studio-resume"><h2>{E(name)}</h2>'
            f'<button class="primary" {act}>{icon("play")}{label}</button></section>'
            f'<h2>חפיסות להיום</h2>{"".join(rows) or EMPTY}</section>')