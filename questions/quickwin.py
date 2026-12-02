""""הוספה מהירה": a small right-to-left window – a deck, a question and an answer (bold, italic, underline,
highlight), a place – over whatever you're doing, also in the middle of studying. "כמה שאלות" switches it to a
list (the same reading as "הוספה מהירה מרשימה": questions/quickadd.py). With a place and "בחפיסה לפי המקום"
(the setting place_decks, as in the add window) a question goes to its place's deck. Opened by

  * the key quick_add_shortcut inside Anki (also from the study screen),
  * the menu,
  * a shortcut on the Windows desktop (make_shortcut, made only when the user asks): it opens Anki with a small
    file as its argument; a running Anki receives it and shows only this window (a closed Anki starts first).
    With the shortcut's own key (Ctrl+Alt+A) it works from any program.
"""

from __future__ import annotations

import html
import os
import sys
from typing import Any

from aqt.qt import (QBrush, QButtonGroup, QCheckBox, QColor, QComboBox, QDialog, QHBoxLayout, QKeySequence, QLabel,
                    QLineEdit, QPlainTextEdit, QPushButton, QShortcut, QSizePolicy, QStackedWidget, QTextCharFormat,
                    QTextEdit, QTextOption, QTimer, QVBoxLayout, QWidget, Qt, qconnect)

from ..core import events, features
from ..core.config import cfg, set_cfg
from ..core.errors import log_error
from ..core.qt import mw as _mw
from ..core.ui import button, style_dialog

EXT = ".slqadd"  # the file the desktop shortcut passes to Anki
GEOM_KEY = "sl2_quick_add_v2"  # (2.0.36: a new key – the first opening places it on the left third)
HILITE = "#fff59d"
RTL = Qt.LayoutDirection.RightToLeft
MANY_HELP = ("שאלה בכל שורה:\n"
             "מה הדין? – כך וכך\n"
             "שאלה | תשובה | יו״ד פז א\n\n"
             "או בכמה שורות:\nש: השאלה\nת: התשובה\n\n"
             "רב ברירה: אחרי השאלה – התשובות, והנכונה עם *")
TOOLS = (("<b>B</b>", "b", "מודגש (Ctrl+B)"), ("<i>I</i>", "i", "נטוי (Ctrl+I)"), ("<u>U</u>", "u", "קו תחתון (Ctrl+U)"),
         (f'<span style="background:{HILITE}">ab</span>', "h", "מרקר (Ctrl+Shift+H)"), ("⌫", "x", "ניקוי העיצוב"))
_open: dict[str, Any] = {"win": None, "key": None}


# ---------------------------------------------------------------- the rich text


def _has_highlight(f: Any) -> bool:
    return f.background().style() != Qt.BrushStyle.NoBrush and bool(f.background().color().alpha())


def rich_html(doc: Any) -> str:
    """A QTextDocument → plain HTML with only <b>, <i>, <u> and a highlight; lines joined with <br>. Whatever else
    was pasted in (fonts, sizes, colours, links) is left out."""
    lines = []
    block = doc.begin()
    while block.isValid():
        parts = []
        it = block.begin()
        while not it.atEnd():
            frag = it.fragment()
            if frag.isValid():
                f = frag.charFormat()
                text = html.escape(frag.text().replace("\u2028", "\n"), quote=False).replace("\n", "<br>")
                if f.fontWeight() >= 600:
                    text = f"<b>{text}</b>"
                if f.fontItalic():
                    text = f"<i>{text}</i>"
                if f.fontUnderline() and not f.isAnchor():  # (a pasted link is underlined by Qt)
                    text = f"<u>{text}</u>"
                if _has_highlight(f):
                    text = f'<span style="background-color: {f.background().color().name()}">{text}</span>'
                parts.append(text)
            it += 1
        lines.append("".join(parts))
        block = block.next()
    while lines and not lines[-1].strip():
        lines.pop()
    while lines and not lines[0].strip():
        lines.pop(0)
    return "<br>".join(lines)


