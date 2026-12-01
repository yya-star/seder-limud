"""(2.0.38) Anki's own windows – the browser, the add window, the edit window – in the add-on's look (anki_windows_style),
inspired by New Design: rounded fields and buttons, room in the lists, a clear table header, the selection and the menus
inside these windows in the look's colours.

Careful by design (fragile global styles are what broke things in other add-ons):
  * each window gets its own style sheet – nothing on the whole application;
  * the table's rows keep Anki's own backgrounds (flags, suspended, marked): only the selection colour is set;
  * our block sits between markers, so another add-on's style on the same window (or our frameless windows) stays;
  * a window that opened off the screen (another monitor, an old size) comes back onto it."""

from __future__ import annotations

from typing import Any

from ..core.config import cfg
from ..core.errors import log_error

START, END = "/*sl2-anki-windows*/", "/*/sl2-anki-windows*/"


def qss() -> str:
    from .theme import colors, font_stack, menu_spacing_qss, px

    c = colors()
    f = font_stack()
    return f"""{START}
QLineEdit, QComboBox, QSpinBox {{ border: 1px solid {c['border']}; border-radius: 8px; padding: 4px 8px;
    background: {c['surface']}; color: {c['text']}; selection-background-color: {c['accent_soft']}; selection-color: {c['accent']}; }}
QLineEdit:focus, QComboBox:focus, QSpinBox:focus {{ border-color: {c['accent']}; }}
QComboBox::drop-down {{ border: 0; width: 22px; }}
QPushButton {{ border: 1px solid {c['border']}; border-radius: 8px; padding: 5px 14px; background: {c['surface']};
    color: {c['text']}; font-family: {f}; }}
QPushButton:hover {{ background: {c['accent_soft']}; color: {c['accent']}; border-color: {c['accent']}; }}
QPushButton:default {{ border-color: {c['accent']}; }}
QPushButton:disabled {{ color: {c['muted']}; }}
QTableView {{ gridline-color: {c['border']}; selection-background-color: {c['accent_soft']}; selection-color: {c['accent']};
    border: 1px solid {c['border']}; border-radius: 8px; }}
QHeaderView::section {{ background: {c['surface2']}; color: {c['text']}; padding: 5px 8px; border: 0;
    border-bottom: 2px solid {c['border']}; font-weight: 600; font-size: {px(12.5)}px; }}
QTreeView {{ border: 0; selection-background-color: {c['accent_soft']}; selection-color: {c['accent']}; }}
QTreeView::item {{ padding: 3px 2px; border-radius: 6px; }}
QSplitter::handle {{ background: {c['border']}; }}
QSplitter::handle:horizontal {{ width: 1px; }} QSplitter::handle:vertical {{ height: 1px; }}
QToolBar {{ border: 0; spacing: 3px; }}
QToolButton {{ border: 1px solid transparent; border-radius: 6px; padding: 3px 6px; }}
QToolButton:hover {{ background: {c['accent_soft']}; border-color: {c['border']}; }}
QMenu {{ background: {c['surface']}; color: {c['text']}; border: 1px solid {c['border']}; border-radius: 10px; padding: 6px; }}
QMenu::item {{ padding: 6px 26px 6px 14px; border-radius: 6px; margin: 1px 0; background: transparent; }}
QMenu::item:selected {{ background: {c['accent_soft']}; color: {c['accent']}; }}
QMenu::separator {{ height: 1px; background: {c['border']}; margin: 5px 10px; }}
{menu_spacing_qss()}{END}"""


def _without_ours(sheet: str) -> str:
    sheet = sheet or ""
    i = sheet.find(START)
    if i < 0:
        return sheet
    j = sheet.find(END, i)
    return (sheet[:i] + (sheet[j + len(END):] if j >= 0 else "")).strip()


def keep_on_screen(win: Any) -> None:
    """A window bigger than the screen, or (partly) outside it – back onto the screen it's mostly on."""
    from ..core.ui import available_screen

    try:
        area = available_screen(win)
        g = win.frameGeometry()
        w, h = min(win.width(), area.width() - 20), min(win.height(), area.height() - 50)
        if (w, h) != (win.width(), win.height()):
            win.resize(max(300, w), max(240, h))
            g = win.frameGeometry()
        x = min(max(g.left(), area.left()), area.right() - g.width())
        y = min(max(g.top(), area.top()), area.bottom() - g.height())
        if (x, y) != (g.left(), g.top()):
            win.move(max(area.left(), x), max(area.top(), y))
    except Exception:
        log_error("keep window on screen")


def apply(win: Any) -> None:
    """Style one of Anki's windows (or take our style off it, if the setting is off)."""
    if win is None:
        return
    try:
        rest = _without_ours(win.styleSheet())
        win.setStyleSheet(f"{rest}\n{qss()}" if cfg("anki_windows_style") else rest)
    except RuntimeError:  # the window was closed meanwhile
        return
    except Exception:
        log_error("anki window style")
    keep_on_screen(win)


def on_editor(editor: Any) -> None:
    win = getattr(editor, "parentWindow", None)
    if win is not None and type(win).__name__ in ("EditCurrent", "NewEditCurrent"):
        apply(win)


def open_windows() -> list[Any]:
    import aqt

    out = []
    for name in ("Browser", "AddCards", "NewAddCards", "EditCurrent", "NewEditCurrent"):
        w = (aqt.dialogs._dialogs.get(name) or [None, None])[1]
        if w is not None:
            out.append(w)
    return out


def restyle(*_a: Any) -> None:
    """The look or the light / dark mode changed (or the setting): the open windows follow."""
    for w in open_windows():
        apply(w)


def setup() -> None:
    from ..core import hooks

    hooks.on("browser_will_show", apply, "Anki's browser in the look")
    hooks.on("add_cards_did_init", apply, "Anki's add window in the look")
    hooks.on("editor_did_init", on_editor, "Anki's edit window in the look")
    hooks.on("theme_did_change", restyle, "Anki's windows follow the look")
