"""Importing a whole folder of deck files (.apkg) at once – into study or into the
exams-only decks (from "סדר לימוד" 1.x)."""

from __future__ import annotations

import os
from typing import Any

from ..core.errors import log_error


def find_packages(folder: str, recursive: bool) -> list[str]:
    out: list[str] = []
    if not folder or not os.path.isdir(folder):
        return out
    if recursive:
        for root, dirs, files in os.walk(folder):
            dirs.sort()
            for f in sorted(files):
                if f.lower().endswith(".apkg"):
                    out.append(os.path.join(root, f))
    else:
        for f in sorted(os.listdir(folder)):
            p = os.path.join(folder, f)
            if f.lower().endswith(".apkg") and os.path.isfile(p):
                out.append(p)
    return out


def import_files(col: Any, files: list[str], to_exams: bool, with_scheduling: bool, root: str) -> dict:
    """The import itself (runs in the background). → {"files": [(name, new, updated, existing, error)], "moved": n}."""
    from anki.collection import ImportAnkiPackageOptions, ImportAnkiPackageRequest
    from anki.import_export_pb2 import ImportAnkiPackageUpdateCondition as Cond
    from anki.utils import ids2str

    opts = ImportAnkiPackageOptions(
        merge_notetypes=False, with_scheduling=with_scheduling, with_deck_configs=False,
        update_notes=Cond.IMPORT_ANKI_PACKAGE_UPDATE_CONDITION_IF_NEWER,
        update_notetypes=Cond.IMPORT_ANKI_PACKAGE_UPDATE_CONDITION_IF_NEWER)

    def is_exam(name: str) -> bool:
        return name == root or name.startswith(root + "::")

    res: dict = {"files": [], "moved": 0}
    before = {d.id for d in col.decks.all_names_and_ids()}
    new_nids: list[int] = []
    for path in files:
        name = os.path.basename(path)
        try:
            log = col.import_anki_package(ImportAnkiPackageRequest(package_path=path, options=opts)).log
            new_nids.extend(e.id.nid for e in log.new)
            existing = len(log.duplicate) + len(log.first_field_match) + len(log.conflicting)
            res["files"].append((name, len(log.new), len(log.updated), existing, ""))
        except Exception as e:  # one bad file doesn't stop the rest
            res["files"].append((name, 0, 0, 0, str(e) or e.__class__.__name__))
    if to_exams and new_nids:
        groups: dict[str, list[int]] = {}
        for cid, did in col.db.all(f"select id, did from cards where nid in {ids2str(new_nids)}"):
            dname = col.decks.name(did)
            if not is_exam(dname):
                groups.setdefault(f"{root}::{dname}", []).append(cid)
        for target, cids in groups.items():
            col.set_deck(cids, col.decks.id(target))
            res["moved"] += len(cids)
    # decks only this import made, now empty (moved to the exams, or everything was already here)
    created = sorted((d for d in col.decks.all_names_and_ids() if d.id not in before), key=lambda d: -d.name.count("::"))
    for d in created:
        if col.db.scalar("select count() from cards where did = ? or odid = ?", d.id, d.id):
            continue
        if any(o.name.startswith(d.name + "::") for o in col.decks.all_names_and_ids()):
            continue
        col.decks.remove([d.id])
    return res


def summary(res: dict, to_exams: bool) -> str:
    files = res["files"]
    errors = [f for f in files if f[4]]
    where = "למבחנים בלבד" if to_exams else "ללימוד"
    lines = [f"יובאו {len(files) - len(errors)} מתוך {len(files)} קבצים {where}.", "",
             f"שאלות חדשות: {sum(f[1] for f in files)}"]
    if sum(f[2] for f in files):
        lines.append(f"שאלות שעודכנו: {sum(f[2] for f in files)}")
    if sum(f[3] for f in files):
        lines.append(f"שאלות שכבר היו (לא הוכפלו): {sum(f[3] for f in files)}")
    if errors:
        lines += ["", "קבצים שלא יובאו:"] + [f"• {n} – {err[:120]}" for n, _a, _b, _c, err in errors[:12]]
    return "\n".join(lines)


class _Result:
    """What the background job returns: the numbers, and the changes (so the screens refresh)."""

    def __init__(self, res: dict) -> None:
        from anki.collection import OpChanges

        self.res = res
        self.changes = OpChanges(card=True, note=True, deck=True, tag=True, notetype=True, browser_table=True,
                                 study_queues=True, note_text=True)


def run(parent: Any, files: list[str], to_exams: bool, with_scheduling: bool, on_done: Any = None) -> None:
    from aqt.operations import CollectionOp
    from aqt.utils import showInfo

    root = "מבחנים בלבד"
    if to_exams:
        try:
            from ..exams import center

            center.ensure_root()
            root = center.root_name()
        except Exception:
            log_error("folder import: exams root")

    def op(col: Any) -> _Result:
        return _Result(import_files(col, files, to_exams, with_scheduling, root))

    def done(out: "_Result") -> None:
        res = out.res
        if to_exams:
            try:
                from ..exams import center

                center.ensure_root()
                for did, _n, _c in center.exam_decks():
                    center._set_preset(did, center.preset_id(), remember=False)
            except Exception:
                log_error("folder import: exams preset")
        if on_done:
            on_done(res)
        else:
            showInfo(summary(res, to_exams), parent=parent, title="ייבוא תיקייה")

    CollectionOp(parent, op).success(done).run_in_background()
