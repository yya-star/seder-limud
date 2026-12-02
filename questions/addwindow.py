"""Adding questions with Anki's own editor, in a window or inside the home screen – as in 1.x: a deck and a
type, every field with pictures and formatting, 📌 to keep a field for the next question,
keeping the tags, "למבחנים בלבד", and (with the places part) the place in the books.

From the user's own 1.x add panel, as a window of its own.
"""

from __future__ import annotations

from typing import Any

from aqt.qt import (QCheckBox, QComboBox, QDialog, QFrame, QHBoxLayout, QKeySequence, QLabel, QLineEdit, QShortcut,
                    QVBoxLayout, QWidget, Qt, qconnect)

from ..core import events, features
from ..core.config import cfg, set_cfg
from ..core.errors import log_error
from ..core.ui import button, dialog_qss, label, style_dialog
from ..core.qt import mw as _mw


def _state(key: str, default: Any = None) -> Any:
    try:
        from ..core import state

        return state.get(key, default)
    except Exception:
        return default


def _put(key: str, value: Any) -> None:
    try:
        from ..core import state

        state.put(key, value)
    except Exception:
        log_error("add window state")


class AddPanel(QWidget):
    """The adding itself; shown in a window (AddWindow) or at the side of Anki's window (open_add_side)."""

    def __init__(self, parent: Any = None, did: int | None = None, on_close: Any = None, place_text: str = "",
                 narrow: bool = False, answer: str = "", blank: bool = False) -> None:
        super().__init__(parent or _mw())
        self.on_close = on_close
        self.editor: Any = None
        self.note: Any = None
        self.answer = answer  # text to start the answer with ("שאלה מזה")
        self.added = 0
        self.freeze_tags = bool(_state("freeze_tags", True))
        mw = _mw()

        lay = QVBoxLayout(self)
        lay.setContentsMargins(4, 4, 4, 4)
        lay.setSpacing(4)
        # one compact row on top (deck · type · place), so the editor gets the room; nothing in it changes
        # width while typing – the place's result is a fixed-size mark with the full text in its tooltip
        head = QHBoxLayout()
        head.setSpacing(6)
        head.addWidget(label("חפיסה:"))
        self.deck = QComboBox()
        self.deck.setMinimumContentsLength(14)
        self.deck.setMaxVisibleItems(20)
        cur = did or _state("current_deck") or mw.col.decks.get_current_id()
        from ..exams.center import is_exam

        for d in sorted(mw.col.decks.all_names_and_ids(include_filtered=False), key=lambda d: d.name):
            if is_exam(d.name):
                continue  # exam-only questions go through "למבחנים בלבד"
            self.deck.addItem(d.name.replace("::", " › "), d.id)
            if d.id == cur:
                self.deck.setCurrentIndex(self.deck.count() - 1)
        head.addWidget(self.deck, 3)
        if narrow:  # at the side: deck and type on one row, the place on the next
            lay.addLayout(head)
            head = QHBoxLayout()
        head.addWidget(label("סוג:"))
        self.ntype = QComboBox()
        self.ntype.setMinimumContentsLength(10)
        self.ntype.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)
        self.ntype.setMaximumWidth(240)
        qconnect(self.ntype.activated, lambda _i: self._on_type())
        head.addWidget(self.ntype, 2)

        self.place = None
        if features.is_active("places"):
            if narrow:
                lay.addLayout(head)
                head = QHBoxLayout()
            head.addWidget(label("מקור"))
            self.place = QLineEdit(place_text or (_state("add_place", ["", ""])[0] if _state("add_keep", True) else ""))
            self.place.setPlaceholderText("יו״ד פז א, משנה ברכות א ב (לא חובה)")
            self.place.setToolTip("מאיפה השאלה? המקום בספר מזוהה לבד")
            self.place_res = QLabel("")
            self.place_res.setObjectName("SLMuted")
            self.place_res.setFixedWidth(22)
            self.place_res.setAlignment(Qt.AlignmentFlag.AlignCenter)
            qconnect(self.place.textChanged, lambda _t: self._read_place())
            head.addWidget(self.place, 4)
            head.addWidget(self.place_res)
        lay.addLayout(head)

        frame = QFrame()
        fl = QVBoxLayout(frame)
        fl.setContentsMargins(0, 0, 0, 0)
        self.area = QWidget()
        fl.addWidget(self.area)
        lay.addWidget(frame, 1)

        foot = QHBoxLayout()
        self.freeze = QCheckBox("📌 לשמור את התגיות לשאלה הבאה")
        self.freeze.setChecked(self.freeze_tags)
        qconnect(self.freeze.toggled, self._on_freeze)
        foot.addWidget(self.freeze)
        self.exam_only = QCheckBox("למבחנים בלבד")
        self.exam_only.setVisible(features.is_active("exams"))
        foot.addWidget(self.exam_only)
        self.by_place = None
        if features.is_active("places"):
            self.by_place = QCheckBox("בחפיסה לפי המקום")
            self.by_place.setChecked(bool(cfg("place_decks")))
            qconnect(self.by_place.toggled, lambda on: set_cfg("place_decks", bool(on)))
            foot.addWidget(self.by_place)
        foot.addStretch()
        if narrow:
            self.freeze.setText("📌 לשמור תגיות")
            lay.addLayout(foot)
            foot = QHBoxLayout()
        self.count = QLabel("")
        self.count.setObjectName("SLMuted")
        foot.addWidget(self.count)
        foot.addWidget(button("ניקוי", self.clear, tip="ריקון השדות שלא ננעצו ב-📌"))
        foot.addWidget(button("סגירה", lambda: self.on_close() if self.on_close else self.close()))
        foot.addWidget(button("＋ הוספה (Ctrl+Enter)", self.add_current, primary=True))
        lay.addLayout(foot)
        for key in ("Ctrl+Return", "Ctrl+Enter"):
            sc = QShortcut(QKeySequence(key), self, activated=self.add_current)
            sc.setContext(Qt.ShortcutContext.WidgetWithChildrenShortcut)
        self._open()
        if self.place is not None:
            if (answer or blank) and not place_text:
                self.place.setText("")  # not the last place: this card has none
            self._read_place()

    # ---- the editor

    def _open(self) -> None:
        from aqt import editor as ed

        from ..core.notetypes import ensure_qa_model

        mw = _mw()
        try:
            self.editor = ed.Editor(mw, self.area, self.window(), editor_mode=ed.EditorMode.ADD_CARDS)
        except Exception:
            self.editor = ed.Editor(mw, self.area, self.window(), addMode=True)
        ntid = _state("add_notetype")
        if not ntid or not mw.col.models.get(ntid):
            qa = ensure_qa_model()
            ntid = qa["id"] if qa else mw.col.models.current()["id"]
        have = set()
        for nt in mw.col.models.all_names_and_ids():
            self.ntype.addItem(nt.name, nt.id)
            have.add(nt.name)
            if nt.id == ntid:
                self.ntype.setCurrentIndex(self.ntype.count() - 1)
        # the add-on's own types (רב ברירה, שאלה עם רמז, השלמה) even before they exist: made when chosen
        from ..core.notetypes import addon_types

        for key, name, _ensure in addon_types():
            if name not in have:
                self.ntype.addItem(name, f"new:{key}")
        self._new_note(ntid)
        if self.answer and len(self.note.fields) > 1:
            self.note.fields[1] = self.answer
        self.editor.set_note(self.note, focusTo=0)

    def _new_note(self, ntid: int, keep_from: Any = None, sticky_only: bool = False) -> None:
        mw = _mw()
        nt = mw.col.models.get(ntid)
        note = mw.col.new_note(nt)
        if keep_from is not None:
            old = {f["name"]: keep_from.fields[i] for i, f in enumerate(keep_from.note_type()["flds"])}
            for i, f in enumerate(nt["flds"]):
                if sticky_only:
                    if f.get("sticky") and keep_from.mid == ntid and i < len(keep_from.fields):
                        note.fields[i] = keep_from.fields[i]
                elif f["name"] in old:
                    note.fields[i] = old[f["name"]]
            if not sticky_only or self.freeze_tags:
                note.tags = [t for t in keep_from.tags if not t.startswith("מקום::")]
        self.note = note

    def _on_type(self) -> None:
        ntid = self.ntype.currentData()
        if not ntid:
            return
        if isinstance(ntid, str) and ntid.startswith("new:"):  # an add-on type not made yet: make it now
            from ..core.notetypes import addon_types

            ensure = next((f for k, _n, f in addon_types() if f"new:{k}" == ntid), None)
            model = ensure() if ensure else None
            if not model:
                return
            ntid = model["id"]
            self.ntype.setItemData(self.ntype.currentIndex(), ntid)
        _put("add_notetype", ntid)

        def switch() -> None:
            self._new_note(ntid, keep_from=self.note)
            self.editor.set_note(self.note, focusTo=0)

        self.editor.call_after_note_saved(switch)

    def _on_freeze(self, on: bool) -> None:
        self.freeze_tags = bool(on)
        _put("freeze_tags", self.freeze_tags)

    def _read_place(self) -> tuple | None:
        if self.place is None:
            return None
        from ..places import store

        text = self.place.text().strip()
        hit = store.resolve(text) if text else None
        ok = bool(hit and hit[1])
        # a fixed-size mark (✓ / ?) – the full name in the tooltips, so the row never changes width
        self.place_res.setText("✓" if ok else ("?" if text else ""))
        self.place_res.setStyleSheet("color:#2e7d4f; font-weight:700;" if ok else "color:#b0413e; font-weight:700;")
        tip = hit[2] if ok else ("המקום לא מזוהה עדיין…" if text else "מאיפה השאלה? המקום בספר מזוהה לבד")
        self.place_res.setToolTip(tip)
        self.place.setToolTip(tip)
        return hit if ok else None

    def clear(self) -> None:
        if self.note is None:
            return

        def go() -> None:
            self._new_note(self.note.mid, keep_from=self.note, sticky_only=True)
            self.editor.set_note(self.note, focusTo=0)

        self.editor.call_after_note_saved(go)

    # ---- adding

    def add_current(self) -> None:
        if self.editor is not None:
            self.editor.call_after_note_saved(self._do_add)

    def _do_add(self) -> None:
        from anki.notes import NoteFieldsCheckResult
        from aqt.operations.note import add_note
        from aqt.utils import showWarning, tooltip

        note = self.note
        if note is None or note.id:
            return
        check = note.fields_check()
        if check == NoteFieldsCheckResult.EMPTY:
            showWarning("השדה הראשון ריק – כתבו את השאלה.", parent=self)
            return
        if check not in (NoteFieldsCheckResult.NORMAL, NoteFieldsCheckResult.DUPLICATE):
            showWarning("לא ניתן להוסיף את השאלה (בדקו את השדות).", parent=self)
            return
        did = self.deck.currentData()
        hit = None
        if self.place is not None and self.place.text().strip():
            hit = self._read_place()
            if not hit:
                showWarning("המקום לא זוהה – תקנו אותו או מחקו אותו.", parent=self)
                return
            from ..places import store, tags

            note.tags = [t for t in note.tags if not t.startswith(tags.PREFIX)] + [tags.make_tag(hit[0], hit[1])]
            store.learn_from(self.place.text())
            if self.by_place is not None and self.by_place.isChecked():
                from . import saving as actions

                did = actions.deck_for_place(hit[0], hit[1])
            _put("add_place", [self.place.text().strip(), hit[2]])
        exam_only = self.exam_only.isVisible() and self.exam_only.isChecked()
        if exam_only:
            from ..exams import center

            did = center.exam_deck_for(did)

        def ok(_changes: Any) -> None:
            self.added += 1
            tooltip("השאלה נוספה ✔" + (" – למבחנים בלבד" if exam_only else ""), period=1200, parent=self)
            self.count.setText(f"נוספו {self.added} שאלות")
            self._new_note(note.mid, keep_from=note, sticky_only=True)
            nt = self.note.note_type()
            self.editor.set_note(self.note, focusTo=next((i for i, f in enumerate(nt["flds"]) if not f.get("sticky")), 0))
            events.emit("decks_changed")

        add_note(parent=self, note=note, target_deck_id=did).success(ok).run_in_background()

    def cleanup(self) -> None:
        if self.editor is not None:
            try:
                self.editor.cleanup()
            except Exception:
                pass
            self.editor = None