def _format(edit: Any, what: str) -> None:
    """B / I / U / highlight / clear on the selection (or on what is typed next)."""
    cur = edit.textCursor()
    now = cur.charFormat()
    f = QTextCharFormat()
    if what == "x":
        f.setFontWeight(400)
        f.setFontItalic(False)
        f.setFontUnderline(False)
        f.setBackground(QBrush())
        if cur.hasSelection():
            cur.setCharFormat(f)
        edit.setCurrentCharFormat(f)
        return
    if what == "b":
        f.setFontWeight(400 if now.fontWeight() >= 600 else 700)
    elif what == "i":
        f.setFontItalic(not now.fontItalic())
    elif what == "u":
        f.setFontUnderline(not now.fontUnderline())
    elif what == "h":
        f.setBackground(QBrush() if _has_highlight(now) else QBrush(QColor(HILITE)))
    if cur.hasSelection():
        cur.mergeCharFormat(f)
    edit.mergeCurrentCharFormat(f)
    edit.setFocus()


def _rtl_text(edit: Any) -> None:
    edit.setLayoutDirection(RTL)
    edit.setTabChangesFocus(True)
    opt = QTextOption(edit.document().defaultTextOption())
    opt.setTextDirection(RTL)
    if isinstance(edit, QTextEdit):
        opt.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignAbsolute)
    edit.document().setDefaultTextOption(opt)


# ---------------------------------------------------------------- the window


def open_quick() -> Any:
    """The window (the one already open comes to the front)."""
    from aqt.utils import tooltip

    mw = _mw()
    if mw.col is None:
        tooltip("פתחו פרופיל כדי להוסיף שאלה")
        return None
    w = _open["win"]
    if w is None or not w.isVisible():
        w = QuickAddWindow()
        _open["win"] = w
    w.show()
    w.raise_()
    w.activateWindow()
    (w.many if w.is_many() else w.question).setFocus()
    return w


def close(*_a: Any) -> None:
    w, _open["win"] = _open["win"], None
    if w is not None:
        try:
            w.close()
        except RuntimeError:
            pass


