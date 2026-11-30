"""One undo step for an action that changes many things:

    pos = undo.start(col, "שיוך שאלות למקום")
    ... changes ...
    undo.finish(col, pos)

finish() merges everything since start() into one step (Ctrl+Z undoes all of it). If something cleared Anki's
undo queue in between – a change Anki can't undo, by us or by another add-on reacting to ours – the step to merge
into is gone and Anki raises "target undo op not found". The changes themselves were already made, so that is no
reason to fail the action: it is noted in the log, and the action goes on (its changes then undo as separate steps).
"""

from __future__ import annotations

from typing import Any

from .errors import log_note


def start(col: Any, label: str) -> int:
    return col.add_custom_undo_entry(label)


def finish(col: Any, pos: int, fallback: Any = None) -> Any:
    """merge_undo_entries(pos); on a lost step: a note in the log, and `fallback` (e.g. the OpChanges of the
    last change, for a CollectionOp) is returned instead."""
    try:
        return col.merge_undo_entries(pos)
    except Exception as e:  # anki.errors.InvalidInput
        if "undo" not in str(e).lower():
            raise
        log_note("undo", f"one undo step could not be kept ({e}); the changes were made")
        return fallback