class AddWindow(QDialog):
    def __init__(self, parent: Any = None, did: int | None = None, place_text: str = "", answer: str = "",
                 blank: bool = False) -> None:
        super().__init__(parent or _mw())
        style_dialog(self, "הוספת שאלה – העורך של אנקי", min_width=760)
        self.resize(860, 640)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(8, 8, 8, 8)
        self.panel = AddPanel(self, did, on_close=self.close, place_text=place_text, answer=answer, blank=blank)
        lay.addWidget(self.panel)

    def __getattr__(self, name: str) -> Any:  # note, place, editor, added… live on the panel
        if name == "panel":
            raise AttributeError(name)
        return getattr(self.panel, name)

    def closeEvent(self, evt: Any) -> None:
        self.panel.cleanup()
        super().closeEvent(evt)


def open_add_window(did: int | None = None, place_text: str = "", answer: str = "", blank: bool = False) -> AddWindow:
    w = AddWindow(_mw(), did, place_text, answer, blank)
    events.emit("window_will_show", w)  # (the look part: a window without the frame, if chosen)
    w.show()
    return w


# ---------------------------------------------------------------- inside the home screen
# Anki's editor in place of the add-on's own add page (as in "סדר לימוד" 1.x): the home screen shows an empty
# frame (#sl2-embed) where the page would be, and the panel – a real Qt widget – is laid over exactly that
# frame, and follows it when the window changes. Any other page closes it.