class QuickAddWindow(QDialog):
    """No parent: it shows also while Anki's window is minimized."""

    def __init__(self) -> None:
        from aqt.utils import restoreGeom, saveGeom

        super().__init__(None)
        style_dialog(self, "הוספה מהירה", min_width=200)
        self.setLayoutDirection(RTL)
        self._fit_width = bool(cfg("fit_narrow_ui"))
        if cfg("quick_add_on_top"):
            self.setWindowFlag(Qt.WindowType.WindowStaysOnTopHint, True)
        self._place_window(restoreGeom)
        qconnect(self.finished, lambda _r: saveGeom(self, GEOM_KEY))
        self._existing: set[str] | None = None  # the questions already in the collection (for "כמה שאלות")
        # (2.0.36) no scroll bar: everything shrinks with the window – the text boxes first, labels as placeholders
        lay = QVBoxLayout(self)
        lay.setContentsMargins(8, 8, 8, 8)
        lay.setSpacing(6)
        lay.addLayout(self._mode_row())
        self._deck_rows(lay)
        self.stack = QStackedWidget()
        self.stack.addWidget(self._one_page())
        self.stack.addWidget(self._many_page())
        lay.addWidget(self.stack, 1)
        outer = lay
        self.msg = QLabel("Ctrl+Enter – הוספה · Esc – סגירה")
        self.msg.setObjectName("SLMuted")
        self.msg.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)  # (cut, never wider)
        row = QHBoxLayout()
        row.addWidget(self.msg, 1)
        row.addWidget(button("סגירה", self.close))
        row.addWidget(button("＋ הוספה", self.add, primary=True))
        outer.addLayout(row)
        for key in ("Ctrl+Return", "Ctrl+Enter"):
            qconnect(QShortcut(QKeySequence(key), self).activated, self.add)
        for key, what in (("Ctrl+B", "b"), ("Ctrl+I", "i"), ("Ctrl+U", "u"), ("Ctrl+Shift+H", "h")):
            qconnect(QShortcut(QKeySequence(key), self).activated,
                     lambda w=what: None if self.is_many() else _format(self._last, w))
        from ..core import state

        self.set_mode(1 if state.get("quick_mode") == "many" else 0)
        self.show_place()

    def _place_window(self, restore_geom: Any) -> None:
        """The size and place it had last time; the first time – the left third of the screen, its whole height."""
        from aqt.qt import QApplication, QCursor

        # (2.0.39) the usual minimise / maximise buttons
        self.setWindowFlag(Qt.WindowType.WindowMinMaxButtonsHint, True)
        if _mw().pm.profile.get(GEOM_KEY + "Geom"):
            restore_geom(self, GEOM_KEY)
        else:
            screen = QApplication.screenAt(QCursor.pos()) or QApplication.primaryScreen()
            area = screen.availableGeometry()
            self.move(area.left(), area.top())
            self.resize(max(260, area.width() // 3), max(300, area.height() - 40))  # (−40: the title bar)

    def showEvent(self, evt: Any) -> None:  # noqa: N802
        super().showEvent(evt)
        if cfg("quick_add_full_height"):
            QTimer.singleShot(0, self.full_height)

    def full_height(self) -> None:
        """(2.0.39, quick_add_full_height) The whole height of the screen, always – only the width changes (next to it, the
        source from מקורות מאוצריא takes the rest of the width, at the same height)."""
        from ..core.ui import available_screen

        if self.isMaximized() or self.isMinimized():
            return
        try:
            area = available_screen(self)
            fg, g = self.frameGeometry(), self.geometry()
            top, bottom = g.top() - fg.top(), fg.bottom() - g.bottom()  # (the title bar and the frame)
            h = max(260, area.height() - top - bottom)
            self.setMinimumHeight(h)
            self.setMaximumHeight(h)
            self.move(fg.left(), area.top())
        except RuntimeError:
            pass

    # ---- building

    def _mode_row(self) -> Any:
        """שאלה אחת / כמה שאלות."""
        row = QHBoxLayout()
        self.group = QButtonGroup(self)
        for n, text in enumerate(("שאלה אחת", "כמה שאלות")):
            b = QPushButton(text)
            b.setCheckable(True)
            b.setFocusPolicy(Qt.FocusPolicy.TabFocus)
            self.group.addButton(b, n)
            row.addWidget(b)
        row.addStretch()
        qconnect(self.group.idClicked, self.set_mode)
        return row

    def _deck_rows(self, lay: Any) -> None:
        """The deck (of the question being studied, or the last one chosen) – or the place's deck; the place."""
        from ..core import state

        mw = _mw()
        top = QHBoxLayout()
        self.deck = QComboBox()
        # a long deck name doesn't hold the window wide (the full name is in the list)
        self.deck.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)
        self.deck.setMinimumContentsLength(4)
        self.deck.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        card = mw.reviewer.card if mw.state == "review" else None
        cur = (card.odid or card.did) if card else state.get("quick_deck") or mw.col.decks.get_current_id()
        for x in sorted(mw.col.decks.all_names_and_ids(include_filtered=False), key=lambda x: x.name):
            self.deck.addItem(x.name.replace("::", " › "), x.id)
            if x.id == cur:
                self.deck.setCurrentIndex(self.deck.count() - 1)
        top.addWidget(self.deck, 1)
        self.place = self.by_place = None
        self.place_res = QLabel("")
        places = features.is_active("places")
        if places:
            self.by_place = QCheckBox("לפי המקום")
            self.by_place.setToolTip("שאלה עם מקום נשמרת בחפיסה של המקום (למשל שולחן ערוך › יורה דעה › סימן פ״ז), "
                                     "שנוצרת לבד. אותה הגדרה כמו בחלון ההוספה.")
            self.by_place.setChecked(bool(cfg("place_decks")))
            qconnect(self.by_place.toggled, self._by_place_toggled)
            top.addWidget(self.by_place)
        lay.addLayout(top)
        if places:
            row = QHBoxLayout()
            self.place = QLineEdit()
            self.place.setPlaceholderText("מקום בספר (לא חובה): יו״ד פז א")
            qconnect(self.place.textChanged, lambda _t: self.show_place())
            row.addWidget(self.place, 1)
            self.place_res.setObjectName("SLMuted")
            self.place_res.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)  # (cut, never wider)
            self.place.setMinimumWidth(60)
            if self._fit_width:
                self.place_res.setWordWrap(True)
            else:
                row.addWidget(self.place_res)
            from .. import api

            if api.source_opener():  # (another add-on: מקורות מאוצריא)
                src = QPushButton("📜")
                src.setToolTip("המקור באוצריא – לפי המקום שכתבתם")
                src.setFixedWidth(34)
                src.setFocusPolicy(Qt.FocusPolicy.NoFocus)
                qconnect(src.clicked, self.open_source)
                row.addWidget(src)
            lay.addLayout(row)
            if self._fit_width:
                lay.addWidget(self.place_res)

    def _one_page(self) -> Any:
        """One question: rich text, with B I U, highlight and clear above it."""
        page = QWidget()
        lay = QVBoxLayout(page)
        lay.setContentsMargins(0, 0, 0, 0)
        self.question, self.answer = QTextEdit(), QTextEdit()
        self._last = self.question  # the box the formatting buttons work on
        tools = QHBoxLayout()
        for text, what, tip in TOOLS:
            tools.addWidget(self._tool_button(text, what, tip))
        tools.addStretch()
        lay.addLayout(tools)
        for name, w in (("שאלה", self.question), ("תשובה", self.answer)):
            w.setPlaceholderText(name)  # (the label inside the box – room for the text in a small window)
            w.setAcceptRichText(True)
            w.setMinimumHeight(30)  # (shrinks with the window, all the way down)
            _rtl_text(w)
            qconnect(w.cursorPositionChanged, lambda w=w: setattr(self, "_last", w))
            lay.addWidget(w, 1)
        return page

    def _tool_button(self, text: str, what: str, tip: str) -> Any:
        b = QPushButton()
        b.setToolTip(tip)
        b.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        b.setFixedWidth(34)
        lab = QLabel(text, b)
        lab.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
        lab.setAlignment(Qt.AlignmentFlag.AlignCenter)
        bl = QHBoxLayout(b)
        bl.setContentsMargins(0, 0, 0, 0)
        bl.addWidget(lab)
        qconnect(b.clicked, lambda _c=False: _format(self._last, what))
        return b

    def _many_page(self) -> Any:
        """Several questions: the list, and how many were read (counted a moment after typing stops)."""
        page = QWidget()
        lay = QVBoxLayout(page)
        lay.setContentsMargins(0, 0, 0, 0)
        self.many = QPlainTextEdit()
        _rtl_text(self.many)
        self.many.setPlaceholderText(MANY_HELP)
        self.many.setMinimumHeight(40)
        lay.addWidget(self.many, 1)
        self.many_count = QLabel("")
        self.many_count.setObjectName("SLMuted")
        lay.addWidget(self.many_count)
        self._timer = QTimer(self)
        self._timer.setSingleShot(True)
        self._timer.setInterval(350)
        qconnect(self._timer.timeout, self.count_many)
        qconnect(self.many.textChanged, self._timer.start)
        return page

    # ---- the mode and the place

    def is_many(self) -> bool:
        return self.stack.currentIndex() == 1

    def set_mode(self, n: int) -> None:
        from ..core import state

        self.stack.setCurrentIndex(n)
        self.group.button(n).setChecked(True)
        state.put("quick_mode", "many" if n else "one")
        (self.many if n else self.question).setFocus()
        if n:
            self.count_many()

    def _by_place_toggled(self, on: bool) -> None:
        set_cfg("place_decks", bool(on))
        self.show_place()

    def _by_place_on(self) -> bool:
        return self.by_place is not None and self.by_place.isChecked()

    def resolve_place(self) -> Any:
        """(book, key, label) · None (empty) · False (not understood)."""
        text = self.place.text().strip() if self.place is not None else ""
        if not text:
            return None
        from ..places import store

        hit = store.resolve(text)
        return hit if hit and hit[1] else False

    def deck_for(self, place: Any, chosen: int) -> int:
        if place and self._by_place_on():
            from . import saving as actions

            return actions.deck_for_place(place[0], place[1])
        return chosen

    def show_place(self) -> None:
        hit = self.resolve_place()
        if hit is None:
            self.place_res.setText("")
        elif hit is False:
            self.place_res.setText("✗ לא זוהה")
        else:
            self.place_res.setText("✓ " + ("→ חפיסת המקום" if self._by_place_on() else hit[2]))
        if self._fit_width:
            self.place_res.setVisible(bool(self.place_res.text()))
            self.place_res.setToolTip(self.place_res.text())
        self.deck.setEnabled(not (hit and self._by_place_on()))

    def open_source(self) -> None:
        """The place written (and the question so far, to find the exact passage) – to the source window."""
        from .. import api
        from ..core.notetypes import ensure_qa_model

        place = self.resolve_place()
        if not place:
            self.msg.setText("כתבו קודם מקום שמזוהה (✓)" if place is None else "המקום לא זוהה – תקנו אותו")
            return
        note = None
        try:
            note = _mw().col.new_note(ensure_qa_model() or _mw().col.models.current())
            note.fields[0] = rich_html(self.question.document())
            if len(note.fields) > 1:
                note.fields[1] = rich_html(self.answer.document())
        except Exception:
            log_error("quick add: note for the source")
        api.open_source(note, (place[0], place[1]), beside=self)

    def _learn_place(self) -> None:
        from ..places import store

        store.learn_from(self.place.text())

    # ---- several questions

    def read_many(self) -> tuple[list[dict], list[dict]]:
        from ..places import store
        from .quickadd import existing_questions, read

        if self._existing is None:
            self._existing = existing_questions(_mw().col)
        return read(self.many.toPlainText(), "auto", self._existing,
                    store.resolve if features.is_active("places") else None)

    def count_many(self) -> None:
        if not self.many.toPlainText().strip():
            self.many_count.setText("")
            return
        items, skipped = self.read_many()
        new = sum(1 for it in items if not it["dup"])
        extra = []
        if len(items) - new:
            extra.append(f"{len(items) - new} כבר קיימות")
        if skipped:
            extra.append(f"{len(skipped)} שורות לא הובנו")
        self.many_count.setText(f"זוהו {new} שאלות להוספה" + (f" ({', '.join(extra)})" if extra else ""))

    # ---- adding

    def add(self) -> bool:
        return self._add_many() if self.is_many() else self._add_one()

    def _done(self, text: str) -> None:
        from ..core import state

        state.put("quick_deck", self.deck.currentData())
        self.msg.setText(text)
        if _mw().state != "review":  # not in the middle of a card
            events.emit("decks_changed")

    def _place_or_say(self) -> Any:
        """The place – or False, after saying it wasn't understood."""
        place = self.resolve_place()
        if place is False:
            self.msg.setText("המקום לא זוהה – תקנו אותו או מחקו אותו")
        return place

    def _add_one(self) -> bool:
        from . import saving as actions
        from ..core.notetypes import ensure_qa_model

        if not self.question.toPlainText().strip():
            self.msg.setText("כתבו את השאלה")
            return False
        place = self._place_or_say()
        if place is False:
            return False
        found: list[str] = []
        if place:
            from ..places import tags

            found = [tags.make_tag(place[0], place[1])]
            self._learn_place()
        mw = _mw()
        model = ensure_qa_model() or mw.col.models.current()
        did = self.deck_for(place, self.deck.currentData())
        actions.add_note(did, model["id"], [rich_html(self.question.document()), rich_html(self.answer.document())],
                         found)
        self.question.clear()
        self.answer.clear()
        self.question.setFocus()
        self._done("השאלה נוספה ✔")
        return True

    def _add_many(self) -> bool:
        from anki.collection import AddNoteRequest

        from .quickadd import notes, without

        place = self._place_or_say()
        if place is False:
            return False
        items = [it for it in self.read_many()[0] if not it["dup"]]
        if not items:
            self.msg.setText("אין שאלות חדשות להוספה")
            return False
        mw = _mw()
        chosen = self.deck.currentData()
        made = notes(items, [], None, (place[0], place[1]) if place else None)
        mw.col.add_notes([AddNoteRequest(note=n, deck_id=self.deck_for(it["place"] or place, chosen))
                          for n, it in zip(made, items)])  # one undo step
        if place:
            self._learn_place()
        self._existing = None
        self.many.setPlainText(without(self.many.toPlainText(), items))  # what wasn't added stays to be fixed
        try:
            mw.update_undo_actions()
        except Exception:
            pass
        self._done(f"נוספו {len(made)} שאלות ✔")
        return True


