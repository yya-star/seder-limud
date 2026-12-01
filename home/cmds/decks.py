"""Decks: new / sub-deck, menus, the schedule windows for a deck, the browser, sync."""

from __future__ import annotations

from typing import Any

from ...core import features
from ...core.ui import menu as styled_menu
from ..bridge import command, dispatch, mw, num
from .. import actions, state


@command("new-deck")
def new_deck(c: dict) -> None:
    actions.new_deck()


@command("new-subdeck")
def new_subdeck(c: dict) -> None:
    actions.new_deck(num(c.get("id")) or state.get("current_deck") or mw().col.decks.get_current_id())


@command("deck-menu")
def deck_menu(c: dict) -> None:
    from aqt.qt import QCursor

    from ...core.decks import open_options

    did = num(c["id"])
    m = styled_menu(mw())
    m.addAction("שאלה חדשה בחפיסה…", lambda: dispatch({"a": "add", "deck": did}))
    m.addAction("שאלת רב ברירה בחפיסה…", lambda: dispatch({"a": "add-type", "id": "new:mc", "deck": did}))
    if features.is_active("exams"):
        m.addAction("↻ תרגול מהיר", lambda: dispatch({"a": "quick-practice", "id": did}))
    m.addAction("שינוי שם…", lambda: actions.rename_deck(did))
    from ...core.config import cfg

    if cfg("deck_colors"):
        m.addAction("🎨 צבע וסמל…", lambda: deck_style({"id": did}))
    m.addAction("תת-חפיסה חדשה…", lambda: actions.new_deck(did))
    m.addAction("אפשרויות של אנקי…", lambda: open_options(did))
    if features.is_active("schedule"):
        m.addAction("🏁 תוכנית לפי יעד…", lambda: deck_plan({"id": did}))
    m.addAction("שאלות שנשכחות שוב ושוב", lambda: dispatch({"a": "leeches", "id": did}))
    if features.is_active("places"):
        m.addAction("📍 שיוך השאלות של החפיסה למקום בעץ…", lambda: deck_assign({"id": did}))
    if features.is_active("data"):
        m.addAction("שיתוף החפיסה כקובץ (בלי ההתקדמות)…", lambda: deck_share({"id": did}))
    m.addSeparator()
    m.addAction("מחיקת החפיסה…", lambda: actions.delete_deck(did))
    m.exec(QCursor.pos())


@command("deck-exam")
def deck_exam(c: dict) -> None:
    if features.is_active("schedule"):
        from ...schedule.examdate import open_exam_date

        open_exam_date(mw(), num(c["id"]))


@command("deck-memory")
def deck_memory(c: dict) -> None:
    if features.is_active("schedule"):
        from ...schedule.memory import open_memory

        open_memory(mw(), num(c["id"]))


@command("deck-schedule")
def deck_schedule(c: dict) -> None:
    if features.is_active("schedule"):
        from ...schedule.mysched import open_my_schedule

        open_my_schedule(mw(), num(c["id"]))


@command("deck-plan")
def deck_plan(c: dict) -> None:
    if features.is_active("schedule"):
        from ...schedule.plan import open_plan

        open_plan(mw(), num(c["id"]))


@command("deck-style")
def deck_style(c: dict) -> Any:
    from ..deckstyle import open_deck_style

    return open_deck_style(num(c["id"]))


@command("deck-assign")
def deck_assign(c: dict) -> Any:
    """The "שיוך שאלות למקום" window on this deck's questions only (a place from a field or the deck's name;
    also moving them to the deck by place)."""
    if not features.is_active("places"):
        return None
    from ...places.dialogs import AssignDialog

    d = AssignDialog(mw(), num(c["id"]))
    d.show()
    return d


@command("deck-share")
def deck_share(c: dict) -> None:
    if features.is_active("data"):
        from ...data.share import share_deck

        share_deck(mw(), num(c["id"]))


