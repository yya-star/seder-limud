""""מראה › עיצוב": one place for the interface – an interface style (a ready set), the layers under it (components,
screens, navigation), a link to the colours, and a preview that is the real page (pages.frame with the choices not saved
yet – config.preview), shown small. Choosing a style fills the layers; changing a layer makes it "מותאם אישית"."""

from __future__ import annotations

from typing import Any

from ..core import config
from ..core.config import cfg
from ..core.errors import log_error
from . import interface

PREVIEW_ZOOM = 0.5


def preview_html(values: dict[str, Any], what: str = "home") -> str:
    """The real home screen (or deck page) with these layer values – static (no scripts), for the preview."""
    from ..core.features import is_active
    from . import pages, state, theme_class

    with config.preview(values):
        try:
            if what == "deck" and state.get("current_deck") and data_has_deck(state.get("current_deck")):
                main = pages.deck_page(int(state.get("current_deck")))
            else:
                main = pages.dashboard()
            body = pages.frame(theme_class(), is_active("places"), state.get("side_mode", "decks"), main)
        except Exception:
            log_error("design center preview")
            body = '<p style="padding:20px">לא הצלחתי לצייר את התצוגה המקדימה.</p>'
    from .pages.common import picture

    return picture(body, "html,body{height:100%}")


def data_has_deck(did: Any) -> bool:
    from aqt import mw

    try:
        return bool(mw.col.decks.name_if_exists(int(did)))
    except Exception:
        return False