_embed: dict[str, Any] = {"panel": None, "timer": None}

_FRAME_RECT = ("(function(){var e=document.getElementById('sl2-embed'); if(!e) return null;"
               "var r=e.getBoundingClientRect(); return [r.left, r.top, r.width, r.height];})()")


def embedded_open() -> bool:
    return _embed["panel"] is not None


def open_embedded(did: int | None = None, place_text: str = "", blank: bool = False) -> Any:
    """Call after the home screen shows the frame (pages.embed_page)."""
    from aqt.qt import QTimer

    from ..theme.theme import colors

    close_embedded()
    mw = _mw()
    parent = mw.centralWidget()
    panel = AddPanel(parent, did, on_close=close_to_home, place_text=place_text, blank=blank)
    panel.setObjectName("SLEmbeddedAdd")
    panel.setLayoutDirection(Qt.LayoutDirection.RightToLeft)
    panel.setStyleSheet(dialog_qss() + f" #SLEmbeddedAdd {{ background: {colors()['bg']}; }}")
    panel.hide()
    timer = QTimer(panel)
    qconnect(timer.timeout, sync_embedded)
    timer.start(500)
    _embed.update(panel=panel, timer=timer)
    QTimer.singleShot(150, sync_embedded)
    return panel


def sync_embedded() -> None:
    """Put the panel exactly over the frame (and hide it while the frame isn't on the page)."""
    from aqt.qt import QPoint, QRect, QSize

    panel = _embed["panel"]
    mw = _mw()
    if panel is None:
        return

    def got(r: Any) -> None:
        if _embed["panel"] is not panel:
            return
        if not r or not r[2] or not r[3]:
            panel.hide()
            return
        z = mw.web.zoomFactor() or 1.0
        top_left = mw.web.mapTo(panel.parentWidget(), QPoint(int(r[0] * z), int(r[1] * z)))
        rect = QRect(top_left, QSize(int(r[2] * z), int(r[3] * z)))
        if panel.geometry() != rect:
            panel.setGeometry(rect)
        if not panel.isVisible():
            panel.show()
        panel.raise_()

    try:
        mw.web.evalWithCallback(_FRAME_RECT, got)
    except Exception:
        panel.hide()


def close_embedded() -> None:
    panel = _embed["panel"]
    if panel is None:
        return
    _embed.update(panel=None, timer=None)
    try:
        panel.cleanup()
        panel.hide()
        panel.deleteLater()
    except RuntimeError:
        pass


def close_to_home() -> None:
    from ..core import events

    close_embedded()
    events.emit("home_open", {"a": "dash"})