# ---------------------------------------------------------------- opening it from outside


def _is_ours(buf: str) -> bool:
    return str(buf).lower().strip('"').endswith(EXT)


def install() -> None:
    """Once Anki's window is up: the key, and the file the desktop shortcut passes (to this Anki or at start)."""
    mw = _mw()
    original = mw.onAppMsg

    def on_msg(buf: str) -> None:
        if _is_ours(buf):
            if mw.state == "startup" or mw.col is None:
                mw.progress.single_shot(1000, lambda: on_msg(buf), False)
            else:
                open_quick()
            return
        original(buf)

    try:
        mw.app.appMsg.disconnect()  # only Anki's window listens to it
    except Exception:
        log_error("quick add: reconnect")
    mw.onAppMsg = on_msg
    mw.app.appMsg.connect(on_msg)
    apply_key()
    if any(_is_ours(a) for a in sys.argv[1:]):  # Anki was started by the shortcut
        mw.progress.single_shot(1500, lambda: on_msg(EXT), False)


def apply_key() -> None:
    from aqt.qt import QKeySequence, QShortcut, Qt, qconnect

    from ..core.shortcuts import key

    try:
        sc, _open["key"] = _open["key"], None
        if sc is not None:
            sc.setEnabled(False)
            sc.deleteLater()
        k = key("quick_add_shortcut")
        if k:
            sc = QShortcut(QKeySequence(k), _mw())
            sc.setContext(Qt.ShortcutContext.ApplicationShortcut)
            qconnect(sc.activated, lambda: open_quick())
            _open["key"] = sc
    except Exception:
        log_error("quick add key")


