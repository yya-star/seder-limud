"""Backups: a full one on request (questions, schedule and pictures), a daily copy of
Anki's own backup outside Anki's folder, and restoring (merging or replacing).

The file work (copy, check, rotate) is pure and can run in the background.
"""

from __future__ import annotations

import glob
import json
import os
import shutil
import time
import zipfile
from typing import Any

from ..core.config import cfg, set_cfg
from ..core.errors import log_error, user_dir
from ..core.qt import later
from ..core.qt import mw as _mw

PREFIX = "גיבוי סדר לימוד"
DAILY_PREFIX = "העתק יומי סדר לימוד"
SIDE_FILES = ("exam_history.json", "home_state.json")


# ---------------------------------------------------------------- pure file work


def rotate(folder: str, prefix: str, keep: int) -> list[str]:
    """Delete the oldest files beyond keep. → the files deleted."""
    files = sorted(glob.glob(os.path.join(folder, prefix + " *.colpkg")))
    gone = files[:-keep] if keep > 0 else []
    for f in gone:
        try:
            os.remove(f)
            if prefix == PREFIX:
                for name in SIDE_FILES:
                    side = f + "." + name
                    if os.path.isfile(side):
                        os.remove(side)
        except OSError:
            log_error("backup rotate")
    return gone


def newest(folder: str) -> str | None:
    files = glob.glob(os.path.join(folder, "*.colpkg"))
    return max(files, key=os.path.getmtime) if files else None


def verify(src: str, dst: str) -> bool:
    """Same size, and the copy opens as a zip without errors."""
    try:
        if os.path.getsize(src) != os.path.getsize(dst):
            return False
        with zipfile.ZipFile(dst) as z:
            return z.testzip() is None
    except (OSError, zipfile.BadZipFile):
        return False


def copy_job(src: str, folder: str, day: str, keep: int) -> str:
    """Copy src to "<folder>/העתק יומי סדר לימוד <day>.colpkg", check it, keep the last ones."""
    os.makedirs(folder, exist_ok=True)
    dst = os.path.join(folder, f"{DAILY_PREFIX} {day}.colpkg")
    tmp = dst + ".tmp"
    shutil.copy2(src, tmp)
    if not verify(src, tmp):
        os.remove(tmp)
        raise RuntimeError("the copy did not pass the check")
    os.replace(tmp, dst)
    rotate(folder, DAILY_PREFIX, keep)
    return dst


def backups_in(folder: str) -> list[str]:
    """The add-on's backups and daily copies in a folder, newest first."""
    files = glob.glob(os.path.join(folder, PREFIX + " *.colpkg")) + glob.glob(os.path.join(folder, DAILY_PREFIX + " *.colpkg"))
    return sorted(files, key=os.path.getmtime, reverse=True)


def merge_history(theirs: list[dict], mine: list[dict]) -> list[dict]:
    """Exam history from a backup added to the current one, without doubles."""
    def key(e: dict) -> str:
        return json.dumps(e, sort_keys=True, ensure_ascii=False)

    seen = {key(e) for e in mine}
    merged = list(mine)
    for e in theirs:
        k = key(e)
        if k not in seen:
            merged.append(e)
            seen.add(k)
    return merged


# ---------------------------------------------------------------- folders


def default_daily_folder() -> str:
    from aqt.qt import QStandardPaths

    desk = QStandardPaths.writableLocation(QStandardPaths.StandardLocation.DesktopLocation) or os.path.expanduser("~")
    return os.path.join(desk, "סדר לימוד – גיבויים")


def daily_folder() -> str:
    return (cfg("daily_copy_folder") or "").strip() or default_daily_folder()


def backup_folder() -> str:
    """Where full backups go: the chosen folder, else the daily copies' folder."""
    f = (cfg("backup_folder") or "").strip()
    return f if f and os.path.isdir(f) else daily_folder()


def open_folder(folder: str | None = None) -> None:
    from aqt.qt import QDesktopServices, QUrl

    folder = folder or backup_folder()
    os.makedirs(folder, exist_ok=True)
    QDesktopServices.openUrl(QUrl.fromLocalFile(folder))


# ---------------------------------------------------------------- a full backup now


