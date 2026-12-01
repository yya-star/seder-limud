"""A settings tab built from a short list of fields – each part declares its own:

    settings.add_fields("תזמון", [
        Field("skip_yomtov", "דילוג על ימים טובים", "bool", tip="…"),
        Field("daily_goal", "יעד יומי", "int", lo=1, hi=2000),
        Field("off_day_mode", "חזרה שנופלת על יום חופש", "choice", choices=[("before", "להקדים"), …]),
        Field("study_days", "ימי לימוד", "days"),
        Action("חופשות והפסקות…", open_vacations),
    ], order=20)

Kinds: bool, int, choice, text, days (weekday boxes), order (ticked items in an order the user
sets, with ▲ ▼; choices gives every possible item). An Action is a button.
On save only changed values are written (one write), and on_save callbacks run.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Callable

from .config import cfg, set_many


@dataclass
class Field:
    key: str
    label: str
    kind: str = "bool"
    tip: str = ""
    choices: list[tuple[Any, str]] = field(default_factory=list)
    lo: int = 0
    hi: int = 9999
    restart: bool = False


@dataclass
class Action:
    label: str
    fn: Callable[[], Any]
    tip: str = ""


@dataclass
class Heading:
    text: str


DAY_NAMES = [(6, "ראשון"), (0, "שני"), (1, "שלישי"), (2, "רביעי"), (3, "חמישי"), (4, "שישי"), (5, "שבת")]


def adapt_controls(page: Any) -> None:
    from aqt.qt import QCheckBox, QComboBox, QFormLayout, QHBoxLayout, QLabel, QSizePolicy, QSpinBox, QWidget, Qt

    class CheckCaption(QLabel):
        def __init__(self, checkbox: Any) -> None:
            super().__init__(checkbox.text())
            self.checkbox = checkbox
            self.setTextFormat(Qt.TextFormat.PlainText)
            self.setWordWrap(True)
            self.setBuddy(checkbox)
            self.setToolTip(checkbox.toolTip())

        def mouseReleaseEvent(self, event: Any) -> None:
            if event.button() == Qt.MouseButton.LeftButton:
                self.checkbox.setFocus()
                self.checkbox.click()
            super().mouseReleaseEvent(event)

    for form in page.findChildren(QFormLayout):
        form.setRowWrapPolicy(QFormLayout.RowWrapPolicy.WrapLongRows)
        form.setFieldGrowthPolicy(QFormLayout.FieldGrowthPolicy.FieldsStayAtSizeHint)
        for row in range(form.rowCount()):
            item = form.itemAt(row, QFormLayout.ItemRole.LabelRole)
            if item is not None and isinstance(item.widget(), QLabel):
                item.widget().setWordWrap(True)
    for combo in page.findChildren(QComboBox):
        combo.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)
        combo.setMinimumContentsLength(13)
        combo.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Fixed)
        combo.view().setTextElideMode(Qt.TextElideMode.ElideRight)
        for index in range(combo.count()):
            combo.setItemData(index, combo.itemText(index), Qt.ItemDataRole.ToolTipRole)
    for spin in page.findChildren(QSpinBox):
        spin.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)
    for checkbox in page.findChildren(QCheckBox):
        if len(checkbox.text()) < 50:
            continue
        parent = checkbox.parentWidget()
        layout = parent.layout()
        if layout is None:
            continue
        row = QWidget(parent)
        if layout.replaceWidget(checkbox, row) is None:
            row.deleteLater()
            continue
        contents = QHBoxLayout(row)
        contents.setContentsMargins(0, 0, 0, 0)
        caption = CheckCaption(checkbox)
        checkbox.setAccessibleName(checkbox.text())
        checkbox.setText("")
        contents.addWidget(checkbox, 0, Qt.AlignmentFlag.AlignTop)
        contents.addWidget(caption, 1)


def build(parent: Any, title_text: str, items: list, intro: str = "",
          on_save: Callable[[dict], Any] | None = None) -> Any:
    from aqt.qt import (QCheckBox, QComboBox, QFormLayout, QGridLayout, QHBoxLayout, QLineEdit, QScrollArea, QSpinBox,
                        QVBoxLayout, QWidget)

    from .ui import button, label, note, title

    narrow = bool(cfg("fit_narrow_ui"))
    page = QWidget(parent)
    v = QVBoxLayout(page)
    v.addWidget(title(title_text))
    if intro:
        v.addWidget(note(intro))
    form = QFormLayout()
    form.setSpacing(9)
    v.addLayout(form)
    getters: dict[str, Callable[[], Any]] = {}
    widgets: dict[str, Any] = {}
    for it in items:
        if isinstance(it, Heading):
            h = label(it.text)
            f = h.font()
            f.setBold(True)
            h.setFont(f)
            form.addRow(h)
            continue
        if isinstance(it, Action):
            b = button(it.label, it.fn, tip=it.tip)
            form.addRow("", b)
            continue
        val = cfg(it.key)
        if it.kind == "bool":
            w = QCheckBox(it.label)
            w.setChecked(bool(val))
            getters[it.key] = w.isChecked
            form.addRow(w)
        elif it.kind == "int":
            w = QSpinBox()
            w.setRange(it.lo, it.hi)
            w.setValue(int(val or 0))
            getters[it.key] = w.value
            form.addRow(it.label, w)
        elif it.kind == "choice":
            w = QComboBox()
            for k, text in it.choices:
                w.addItem(text, k)
            idx = next((i for i, (k, _t) in enumerate(it.choices) if k == val), 0)
            w.setCurrentIndex(idx)
            getters[it.key] = w.currentData
            form.addRow(it.label, w)
        elif it.kind == "days":
            w = QWidget()
            row = QGridLayout(w) if narrow else QHBoxLayout(w)
            row.setContentsMargins(0, 0, 0, 0)
            boxes = []
            chosen = {int(x) for x in (val or [])}
            for index, (wd, name) in enumerate(DAY_NAMES):
                cb = QCheckBox(name)
                cb.setChecked(wd in chosen)
                if narrow:
                    row.addWidget(cb, index // 4, index % 4)
                else:
                    row.addWidget(cb)
                boxes.append((wd, cb))
            if not narrow:
                row.addStretch()
            getters[it.key] = lambda boxes=boxes: sorted(wd for wd, cb in boxes if cb.isChecked())
            form.addRow(it.label, w)
        elif it.kind == "order":
            from aqt.qt import QAbstractItemView, QListWidget, QListWidgetItem, Qt

            w = QWidget()
            row = QHBoxLayout(w)
            row.setContentsMargins(0, 0, 0, 0)
            lst = QListWidget()
            lst.setDragDropMode(QAbstractItemView.DragDropMode.InternalMove)
            lst.setMinimumHeight(min(320, 26 * len(it.choices) + 8))
            labels = dict(it.choices)
            chosen = [k for k in (val or []) if k in labels]
            for k in chosen + [k for k, _t in it.choices if k not in chosen]:
                li = QListWidgetItem(labels[k])
                li.setData(Qt.ItemDataRole.UserRole, k)
                li.setFlags(li.flags() | Qt.ItemFlag.ItemIsUserCheckable)
                li.setCheckState(Qt.CheckState.Checked if k in chosen else Qt.CheckState.Unchecked)
                lst.addItem(li)
            col_ = QVBoxLayout()

            def move(lst=lst, d: int = -1) -> None:
                r = lst.currentRow()
                if r < 0 or not 0 <= r + d < lst.count():
                    return
                li = lst.takeItem(r)
                lst.insertItem(r + d, li)
                lst.setCurrentRow(r + d)

            col_.addWidget(button("▲", lambda lst=lst: move(lst, -1), tip="למעלה (מוקדם יותר בשורה)"))
            col_.addWidget(button("▼", lambda lst=lst: move(lst, 1), tip="למטה (מאוחר יותר בשורה)"))
            col_.addStretch()
            row.addWidget(lst, 1)
            row.addLayout(col_)
            getters[it.key] = lambda lst=lst: [lst.item(i).data(Qt.ItemDataRole.UserRole) for i in range(lst.count())
                                               if lst.item(i).checkState() == Qt.CheckState.Checked]
            w.list = lst  # type: ignore[attr-defined]
            form.addRow(it.label, w)
        else:  # text
            w = QLineEdit(str(val or ""))
            getters[it.key] = lambda w=w: w.text().strip()
            form.addRow(it.label, w)
        widgets[it.key] = w
        if it.tip:
            w.setToolTip(it.tip)
            form.addRow("", note(it.tip))
    v.addStretch()

    def save() -> bool:
        changed = {k: g() for k, g in getters.items() if g() != cfg(k)}
        if changed:
            set_many(changed)
            if on_save:
                on_save(changed)
        return any(it.restart for it in items if isinstance(it, Field) and it.key in changed)

    sa = QScrollArea(parent)
    sa.setWidgetResizable(True)
    sa.setWidget(page)
    sa.save = save  # type: ignore[attr-defined]
    sa.widgets = widgets  # type: ignore[attr-defined]
    return sa
