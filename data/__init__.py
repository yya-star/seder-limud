"""Backup, import and export.

  backup        a full backup now (or daily / weekly by itself), the daily copy outside Anki's folder, restoring
  folderimport  a whole folder of .apkg files, into study or the exams-only decks
  kl            importing from "קל לזכור" (questions, place, history, next review)
  export        Word / PDF, by decks or by places in the books
  borsod        bringing over the settings of "בור סוד", once
  dialogs       the windows, and the "גיבוי" tab in the settings window
"""

from __future__ import annotations

from ..core import config, menu
from ..core.features import Feature
from ..core.qt import later, lazy

config.register({
    "backup_folder": "",
    "backup_keep": 10,
    "backup_include_media": True,
    "backup_auto": 'daily',
    "last_backup": "",
    "daily_copy": True,
    "daily_copy_folder": "",
    "daily_copy_keep": 14,
    "last_daily_copy": "",
    "import_folder": "",
    "export_folder": "",
    "export_font": "David",
    "borsod_settings_offered": False,
})


def _setup() -> None:
    from ..core import settings

    menu.add("data", "⤓  גיבוי מלא עכשיו", lazy("data.backup", "backup_now"))
    menu.add("data", "↺  שחזור מגיבוי…", lazy("data.dialogs", "open_restore"))
    menu.add("data", "📂  פתיחת תיקיית הגיבויים", lazy("data.backup", "open_folder"))
    menu.add("data", "📥  ייבוא תיקייה של חפיסות…", lazy("data.dialogs", "open_folder_import"))
    menu.add("data", "📥  ייבוא מ\"קל לזכור\"…", lazy("data.dialogs", "import_kl"))
    menu.add("data", "✖  ביטול ייבוא מקל לזכור…", lazy("data.dialogs", "undo_kl"))
    menu.add("data", "📄  ייצוא ל-Word / PDF…", lazy("data.dialogs", "open_export"))
    menu.add("data", "⇄  העברת ההגדרות מבור סוד…", lambda: lazy("data.borsod", "offer")(force=True))
    settings.add_tab("גיבוי", lazy("data.dialogs", "settings_tab"), order=70)


def _on_profile() -> None:
    from .backup import auto_backup, auto_daily_copy

    auto_daily_copy()
    auto_backup()
    later(4000, lazy("data.borsod", "offer"), "borsod offer")


FEATURE = Feature(
    key="data", title="גיבוי, ייבוא וייצוא", setting="data_enabled", setup=_setup, on_profile=_on_profile,
    on_close=lazy("data.backup", "on_close"),
    description="גיבוי מלא בלחיצה, העתק יומי של הגיבוי לתיקייה מחוץ לאנקי, שחזור (מיזוג או החלפה), ייבוא תיקייה של "
                "חפיסות, ייבוא מ\"קל לזכור\", ייצוא ל-Word ול-PDF, והעברת ההגדרות מבור סוד.")