def backup_now(parent: Any = None, folder: str | None = None, on_done: Any = None) -> None:
    """Questions, schedule and (by the setting) pictures, to one .colpkg file."""
    from aqt import gui_hooks
    from aqt.operations import QueryOp
    from aqt.utils import showWarning, tooltip

    mw = _mw()
    parent = parent or mw
    folder = folder or backup_folder()
    os.makedirs(folder, exist_ok=True)
    out = os.path.join(folder, f"{PREFIX} {time.strftime('%Y-%m-%d %H-%M-%S')}.colpkg")
    media = bool(cfg("backup_include_media"))

    def done(_: object) -> None:
        mw.reopen()
        set_cfg("last_backup", time.strftime("%Y-%m-%d %H:%M"))
        for name in SIDE_FILES:
            src = os.path.join(user_dir(), name)
            if os.path.exists(src):
                try:
                    dst = out + "." + name
                    tmp = dst + ".tmp"
                    shutil.copy2(src, tmp)
                    os.replace(tmp, dst)
                except OSError:
                    log_error("backup side file")
        rotate(folder, PREFIX, int(cfg("backup_keep") or 10))
        size = os.path.getsize(out) / (1024 * 1024) if os.path.exists(out) else 0
        tooltip(f"הגיבוי נשמר ✔<br>{os.path.basename(out)}<br>({size:.1f} MB)", parent=mw, period=4000)
        if on_done:
            on_done(out)

    def failed(exc: Exception) -> None:
        mw.reopen()
        showWarning(f"הגיבוי נכשל:\n{exc}", parent=parent)

    gui_hooks.collection_will_temporarily_close(mw.col)
    QueryOp(parent=parent, op=lambda col: col.export_collection_package(out, include_media=media, legacy=False),
            success=done).failure(failed).with_progress("מגבה…").run_in_background()


def days_since_backup() -> int | None:
    """Calendar days since the last full backup (0 = today); None if there was none."""
    import datetime as dt

    last = cfg("last_backup")
    if not last:
        return None
    try:
        then = dt.datetime.strptime(last, "%Y-%m-%d %H:%M").date()
    except (TypeError, ValueError):
        return None
    return max(0, (dt.date.today() - then).days)


def last_backup_text() -> str:
    if not cfg("last_backup"):
        return "עדיין לא נעשה גיבוי מלא"
    days = days_since_backup()
    if days is None:
        return ""
    return "גיבוי מלא אחרון: " + ("היום" if days <= 0 else "אתמול" if days == 1 else f"לפני {days} ימים")


# ---------------------------------------------------------------- the automatic full backup

AUTO_GAP = {"daily": 1, "weekly": 7}  # setting backup_auto → days between backups
_auto = {"armed": False}


def backup_due() -> bool:
    gap = AUTO_GAP.get(cfg("backup_auto") or "")
    if not gap:
        return False
    days = days_since_backup()
    return days is None or days >= gap


def on_close() -> None:
    """The profile closes: its half-hourly check stops (core/qt.later), so the next profile arms its own."""
    _auto["armed"] = False


def auto_backup(delay_ms: int = 8000) -> None:
    """Daily / weekly full backup, by the setting. It needs the collection to close for a moment,
    so it waits for a calm screen (the deck list or a deck's page) and checks again every half hour
    while Anki stays open."""
    if _auto["armed"] or cfg("backup_auto") not in AUTO_GAP:
        return
    _auto["armed"] = True

    def check() -> None:
        mw = _mw()
        if mw.col is None or cfg("backup_auto") not in AUTO_GAP:
            _auto["armed"] = False  # profile closed, or switched off: the next profile opening re-arms it
            return
        try:
            if backup_due() and mw.state in ("deckBrowser", "overview"):
                backup_now(mw)
        except Exception:
            log_error("auto backup")
        later(30 * 60 * 1000, check, "auto backup")

    later(delay_ms, check, "auto backup")  # (2.0.37: stops with its profile; on_close re-arms the next one)


# ---------------------------------------------------------------- the daily copy


def _anki_backups() -> str:
    return _mw().pm.backupFolder()


def daily_copy(force: bool = False) -> str | None:
    """Copy Anki's newest backup now (in the foreground). → the copy, or None. Never raises."""
    try:
        today = time.strftime("%Y-%m-%d")
        if not force and (not cfg("daily_copy") or cfg("last_daily_copy") == today):
            return None
        src = newest(_anki_backups())
        if not src:
            return None
        dst = copy_job(src, daily_folder(), today, int(cfg("daily_copy_keep") or 14))
        set_cfg("last_daily_copy", today)
        return dst
    except Exception:
        log_error("daily copy")
        return None


