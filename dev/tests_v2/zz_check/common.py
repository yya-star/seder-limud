"""(2.0.54) The shared part of the checks: helpers, the fixture store, the step runner.

Checks for "סדר לימוד" 2.x inside a real Anki (offscreen).

Every step records results with check() (must be true) and put() (a snapshot value
that diff.py can compare between runs). Output: $SL_OUT/checks.json, snapshot.json,
screenshots. Grows with each stage.
"""
import datetime as dt
import json
import os
import random
import re
import sys
import time
import traceback
import zipfile

from aqt import gui_hooks, mw
from aqt.qt import *

OUT = os.environ.get("SL_OUT", "/tmp/sl_out")
os.makedirs(OUT, exist_ok=True)
MOD = "seder_limud"
CHECKS: list = []
SNAP: dict = {}
ERRORS: list = []
KEEP: list = []
FX: dict = {}


def check(name, cond, detail=""):
    CHECKS.append({"name": name, "ok": bool(cond), "detail": str(detail)[:300]})


def put(key, value):
    SNAP[key] = value


def err(where):
    ERRORS.append(f"{where}: {traceback.format_exc().strip().splitlines()[-1]}")
    with open(os.path.join(OUT, "errors_detail.txt"), "a") as f:
        f.write(f"--- {where}\n{traceback.format_exc()}\n")


def _excepthook(t, v, tb):
    ERRORS.append("UNCAUGHT: " + "".join(traceback.format_exception_only(t, v)).strip())


sys.excepthook = _excepthook


def shot(widget, name):
    try:
        widget.grab().save(os.path.join(OUT, name + ".png"))
    except Exception:
        err("shot " + name)



def dump_widget(w):
    """Visible texts of a widget tree (buttons, labels, lists)."""
    out = []
    for ch in [w] + w.findChildren(QWidget):
        if ch is not w and not ch.isVisibleTo(w):
            continue
        for attr in ("text", "windowTitle"):
            try:
                v = getattr(ch, attr)()
                if v and isinstance(v, str):
                    out.append(f"{type(ch).__name__}: {v}")
            except Exception:
                pass
        if isinstance(ch, QTreeWidget):
            it = QTreeWidgetItemIterator(ch)
            while it.value():
                out.append("tree: " + it.value().text(0))
                it += 1
    return out


STEPS = []


def step(wait=300):
    def deco(fn):
        STEPS.append((fn.__name__, fn, wait))
        return fn
    return deco


def run_steps(i=0):
    only = os.environ.get("SL_ONLY", "")  # e.g. "s10,w2" – run only the steps whose names start so (debugging)
    if only and i == 0:
        keep = tuple(x.strip() for x in only.split(","))
        STEPS[:] = [st for st in STEPS if st[0].startswith(keep)]
    if i >= len(STEPS):
        finish()
        return
    name, fn, wait = STEPS[i]
    random.seed(1000 + i)
    print("step", name, f"{time.time():.3f}" if os.environ.get("SL_STEP_TIMES") else "", flush=True)

    def watchdog() -> None:  # a modal box left open would hang the run: report it and close it
        from aqt.qt import QApplication

        m = QApplication.activeModalWidget()
        if m is not None:
            text = getattr(m, "text", lambda: "")()
            check(f"step {name}: no box left open", False, f"{type(m).__name__}: {text}")
            m.reject()

    QTimer.singleShot(wait + 3000, watchdog)
    try:
        fn()
    except Exception:
        err(name)
        check(f"step {name} ran", False, traceback.format_exc().strip().splitlines()[-1])
    QTimer.singleShot(wait, lambda: run_steps(i + 1))


def finish():
    try:
        SNAP["~errors"] = ERRORS
        with open(os.path.join(OUT, "checks.json"), "w", encoding="utf-8") as f:
            json.dump(CHECKS, f, ensure_ascii=False, indent=1)
        with open(os.path.join(OUT, "snapshot.json"), "w", encoding="utf-8") as f:
            json.dump(SNAP, f, ensure_ascii=False, indent=1, sort_keys=True, default=str)
    finally:
        sys.stdout.flush()
        os._exit(0)


