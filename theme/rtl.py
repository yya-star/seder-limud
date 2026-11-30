"""Editor fields right-to-left: for Hebrew, the fields of a note type should be typed from the right.

Once, when the profile first opens (a flag in the collection, the same one "סדר לימוד" 1.x set, so
nothing happens twice), the fields that hold Hebrew – or of note types with no notes yet – are
switched. A button in the settings does it for every field of every note type.
"""

from __future__ import annotations

import re

from ..core.config import cfg
from ..core.errors import log_error
from ..core.qt import mw as _mw

_HEB = re.compile("[֐-׿]")
FLAG = "sederLimudRtl1"


def wants_rtl(sample_fields: list[str], idx: int) -> bool:
    """Does this field hold Hebrew in any of the sample notes (rows of fields joined by \\x1f)?"""
    for row in sample_fields:
        parts = row.split("\x1f")
        if idx < len(parts) and _HEB.search(parts[idx]):
            return True
    return False


def set_rtl_fields(all_types: bool = False) -> int:
    """→ how many note types changed. all_types: every field; else only fields with Hebrew
    (and every field of a note type that has no notes)."""
    mm = _mw().col.models
    changed = 0
    for nt in mm.all_names_and_ids():
        m = mm.get(nt.id)
        if not m:
            continue
        rows = _mw().col.db.list("select flds from notes where mid = ? limit 60", nt.id)
        dirty = False
        for idx, fld in enumerate(m["flds"]):
            if fld.get("rtl"):
                continue
            if all_types or not rows or wants_rtl(rows, idx):
                fld["rtl"] = True
                dirty = True
        if dirty:
            mm.update_dict(m)
            changed += 1
    return changed


def auto_once() -> None:
    """On opening the profile: the first time only, and only if the setting is on."""
    try:
        col = _mw().col
        if col is None or not cfg("auto_rtl_fields") or col.get_config(FLAG, False):
            return
        set_rtl_fields(all_types=False)
        col.set_config(FLAG, True)
    except Exception:
        log_error("rtl fields")


def all_now() -> None:
    from aqt.utils import showInfo, tooltip

    mw = _mw()
    if mw.col is None:
        return
    n = set_rtl_fields(all_types=True)
    mw.col.set_config(FLAG, True)
    if n:
        showInfo(f"השדות של {n} סוגי שאלות הוגדרו לכתיבה מימין לשמאל.\nהשינוי יופיע בפעם הבאה שייפתח העורך.", parent=mw)
    else:
        tooltip("כל השדות כבר מימין לשמאל.", parent=mw)