@command("leeches")
def leeches(c: dict) -> None:
    from ..bridge import show
    from ..pages import leeches_page

    did = num(c.get("id"))
    if did:
        show(leeches_page(did), "leeches")


@command("leech-suspend")
def leech_suspend(c: dict) -> None:
    from aqt.operations.scheduling import suspend_cards
    from aqt.utils import tooltip

    cid = num(c.get("id"))
    if not cid:
        return

    def done(_out: object) -> None:
        tooltip("השאלה הושהתה (אפשר לבטל: עריכה ← בטל)", parent=mw())
        leeches({"id": c.get("deck")})

    suspend_cards(parent=mw(), card_ids=[cid]).success(done).run_in_background()


@command("deck-export")
def deck_export(c: dict) -> None:
    if features.is_active("data"):
        from ...data.dialogs import open_export

        open_export(num(c["id"]))


@command("browse-deck")
def browse_deck(c: dict) -> None:
    from ...core.decks import deck_search

    actions.browse(deck_search(mw().col.decks.name(num(c["id"]))))


@command("browse")
def browse(c: dict) -> None:
    actions.browse(c.get("search", ""))


@command("backup")
def backup(c: dict) -> None:
    """⤓ in the top bar: a full backup now (the data part – as in its menu)."""
    from ...core import features

    if features.is_active("data"):
        from ...data.backup import backup_now

        backup_now()


@command("sync")
def sync(c: dict) -> None:
    mw().on_sync_button_clicked()


@command("menu")
def main_menu(c: dict) -> None:
    from aqt.qt import QCursor

    from ...core.settings import open_settings
    from .. import set_classic_once

    main = mw()
    m = styled_menu(main)
    m.addAction("ייבוא קובץ…", main.onImport)
    m.addAction("דפדפן", main.onBrowse)
    m.addAction("סטטיסטיקה", main.onStats)
    m.addSeparator()
    from ...core import features

    if features.is_active("exams"):
        m.addAction("מרכז המבחנים", lambda: dispatch_page({"a": "exams", "new": 1, "focus": "center"}))
    m.addAction("הוספה מהירה מרשימה…", lambda: dispatch_page({"a": "quick"}))
    m.addSeparator()
    m.addAction("סיור קצר בדף הבית", lambda: dispatch_page({"a": "tour"}))
    m.addAction("רשימת החפיסות הקלאסית של אנקי", set_classic_once)
    m.addAction("הגדרות התוסף…", lambda: open_settings())
    m.exec(QCursor.pos())


def dispatch_page(cmd: dict) -> None:
    from ..bridge import dispatch

    dispatch(cmd)


# ---------------------------------------------------------------- Anki's own buttons (the "אנקי" page)


@command("anki")
def anki(c: dict) -> None:
    from ..bridge import show
    from ..pages.anki import anki_page

    show(anki_page(), "anki")


@command("anki-decks")
def anki_decks(c: dict) -> None:
    from .. import set_classic_once

    set_classic_once()


@command("anki-add")
def anki_add(c: dict) -> None:
    mw().onAddCard()


@command("anki-browse")
def anki_browse(c: dict) -> None:
    mw().onBrowse()


@command("anki-stats")
def anki_stats(c: dict) -> None:
    mw().onStats()


@command("anki-shared")
def anki_shared(c: dict) -> None:
    import aqt
    from aqt.utils import openLink

    openLink(f"{aqt.appShared}decks/")


@command("anki-create")
def anki_create(c: dict) -> None:
    actions.new_deck()


@command("anki-import")
def anki_import(c: dict) -> None:
    mw().onImport()


@command("anki-export")
def anki_export(c: dict) -> None:
    mw().onExport()


@command("anki-prefs")
def anki_prefs(c: dict) -> None:
    mw().onPrefs()


@command("settings")
def settings(c: dict) -> None:
    from ...core.settings import open_settings

    open_settings()