def sl(path):
    """A module of the add-on, e.g. sl("core.config")."""
    import importlib

    return importlib.import_module(f"{MOD}.{path}")


def _note(col):
    m = col.models.current()
    n = col.new_note(m)
    n.fields[0] = "שאלה לבדיקה"
    return n




def _model(col):
    return col.models.by_name("בסיסי") or col.models.by_name("Basic")


def _days_of(state):
    n = state.normal
    kind = n.WhichOneof("kind")
    if kind == "learning":
        return round(n.learning.scheduled_secs / 86400, 2)
    if kind == "review":
        return n.review.scheduled_days
    if kind == "relearning":
        return round(n.relearning.learning.scheduled_secs / 86400, 2)
    return kind


def _first_answers(cid):
    st = mw.col._backend.get_scheduling_states(cid)
    return [_days_of(st.again), _days_of(st.hard), _days_of(st.good), _days_of(st.easy)]




def _new_notes(deck_name, texts):
    col = mw.col
    did = col.decks.id(deck_name)
    out = []
    for t in texts:
        n = col.new_note(_model(col))
        n.fields[0] = t
        n.fields[1] = "תשובה"
        col.add_note(n, did)
        out.append(n.cards()[0].id)
    return out




def _key0(k):
    mw.deckBrowser.web.eval("document.dispatchEvent(new KeyboardEvent('keydown',{key:%s,bubbles:true}));" % json.dumps(k))


JS_LOG: list = []
from aqt import webview as _wv  # noqa: E402

_orig_console = _wv.AnkiWebPage.javaScriptConsoleMessage


def _console(self, level, msg, line, src):
    lvl = getattr(level, "value", level)
    if lvl and lvl >= 2:
        JS_LOG.append(f"{msg} (line {line}, {src})")
    return _orig_console(self, level, msg, line, src)


_wv.AnkiWebPage.javaScriptConsoleMessage = _console


def _web():
    return mw.deckBrowser.web


def _js(code, key, then=None):
    def cb(r):
        FX[key] = r
        if then:
            then(r)
    _web().evalWithCallback(code, cb)


def _cmd(**kw):
    sl("home.bridge").handle("sl2:" + json.dumps(kw, ensure_ascii=False))


MAIN_TEXT = "(document.getElementById('sl2-main')||{}).innerText||''"


def _when_ready(selector, code):
    """Run code (with f = the element) once the element is on the page (polls up to 4 s)."""
    _web().eval("(function(){var n=0;var t=setInterval(function(){var f=document.querySelector(%s);"
                "if(f||++n>40){clearInterval(t);if(f){%s}}},100);})();" % (json.dumps(selector), code))



def _rv_js(code, key):
    mw.reviewer.web.evalWithCallback(code, lambda r: FX.__setitem__(key, r))


def _bot_js(code, key):
    mw.bottomWeb.evalWithCallback(code, lambda r: FX.__setitem__(key, r))



def _key(k, web=None):
    (web or mw.deckBrowser.web).eval("document.dispatchEvent(new KeyboardEvent('keydown',{key:%s,bubbles:true}));"
                                     % json.dumps(k))


SHADOW = "(function(){var h=document.getElementById('sl2-excard');return h&&h.shadowRoot?h.shadowRoot.textContent:'';})()"



SMALL = (1092, 614)


def _flat(nodes):
    out = []
    for n in nodes:
        out.append(n)
        out += _flat(n["children"])
    return out


def _fit_open(size):
    # one screen size per step: the window is fitted again right after it is shown (a timer), on that screen
    os.environ["SL_SCREEN"] = "%dx%d" % size
    FX.setdefault("x47_fit", []).append((size, sl("core.settings").open_settings("כפתורים ותפריטים")))


# every name (also the _helpers) for the stage files: from .common import *
__all__ = [n for n in list(globals()) if not n.startswith("__")]