def auto_daily_copy(delay_ms: int = 20000) -> None:
    """When the profile opens: a little later and in the background, so Anki doesn't pause."""

    if not cfg("daily_copy"):
        return

    def start() -> None:
        from aqt.operations import QueryOp

        today = time.strftime("%Y-%m-%d")
        if not cfg("daily_copy") or cfg("last_daily_copy") == today:
            return
        src = newest(_anki_backups())
        if not src:
            return
        folder, keep = daily_folder(), int(cfg("daily_copy_keep") or 14)

        def failed(exc: Exception) -> None:
            try:
                raise exc
            except Exception:
                log_error("daily copy")

        QueryOp(parent=_mw(), op=lambda _c: copy_job(src, folder, today, keep),
                success=lambda dst: set_cfg("last_daily_copy", today) if dst else None) \
            .failure(failed).without_collection().run_in_background()

    later(delay_ms, start, "daily copy")


# ---------------------------------------------------------------- restoring


def _side(path: str, name: str) -> str | None:
    # Legacy shared side files cannot be reliably matched to a backup.
    if name not in SIDE_FILES or not path.lower().endswith(".colpkg"):
        return None
    p = path + "." + name
    return p if os.path.exists(p) else None


def _merge_exam_history(path: str) -> int:
    side = _side(path, "exam_history.json")
    if not side:
        return 0
    try:
        mine_path = os.path.join(user_dir(), "exam_history.json")
        with open(side, encoding="utf-8") as f:
            theirs = json.load(f)
        mine = []
        if os.path.exists(mine_path):
            with open(mine_path, encoding="utf-8") as f:
                mine = json.load(f)
        if not all(isinstance(rows, list) and all(isinstance(e, dict) for e in rows)
                   for rows in (theirs, mine)):
            raise ValueError("invalid exam history")
        merged = merge_history(theirs, mine)
        if merged != mine:
            tmp = mine_path + ".restore.tmp"
            with open(tmp, "w", encoding="utf-8") as f:
                json.dump(merged, f, ensure_ascii=False)
            os.replace(tmp, mine_path)
        return len(merged) - len(mine)
    except Exception:
        log_error("restore exam history")
        return 0


def merge(path: str, parent: Any = None, on_done: Any = None) -> None:
    """Add what is in the backup without deleting anything; questions already here are
    not doubled, and one changed later in the backup is updated."""
    from anki.collection import ImportAnkiPackageOptions, ImportAnkiPackageRequest
    from anki.import_export_pb2 import ImportAnkiPackageUpdateCondition as Cond
    from aqt.operations import CollectionOp
    from aqt.utils import showInfo

    opts = ImportAnkiPackageOptions(
        merge_notetypes=False, with_scheduling=True, with_deck_configs=True,
        update_notes=Cond.IMPORT_ANKI_PACKAGE_UPDATE_CONDITION_IF_NEWER,
        update_notetypes=Cond.IMPORT_ANKI_PACKAGE_UPDATE_CONDITION_IF_NEWER)

    def done(out: Any) -> None:
        log = out.log
        same = len(log.duplicate) + len(log.first_field_match) + len(log.conflicting)
        hist = _merge_exam_history(path)
        lines = ["הגיבוי מוזג ✔ – שום דבר לא נמחק.", "", f"שאלות שנוספו: {len(log.new)}"]
        if log.updated:
            lines.append(f"שאלות שעודכנו (בגיבוי היו חדשות יותר): {len(log.updated)}")
        if same:
            lines.append(f"שאלות שכבר היו: {same}")
        if hist:
            lines.append(f"מבחנים שנוספו להיסטוריה: {hist}")
        if on_done:
            on_done(out)
        else:
            showInfo("\n".join(lines), parent=parent or _mw(), title="שחזור מגיבוי")

    CollectionOp(parent or _mw(), lambda col: col.import_anki_package(
        ImportAnkiPackageRequest(package_path=path, options=opts))).success(done).run_in_background()


def replace(path: str, parent: Any = None) -> None:
    """Anki's own full restore (Anki saves a backup of the current collection first)."""
    from aqt.utils import askUser

    if not askUser("להחליף את כל האוסף הנוכחי בגיבוי?\n\nכל מה שנוסף או השתנה אחרי הגיבוי יימחק.\n"
                   "(אנקי שומר לפני כן גיבוי של המצב הנוכחי.)\n"
                   "היסטוריית המבחנים המקומית תישאר ללא שינוי.", parent=parent or _mw(), defaultno=True,
                   title="החלפה מלאה"):
        return
    # Anki owns the asynchronous full restore. No verified success callback is
    # available here; never overwrite local history before the restore succeeds.
    from aqt.import_export.importing import ColpkgImporter

    ColpkgImporter._import(_mw(), path)
