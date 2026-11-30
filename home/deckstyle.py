"""The "צבע וסמל" window of a deck (from its ⋯ menu): a colour and an icon, to know it at a glance in the tree.
Kept in the collection (data.STYLES_KEY), so it syncs; sub-decks wear their parent's unless they have their own."""

from __future__ import annotations

from typing import Any

ICON_NAMES = {"torah": "ספר תורה", "tablets": "לוחות הברית", "gemara": "גמרא", "book": "ספר", "scroll": "מגילה",
              "magen": "מגן דוד", "menorah": "מנורה", "candle": "נר", "kos": "כוס של ברכה", "shofar": "שופר",
              "lulav": "לולב", "yad": "יד (קריאה בתורה)", "temple": "בית המקדש", "crown": "כתר תורה", "pen": "קולמוס",
              "tower": "מגדלור", "star": "כוכב", "moon": "ירח", "sun": "שמש", "flame": "אש", "leaf": "עלה",
              "flag": "דגל", "place": "מקום", "calendar": "לוח"}


def open_deck_style(did: int) -> Any:
    from aqt import mw
    from aqt.qt import QDialog, QGridLayout, QHBoxLayout, QLabel, QSize, QToolButton, QVBoxLayout

    from ..core.decks import pretty
    from ..core.icons import qicon
    from ..core.ui import button, note, style_dialog, title
    from . import data
    from .pages.sidebar import COLOR_CHOICES, ICON_CHOICES

    cur = data.deck_styles().get(str(did)) or {}
    chosen = {"color": cur.get("color", ""), "icon": cur.get("icon", "")}
    d = QDialog(mw)
    style_dialog(d, "צבע וסמל לחפיסה", min_width=460)
    lay = QVBoxLayout(d)
    lay.addWidget(title("צבע וסמל – " + pretty(mw.col.decks.name(did))))
    lay.addWidget(note("כדי לזהות את החפיסה מהר בעץ. תתי-החפיסות מקבלות אותם, אם לא נבחר להן משהו משלהן."))

    preview = QLabel()
    preview.setMinimumHeight(28)

    def refresh() -> None:
        color = chosen["color"] or "#8a6a24"
        name = chosen["icon"] or "deck"
        big = qicon(name, color, 28)
        if big is not None:
            preview.setPixmap(big.pixmap(QSize(28, 28)))
        for c, b in color_btns.items():
            b.setChecked(c == chosen["color"])
        for n, b in icon_btns.items():
            b.setChecked(n == chosen["icon"])
            ic = qicon(n, chosen["color"] or "#555555", 22)
            if ic is not None:
                b.setIcon(ic)
            else:
                b.setText(n[:2])

    lay.addWidget(QLabel("צבע:"))
    cg = QGridLayout()
    color_btns: dict[str, Any] = {}
    for i, (c, name) in enumerate(COLOR_CHOICES):
        b = QToolButton()
        b.setCheckable(True)
        b.setToolTip(name)
        b.setFixedSize(30, 30)
        b.setStyleSheet(f"QToolButton {{ background: {c}; border-radius: 15px; border: 2px solid transparent; }}"
                        f"QToolButton:checked {{ border: 3px solid #222; }}")
        b.clicked.connect(lambda _c=False, col=c: (chosen.update(color=col), refresh()))
        cg.addWidget(b, i // 5, i % 5)
        color_btns[c] = b
    lay.addLayout(cg)
    lay.addWidget(QLabel("סמל:"))
    ig = QGridLayout()
    icon_btns: dict[str, Any] = {}
    for i, n in enumerate(ICON_CHOICES):
        b = QToolButton()
        b.setCheckable(True)
        b.setFixedSize(36, 36)
        b.setIconSize(QSize(22, 22))
        b.clicked.connect(lambda _c=False, name=n: (chosen.update(icon=name), refresh()))
        b.setToolTip(ICON_NAMES.get(n, n))
        ig.addWidget(b, i // 8, i % 8)
        icon_btns[n] = b
    lay.addLayout(ig)
    row = QHBoxLayout()
    row.addWidget(QLabel("כך זה ייראה:"))
    row.addWidget(preview)
    row.addStretch()
    lay.addLayout(row)

    def save() -> None:
        data.set_deck_style(did, chosen["color"], chosen["icon"])
        d.accept()
        from ..core import events

        events.emit("decks_changed")

    def clear() -> None:
        chosen.update(color="", icon="")
        save()

    buttons = QHBoxLayout()
    buttons.addWidget(button("ללא (רגיל)", clear))
    buttons.addStretch()
    buttons.addWidget(button("ביטול", d.reject))
    buttons.addWidget(button("שמירה", save, primary=True))
    lay.addLayout(buttons)
    refresh()
    d.show()
    return d
