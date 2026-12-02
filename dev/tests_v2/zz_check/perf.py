"""The checks of performance on a big collection (SL_PERF=1). (2.0.54: one file per stage – the order of the files is the order of the steps,
see __init__.py.)"""

from .common import *  # noqa: F401,F403


# ---------------------------------------------------------------- performance on a big collection (only with SL_PERF=1)


@step(500)
def z99_perf():
    if os.environ.get("SL_PERF") != "1":
        return
    import time as _t

    from anki.collection import AddNoteRequest

    col = mw.col
    model = _model(col)
    t0 = _t.time()
    dids = []
    for a in range(25):  # 25 × 6 × 5 = 750 decks, three levels (like the user's 775)
        for b in range(6):
            for c in range(5):
                dids.append(col.decks.id(f"גדול{a:02d}::חלק{b}::פרק{c}"))
    reqs = []
    for i in range(70000):  # 70,000 questions
        n = col.new_note(model)
        n.fields[0] = f"שאלה גדולה {i}"
        n.fields[1] = f"תשובה {i}"
        reqs.append(AddNoteRequest(note=n, deck_id=dids[i % len(dids)]))
    col.add_notes(reqs)
    made = _t.time() - t0
    D = sl("home.data")
    S = sl("home.pages.sidebar")
    P = sl("home.pages")
    sl("core.config").set_cfg("lazy_deck_tree", True)

    def timed(fn, times=3):
        best = None
        for _ in range(times):
            s = _t.perf_counter()
            out = fn()
            took = _t.perf_counter() - s
            best = took if best is None else min(best, took)
        return round(best, 3), out

    top = col.decks.id_for_name("גדול07")
    r = {}
    r["deck_tree data (s)"], _ = timed(D.deck_tree)
    r["sidebar tree HTML (s)"], html = timed(S.deck_tree_html)
    r["sidebar tree HTML (KB)"] = len(html) // 1024
    r["branch data, new (s)"], _ = timed(lambda: D.deck_branch(top))
    r["branch HTML, new (s)"], _ = timed(lambda: S.deck_tree_html(branch=top))
    r["overview (s)"], _ = timed(P.dashboard)
    r["whole home page (s)"], page = timed(lambda: P.frame("quiet", True, "decks", P.dashboard()), 2)
    r["whole home page (KB)"] = len(page) // 1024
    from_layouts = sl("home.pages.layouts")
    r["library start screen (s)"], _ = timed(from_layouts.library, 2)
    r["study center (s)"], _ = timed(sl("home.pages.studio").dashboard, 2)
    # (2.0.35) with a long review history: 300,000 reviews over the cards
    import random as _rnd

    cids = col.db.list("select id from cards limit 70000")
    base = int(_t.time() * 1000) - 400 * 86400000
    rows = [(base + i * 97, cids[_rnd.randrange(len(cids))], -1, 3, 10, 5, 2500, 6000, 1) for i in range(300000)]
    col.db.executemany("insert into revlog (id, cid, usn, ease, ivl, lastIvl, factor, time, type) values (?,?,?,?,?,?,?,?,?)", rows)
    D._last_review["key"] = None
    s = _t.perf_counter()
    D.last_review_by_deck()
    r["history 300k: last studied, first time (s)"] = round(_t.perf_counter() - s, 3)
    r["history 300k: library, kept (s)"], _ = timed(from_layouts.library, 2)
    r["history 300k: deck table, kept (s)"], _ = timed(from_layouts.deck_table, 2)
    r["history 300k: study center (s)"], _ = timed(sl("home.pages.studio").dashboard, 2)
    r["history 300k: palette data (s)"], _ = timed(lambda: sl("home.data").deck_tree(), 2)
    r["history 300k: dashboard (s)"], _ = timed(sl("home.pages.designs").dashboard_home, 2)
    r["history 300k: focus (s)"], _ = timed(sl("home.pages.designs").focus_home, 2)
    r["setup: 750 decks, 70,000 questions (s)"] = round(made, 1)
    put("perf.big_collection", r)
    check("perf: a branch alone is faster than the whole tree", r["branch data, new (s)"] < r["deck_tree data (s)"], r)
    check("perf: the home page under 1.5 s with 70,000 questions", r["whole home page (s)"] < 1.5, r)
    check("perf: dashboard and focus under 1 s with 300,000 reviews",
          r["history 300k: dashboard (s)"] < 1 and r["history 300k: focus (s)"] < 1, r)
    check("perf: library and deck table under 1 s with 300,000 reviews (last studied kept)",
          r["history 300k: library, kept (s)"] < 1 and r["history 300k: deck table, kept (s)"] < 1, r)
