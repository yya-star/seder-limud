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
    from . import pages, state, theme_class, _addon_url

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
    css = "".join(f'<link rel="stylesheet" href="{_addon_url(p)}">' for p in ("home/web/home.css", "home/web/designs.css"))
    # a picture of the page: nothing in it reacts to the mouse
    return (f'<!doctype html><html dir="rtl"><head><meta charset="utf-8">{css}'
            '<style>html,body{margin:0;height:100%;overflow:hidden} #sl2, #sl2 *{pointer-events:none!important}</style>'
            f'</head><body>{body}</body></html>')


def data_has_deck(did: Any) -> bool:
    from aqt import mw

    try:
        return bool(mw.col.decks.name_if_exists(int(did)))
    except Exception:
        return False


def build(parent: Any) -> Any:
    from aqt.qt import (QBoxLayout, QButtonGroup, QComboBox, QFormLayout, QGroupBox, QHBoxLayout, QLabel, QListWidget,
                        QListWidgetItem, QPushButton, QRadioButton, QScrollArea, QSizePolicy, QTabWidget, QTimer,
                        QVBoxLayout, QWidget, Qt, qconnect)
    from aqt.webview import AnkiWebView

    fit_width = bool(cfg("fit_narrow_ui"))

    class ResponsivePage(QWidget):
        def resizeEvent(self, event):
            super().resizeEvent(event)
            direction = (QBoxLayout.Direction.LeftToRight if event.size().width() >= 720
                         else QBoxLayout.Direction.TopToBottom)
            if outer.direction() != direction:
                outer.setDirection(direction)

    page = ResponsivePage() if fit_width else QWidget(parent)
    outer = QBoxLayout(QBoxLayout.Direction.TopToBottom, page) if fit_width else QHBoxLayout(page)
    controls = QWidget(page)
    side = QVBoxLayout(controls)
    side.setContentsMargins(0, 0, 0, 0)
    outer.addWidget(controls, 2)

    heading = QLabel("<b>סגנון ממשק</b> – מכוון את כל השכבות בבת אחת; אפשר לשנות כל שכבה בנפרד.")
    heading.setWordWrap(fit_width)
    side.addWidget(heading)
    styles = QListWidget()
    styles.setLayoutDirection(Qt.LayoutDirection.RightToLeft)
    for key, name, desc, _p in interface.PRESETS + [interface.CUSTOM + ({},)]:
        item = QListWidgetItem(name if fit_width else f"{name}\n{desc}")
        item.setData(Qt.ItemDataRole.UserRole, key)
        item.setToolTip(desc)
        styles.addItem(item)
    styles.setWordWrap(True)
    styles.setMinimumHeight(132 if fit_width else 230)
    if fit_width:
        styles.setMaximumHeight(165)
    side.addWidget(styles)
    description = QLabel()
    description.setWordWrap(True)
    if fit_width:
        side.addWidget(description)

    pending: dict[str, Any] = interface.current()
    combos: dict[str, Any] = {}
    choices = interface.layer_choices()
    for title, keys in interface.LAYERS:
        box = QGroupBox(title)
        form = QFormLayout(box)
        if fit_width:
            form.setRowWrapPolicy(QFormLayout.RowWrapPolicy.WrapLongRows)
            form.setFieldGrowthPolicy(QFormLayout.FieldGrowthPolicy.AllNonFixedFieldsGrow)
        for k in keys:
            label, opts = choices[k]
            cb = QComboBox()
            if fit_width:
                cb.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)
                cb.setMinimumContentsLength(10)
                cb.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
                cb.view().setTextElideMode(Qt.TextElideMode.ElideRight)
            for v, text in opts:
                cb.addItem(text, v)
                if fit_width:
                    cb.setItemData(cb.count() - 1, text, Qt.ItemDataRole.ToolTipRole)
            i = cb.findData(pending.get(k))
            cb.setCurrentIndex(max(0, i))
            combos[k] = cb
            form.addRow(label, cb)
        side.addWidget(box)
    colours = QPushButton("צבעים…")
    colours.setToolTip("הערכה והצבעים האישיים – בלשונית \"מראה › צבעים\" (נפרדים מהפריסה)")
    side.addWidget(colours)
    side.addStretch()

    preview = QWidget(page)
    right = QVBoxLayout(preview)
    right.setContentsMargins(0, 0, 0, 0)
    outer.addWidget(preview, 3)
    which = QHBoxLayout()
    which.addWidget(QLabel("תצוגה מקדימה:"))
    group = QButtonGroup(page)
    for n, (text, key) in enumerate((("דף הבית", "home"), ("דף חפיסה", "deck"))):
        rb = QRadioButton(text)
        rb.setProperty("what", key)
        rb.setChecked(n == 0)
        group.addButton(rb)
        which.addWidget(rb)
    which.addStretch()
    right.addLayout(which)
    web = AnkiWebView(parent=page, title="sl2_design_preview")
    if fit_width:
        web.setMinimumHeight(240)
    else:
        web.setMinimumSize(420, 320)
    right.addWidget(web, 1)
    note = QLabel("")
    note.setWordWrap(True)
    note.setObjectName("SLMuted")
    right.addWidget(note)
    page.web, page.combos, page.styles, page.pending = web, combos, styles, pending

    busy = {"on": False}

    def show_style() -> None:
        key = interface.preset_of(pending)
        busy["on"] = True
        for row in range(styles.count()):
            if styles.item(row).data(Qt.ItemDataRole.UserRole) == key:
                styles.setCurrentRow(row)
        busy["on"] = False
        if fit_width and styles.currentItem() is not None:
            description.setText(styles.currentItem().toolTip())

    timer = QTimer(page)
    timer.setSingleShot(True)
    timer.setInterval(200)

    def redraw() -> None:
        what = next((b.property("what") for b in group.buttons() if b.isChecked()), "home")
        try:
            web.setHtml(preview_html(pending, what))
            web.setZoomFactor(PREVIEW_ZOOM)
        except Exception:
            log_error("design center: draw")
        if fit_width:
            for cb in combos.values():
                cb.setToolTip(cb.currentText())
        review = dict(choices["review_layout"][1]).get(pending.get("review_layout"), "")
        note.setText(f"מסך הלימוד: {review}. הצבעים – מהערכה שנבחרה ב\"מראה › צבעים\".")

    qconnect(timer.timeout, redraw)

    def on_combo(k: str) -> None:
        pending[k] = combos[k].currentData()
        show_style()
        timer.start()

    for k, cb in combos.items():
        qconnect(cb.currentIndexChanged, lambda _i, k=k: on_combo(k))

    def on_style(row: int) -> None:
        if busy["on"] or row < 0:
            return
        key = styles.item(row).data(Qt.ItemDataRole.UserRole)
        values = interface.preset_values(key)
        if fit_width:
            description.setText(styles.item(row).toolTip())
        if not values:  # "מותאם אישית": the layers stay as they are
            return
        pending.update(values)
        for k, v in values.items():
            cb = combos[k]
            cb.blockSignals(True)
            cb.setCurrentIndex(max(0, cb.findData(v)))
            cb.blockSignals(False)
        timer.start()

    qconnect(styles.currentRowChanged, on_style)
    qconnect(group.buttonClicked, lambda _b: timer.start())

    def open_tab(name: str) -> None:
        tabs = page.window().findChild(QTabWidget)
        if tabs is None:
            return
        for i in range(tabs.count()):
            if tabs.tabText(i) == name:
                tabs.setCurrentIndex(i)

    qconnect(colours.clicked, lambda _checked=False: open_tab("מראה › צבעים"))
    page.select_style = lambda key: [styles.setCurrentRow(r) for r in range(styles.count())
                                     if styles.item(r).data(Qt.ItemDataRole.UserRole) == key]

    def save() -> bool:
        changed = {k: v for k, v in pending.items() if v != cfg(k)}
        if not changed:
            return False
        config.set_many(changed)
        try:
            from . import _settings_saved

            _settings_saved(changed)  # the command strip, Anki's top bar, the home page
            from ..theme.looks import redraw as redraw_look

            redraw_look()
        except Exception:
            log_error("design center: apply")
        return False

    page.save = save
    show_style()
    redraw()
    if not fit_width:
        return page
    scroll = QScrollArea(parent)
    scroll.setWidgetResizable(True)
    scroll.setWidget(page)
    scroll.save = page.save
    scroll.web, scroll.combos, scroll.styles, scroll.pending = web, combos, styles, pending
    scroll.select_style = page.select_style
    return scroll