class _Center:
    """(2.0.54) The design center's parts: the choices (an interface style and the layers), the preview, and what
    connects them – a style fills the layers; a layer changed shows "מותאם אישית"; any change redraws the preview."""

    def __init__(self, page: Any, outer: Any, fit_width: bool) -> None:
        self.page, self.fit = page, fit_width
        self.pending: dict[str, Any] = interface.current()
        self.choices = interface.layer_choices()
        self.busy = False
        outer.addWidget(self._controls(), 2)
        outer.addWidget(self._preview(), 3)
        self._connect()
        self.show_style()
        self.redraw()

    # ---------------------------------------------------------------- the choices

    def _controls(self) -> Any:
        from aqt.qt import QFormLayout, QGroupBox, QLabel, QListWidget, QListWidgetItem, QPushButton, QVBoxLayout, \
            QWidget, Qt, QComboBox

        controls = QWidget(self.page)
        side = QVBoxLayout(controls)
        side.setContentsMargins(0, 0, 0, 0)
        heading = QLabel("<b>סגנון ממשק</b> – מכוון את כל השכבות בבת אחת; אפשר לשנות כל שכבה בנפרד.")
        heading.setWordWrap(self.fit)
        side.addWidget(heading)
        self.styles = styles = QListWidget()
        styles.setLayoutDirection(Qt.LayoutDirection.RightToLeft)
        for key, name, desc, _p in interface.PRESETS + [interface.CUSTOM + ({},)]:
            item = QListWidgetItem(name if self.fit else f"{name}\n{desc}")
            item.setData(Qt.ItemDataRole.UserRole, key)
            item.setToolTip(desc)
            styles.addItem(item)
        styles.setWordWrap(True)
        styles.setMinimumHeight(132 if self.fit else 230)
        if self.fit:
            styles.setMaximumHeight(165)
        side.addWidget(styles)
        self.description = QLabel()
        self.description.setWordWrap(True)
        if self.fit:
            side.addWidget(self.description)
        self.combos: dict[str, Any] = {}
        for title, keys in interface.LAYERS:
            box = QGroupBox(title)
            form = QFormLayout(box)
            if self.fit:
                form.setRowWrapPolicy(QFormLayout.RowWrapPolicy.WrapLongRows)
                form.setFieldGrowthPolicy(QFormLayout.FieldGrowthPolicy.AllNonFixedFieldsGrow)
            for k in keys:
                label, opts = self.choices[k]
                cb = QComboBox()  # (narrow window: fitted with every combo box – settings_form.adapt_controls)
                for v, text in opts:
                    cb.addItem(text, v)
                cb.setCurrentIndex(max(0, cb.findData(self.pending.get(k))))
                self.combos[k] = cb
                form.addRow(label, cb)
            side.addWidget(box)
        self.colours = QPushButton("צבעים…")
        self.colours.setToolTip("הערכה והצבעים האישיים – בלשונית \"מראה › צבעים\" (נפרדים מהפריסה)")
        side.addWidget(self.colours)
        side.addStretch()
        return controls

    # ---------------------------------------------------------------- the preview

    def _preview(self) -> Any:
        from aqt.qt import QButtonGroup, QHBoxLayout, QLabel, QRadioButton, QTimer, QVBoxLayout, QWidget, qconnect
        from aqt.webview import AnkiWebView

        preview = QWidget(self.page)
        right = QVBoxLayout(preview)
        right.setContentsMargins(0, 0, 0, 0)
        which = QHBoxLayout()
        which.addWidget(QLabel("תצוגה מקדימה:"))
        self.group = QButtonGroup(self.page)
        for n, (text, key) in enumerate((("דף הבית", "home"), ("דף חפיסה", "deck"))):
            rb = QRadioButton(text)
            rb.setProperty("what", key)
            rb.setChecked(n == 0)
            self.group.addButton(rb)
            which.addWidget(rb)
        which.addStretch()
        right.addLayout(which)
        self.web = AnkiWebView(parent=self.page, title="sl2_design_preview")
        if self.fit:
            self.web.setMinimumHeight(240)
        else:
            self.web.setMinimumSize(420, 320)
        right.addWidget(self.web, 1)
        self.note = QLabel("")
        self.note.setWordWrap(True)
        self.note.setObjectName("SLMuted")
        right.addWidget(self.note)
        self.timer = QTimer(self.page)
        self.timer.setSingleShot(True)
        self.timer.setInterval(200)
        qconnect(self.timer.timeout, self.redraw)
        return preview

    def redraw(self) -> None:
        what = next((b.property("what") for b in self.group.buttons() if b.isChecked()), "home")
        try:
            self.web.setHtml(preview_html(self.pending, what))
            self.web.setZoomFactor(PREVIEW_ZOOM)
        except Exception:
            log_error("design center: draw")
        if self.fit:
            for cb in self.combos.values():
                cb.setToolTip(cb.currentText())
        review = dict(self.choices["review_layout"][1]).get(self.pending.get("review_layout"), "")
        self.note.setText(f"מסך הלימוד: {review}. הצבעים – מהערכה שנבחרה ב\"מראה › צבעים\".")

    # ---------------------------------------------------------------- what connects them

    def _connect(self) -> None:
        from aqt.qt import qconnect

        for k, cb in self.combos.items():
            qconnect(cb.currentIndexChanged, lambda _i, k=k: self.on_combo(k))
        qconnect(self.styles.currentRowChanged, self.on_style)
        qconnect(self.group.buttonClicked, lambda _b: self.timer.start())
        qconnect(self.colours.clicked, lambda _checked=False: self._open_tab("מראה › צבעים"))

    def _open_tab(self, name: str) -> None:
        from ..core.ui import show_tab

        show_tab(self.page, name)

    def _key(self, row: int) -> str:
        from aqt.qt import Qt

        return self.styles.item(row).data(Qt.ItemDataRole.UserRole)

    def show_style(self) -> None:
        """Mark the interface style that the layers make (or "מותאם אישית")."""
        key = interface.preset_of(self.pending)
        self.busy = True
        for row in range(self.styles.count()):
            if self._key(row) == key:
                self.styles.setCurrentRow(row)
        self.busy = False
        if self.fit and self.styles.currentItem() is not None:
            self.description.setText(self.styles.currentItem().toolTip())

    def select_style(self, key: str) -> None:
        for row in range(self.styles.count()):
            if self._key(row) == key:
                self.styles.setCurrentRow(row)

    def on_combo(self, k: str) -> None:
        self.pending[k] = self.combos[k].currentData()
        self.show_style()
        self.timer.start()

    def on_style(self, row: int) -> None:
        if self.busy or row < 0:
            return
        values = interface.preset_values(self._key(row))
        if self.fit:
            self.description.setText(self.styles.item(row).toolTip())
        if not values:  # "מותאם אישית": the layers stay as they are
            return
        self.pending.update(values)
        for k, v in values.items():
            cb = self.combos[k]
            cb.blockSignals(True)
            cb.setCurrentIndex(max(0, cb.findData(v)))
            cb.blockSignals(False)
        self.timer.start()

    def save(self) -> bool:
        changed = {k: v for k, v in self.pending.items() if v != cfg(k)}
        if not changed:
            return False
        config.set_many(changed)
        try:
            from . import _settings_saved
            from ..theme.looks import redraw as redraw_look

            _settings_saved(changed)  # the home page, the menus
            redraw_look()
        except Exception:
            log_error("design center: apply")
        return False


def build(parent: Any) -> Any:
    from aqt.qt import QBoxLayout, QHBoxLayout, QWidget

    fit_width = bool(cfg("fit_narrow_ui"))

    class ResponsivePage(QWidget):
        # (2.0.52) the preview stays beside the choices – seen while choosing – down to a really small width
        def resizeEvent(self, event):
            super().resizeEvent(event)
            direction = (QBoxLayout.Direction.LeftToRight if event.size().width() >= 460
                         else QBoxLayout.Direction.TopToBottom)
            if outer.direction() != direction:
                outer.setDirection(direction)

    page = ResponsivePage() if fit_width else QWidget(parent)
    outer = QBoxLayout(QBoxLayout.Direction.LeftToRight, page) if fit_width else QHBoxLayout(page)
    c = _Center(page, outer, fit_width)
    page.center = c
    page.save, page.select_style = c.save, c.select_style
    page.web, page.combos, page.styles, page.pending = c.web, c.combos, c.styles, c.pending
    if not fit_width:
        return page
    from ..core.ui import scrolled

    return scrolled(parent, page, web=c.web, combos=c.combos, styles=c.styles, pending=c.pending,
                    select_style=c.select_style)
