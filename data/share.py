"""Sharing a deck as a file (from 1.x): an .apkg with the questions and their pictures, without your
progress – whoever opens it in Anki gets the deck as new."""

from __future__ import annotations

import os
from typing import Any

from ..core.config import cfg, set_cfg


def share_deck(parent: Any, did: int) -> None:
    from anki.collection import DeckIdLimit, ExportAnkiPackageOptions
    from aqt import mw
    from aqt.operations import QueryOp
    from aqt.qt import QDesktopServices, QFileDialog, QUrl
    from aqt.utils import tooltip

    name = mw.col.decks.name(did).split("::")[-1]
    start = cfg("export_folder") or os.path.expanduser("~")
    path, _ = QFileDialog.getSaveFileName(parent, "שיתוף חפיסה", os.path.join(start, f"{name}.apkg"),
                                          "חפיסת אנקי (*.apkg)")
    if not path:
        return
    if not path.lower().endswith(".apkg"):
        path += ".apkg"
    set_cfg("export_folder", os.path.dirname(path))
    opts = ExportAnkiPackageOptions(with_scheduling=False, with_deck_configs=False, with_media=True, legacy=False)

    def done(count: Any) -> None:
        tooltip(f"נשמר קובץ לשיתוף ({count} שאלות) ✔<br>מי שיפתח אותו באנקי יקבל את החפיסה – בלי ההתקדמות שלכם",
                parent=mw, period=4000)
        QDesktopServices.openUrl(QUrl.fromLocalFile(os.path.dirname(path)))

    QueryOp(parent=parent,
            op=lambda col: col.export_anki_package(out_path=path, options=opts, limit=DeckIdLimit(deck_id=did)),
            success=done).with_progress("שומר…").run_in_background()
