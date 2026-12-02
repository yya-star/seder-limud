"""Checks for "סדר לימוד" 2.x inside a real Anki (offscreen).

Every step records results with check() (must be true) and put() (a snapshot value that diff.py can compare
between runs). Output: $SL_OUT/checks.json, snapshot.json, screenshots.

(2.0.54) In files: common.py – the helpers and the runner; then one file per stage, imported here in order
(a step runs in the order it was written). A new check goes at the end of the file of its stage, or in a new
file added at the end of the list below.
"""

from .common import *  # noqa: F401,F403
from . import stage1_core, stage2_schedule, stage3_places, stage4_home, stage5_review, stage6_exams, stage7_look, stage8_data, v2000_2009, v2010_2025, v2033_2039, v2047_2053, perf  # noqa: F401  (the steps, in order)


def _start():
    FX["upgrade"] = os.environ.get("SL_UPGRADE") == "1"
    QTimer.singleShot(2500, run_steps)


gui_hooks.profile_did_open.append(_start)