def trigger_file() -> str:
    folder = os.path.join(os.path.dirname(os.path.dirname(__file__)), "user_files")
    os.makedirs(folder, exist_ok=True)
    path = os.path.join(folder, "quick" + EXT)
    if not os.path.exists(path):
        with open(path, "w", encoding="utf-8") as f:
            f.write("The desktop shortcut passes this file to Anki, which opens the quick-add window.\n")
    return path


def make_shortcut() -> None:
    """A button the user presses in the settings / menu."""
    from aqt.utils import showInfo

    from ..theme.ankiwide import _anki_shortcut, _desktop

    mw = _mw()
    if not sys.platform.startswith("win"):
        showInfo("קיצור דרך בשולחן העבודה נוצר כאן רק ב-Windows.", parent=mw, title="סדר לימוד")
        return
    try:
        import win32com.client  # comes with Anki on Windows

        shell = win32com.client.Dispatch("WScript.Shell")
        target, args, icon = sys.executable, "", ""
        src = _anki_shortcut()
        if src:
            old = shell.CreateShortcut(src)
            target, args, icon = old.TargetPath, old.Arguments, old.IconLocation
        elif os.path.basename(sys.executable).lower() != "anki.exe":
            showInfo("לא נמצא קיצור הדרך של אנקי, ולכן אי אפשר ליצור את הקיצור.", parent=mw, title="סדר לימוד")
            return
        new = shell.CreateShortcut(os.path.join(_desktop(), "הוספה מהירה לאנקי.lnk"))
        new.TargetPath = target
        new.Arguments = f'{args} "{trigger_file()}"'.strip()
        new.WorkingDirectory = os.path.dirname(target)
        if icon:
            new.IconLocation = icon
        new.Description = "חלון קטן להוספת שאלה לאנקי"
        new.Hotkey = "CTRL+ALT+A"
        new.Save()
        showInfo("נוצר בשולחן העבודה הקיצור \"הוספה מהירה לאנקי\".\n\nפתיחה שלו (או Ctrl+Alt+A מכל תוכנה) מציגה את "
                 "חלון ההוספה הקטן. אם אנקי סגור – הוא נפתח קודם.", parent=mw, title="סדר לימוד")
    except Exception:
        log_error("quick add shortcut")
        showInfo("לא הצלחתי ליצור את קיצור הדרך. הפרטים נרשמו ביומן התקלות.", parent=mw, title="סדר לימוד")
