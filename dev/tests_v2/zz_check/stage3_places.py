"""The checks of stage 3: places. (2.0.54: one file per stage – the order of the files is the order of the steps,
see __init__.py.)"""

from .common import *  # noqa: F401,F403


# ---------------------------------------------------------------- stage 3: places


@step()
def s30_places_basic():
    S = sl("places.store")
    T = sl("places.tags")
    col = mw.col
    cids = _new_notes("לימוד::יורה דעה::צב", [f"שאלה ביו״ד {i}" for i in range(6)])
    FX["pl"] = cids
    yd = "shulchan_arukh_yoreh_de_ah"
    n = S.move_to(cids[:3], yd, "92:1", background=False)
    check("move_to tags the questions", n == 3 and T.make_tag(yd, "92:1") in col.get_card(cids[0]).note().tags)
    check("tag format like בור סוד", T.make_tag(yd, "92:1") == "מקום::shulchan_arukh_yoreh_de_ah::92_1")
    S.move_to([cids[3]], yd, "92:3", background=False)
    S.move_to([cids[4]], yd, "87:1..87:2", background=False)  # a range
    check("unknown place refused", S.move_to([cids[5]], yd, "9999", background=False) == 0)
    check("a siman holds its se'ifim", sorted(S.cids_for_place(yd, "92")) == sorted(cids[:4]))
    check("a range counts in each place it covers", S.cids_for_place(yd, "87:2") == [cids[4]]
          and S.cids_for_place(yd, "87:1") == [cids[4]])
    check("whole book", sorted(S.cids_for_place(yd)) == sorted(cids[:5]))
    put("places.counts", S.counts())
    check("label", S.place_label(yd, "92:1") == "שולחן ערוך, יורה דעה סימן צ״ב סעיף א׳", S.place_label(yd, "92:1"))
    # move = instead of the old place; add = in both; remove only when another place is left
    S.move_to([cids[0]], yd, "92:2", background=False)
    pl = T.places_of(col.get_card(cids[0]).note().tags)
    check("move replaces the place", pl == [(yd, "92:2")], pl)
    S.add_place([cids[0]], "kiddushin", "41a", background=False)
    check("add keeps both", len(T.places_of(col.get_card(cids[0]).note().tags)) == 2)
    check("one undo step", col.undo_status().undo == "שיוך למקום נוסף", col.undo_status().undo)
    check("remove from one of two", S.remove_place([cids[0]], "kiddushin", "41a", background=False) == 1)
    check("not from the only place", S.remove_place([cids[0]], yd, "92:2", background=False) == 0)
    # order inside a place
    S.move_in_order(yd, "92:1", cids[2], cids[1])
    check("order inside a place", S.sort_by_order(yd, "92:1", S.cids_for_place(yd, "92:1"))[:2] == [cids[2], cids[1]])


@step()
def s31_aliases_and_custom():
    S = sl("places.store")
    C = sl("places.custom")
    col = mw.col
    hit = S.resolve("יד צב א")
    check("abbreviation read by its letters", hit and hit[1] == "92:1", hit)
    S.learn_from("יד צב א")
    check("abbreviation remembered", (col.get_config(S.ALIAS_KEY, {}) or {}).get("יד") == "shulchan_arukh_yoreh_de_ah")
    S.reset()
    lib = S.library()
    lib.resolve("יד צב א")
    check("remembered abbreviation is exact now", lib.last_fuzzy is None)
    tree = C.parse_outline(C.generate(3, "פרק", 2, "הלכה"))
    S.save_custom_books([{"id": "c1", "he": "קיצור שולחן ערוך", "sec": "custom", "sec_he": "אישי", "tree": tree}])
    hit = S.resolve("קיצור שולחן ערוך פרק ב הלכה א")
    check("personal book place", hit and hit[0] == "c1" and hit[2].endswith("פרק ב׳ הלכה א׳"), hit)
    check("personal book syncs (collection config)", col.get_config(C.CONFIG_KEY)[0]["he"] == "קיצור שולחן ערוך")
    FX["custom_key"] = hit[1]


@step()
def s32_place_exam():
    X = sl("places.exams")
    S = sl("places.store")
    OD = sl("schedule.offdays")
    day = sl("core.day")
    col = mw.col
    yd = "shulchan_arukh_yoreh_de_ah"
    cids = FX["pl"]
    for i, cid in enumerate(cids[:5]):
        col.sched.set_due_date([cid], f"{30 + i}!")
    groups = X.book_groups(yd, S.place_rows())
    put("place_exam.groups", groups)
    check("groups in tree order", [g for g, _n, _c in groups] == ["87", "92"], groups)
    date = day.today() + dt.timedelta(days=10)
    n, moved = X.create(yd, "87", "92", date, X.range_label(yd, "סימן פ״ז", "סימן צ״ב"))
    check("exam on a range: all questions, all late ones moved", n == 5 and moved == 5, (n, moved))
    dues = [col.get_card(c).due - col.sched.today for c in cids[:5]]
    check("moved before the exam, on study days",
          max(dues) < 10 and not any(OD.is_off_day(day.today() + dt.timedelta(days=d)) for d in dues), dues)
    put("place_exam.lines", X.exam_lines())
    col.sched.set_due_date([cids[0]], "40")
    X.on_answer(None, col.get_card(cids[0]), 3)
    left = col.get_card(cids[0]).due - col.sched.today
    check("answered question comes back in the last days", 7 <= left <= 9, left)
    e = X.exams()[0]
    X.delete(e["id"])
    check("exam deleted", X.exams() == [])


@step()
def s33_pause():
    P = sl("places.pause")
    S = sl("places.store")
    day = sl("core.day")
    col = mw.col
    yd = "shulchan_arukh_yoreh_de_ah"
    newc = _new_notes("לימוד", ["שאלה חדשה ביו״ד"])
    S.move_to(newc, yd, "92:5", background=False)
    until = day.today() + dt.timedelta(days=20)
    revs, news = P.pause_book(yd, until)
    check("pause: reviews moved, new suspended", revs == 5 and news == 1, (revs, news))
    dues = [col.get_card(c).due - col.sched.today for c in FX["pl"][:5]]
    check("pause: reviews wait until the date", min(dues) >= 20, dues)
    check("pause: new question suspended", col.get_card(newc[0]).queue == -1)
    P.unpause_book(yd)
    check("unpause: new question back", col.get_card(newc[0]).queue == 0)
    dues = [col.get_card(c).due - col.sched.today for c in FX["pl"][:5]]
    check("unpause early: reviews in the coming days", max(dues) <= 2, dues)
    P.pause_book(yd, until)
    col.set_config(P.KEY, [dict(p, until=day.today().isoformat()) for p in P.pauses()])
    P.sweep()
    check("pause ends by itself on its date", P.pauses() == [] and col.get_card(newc[0]).queue == 0)


@step(800)
def s34_pick_dialog():
    D = sl("places.dialogs")
    d = D.pick_place(mw, [FX["pl"][5]], "move")
    KEEP.append(d)
    d.edit.setText("או״ח שח ג")
    d.update_hit()
    put("pick.result", d.result.text())
    check("pick dialog reads the place", d.result.text().startswith("✓ שולחן ערוך, אורח חיים סימן ש״ח"), d.result.text())
    shot(d, "pick_place")
    FX["pick"] = d


@step(600)
def s35_pick_done():
    d = FX["pick"]
    d.accept_typed()
    S = sl("places.store")


@step(1200)
def s36_pick_saved():
    T = sl("places.tags")
    S = sl("places.store")
    pl = T.places_of(mw.col.get_card(FX["pl"][5]).note().tags)
    check("pick dialog moved the question", pl == [("shulchan_arukh_orach_chayim", "308:3")], pl)
    check("recent places remembered", S.recent()[0][:2] == ("shulchan_arukh_orach_chayim", "308:3"), S.recent())


@step(1000)
def s37_windows():
    D = sl("places.dialogs")
    a = D.AssignDialog(mw)
    a.show()
    KEEP.append(a)
    put("assign.rows", [(r["deck"], r["text"], r["label"]) for r in a.rows][:8])
    shot(a, "assign")
    sug = [r for r in a.rows if r["deck"] == "משנה::בבא מציעא"]
    check("assign window lists unplaced questions", len(a.rows) >= 24, len(a.rows))
    check("deck name that is a whole book: suggested, not ticked", sug and sug[0]["text"] == "משנה בבא מציעא" and sug[0]["label"] == "" and not sug[0]["cb"].isChecked(), sug[:1])
    a.close()
    for cls, name in (("CustomBookDialog", "custom_book"), ("PlaceExamDialog", "place_exam"), ("PauseDialog", "pause")):
        w = getattr(D, cls)(mw)
        w.show()
        KEEP.append(w)
        FX["w_" + name] = w
    FX["w_custom_book"].outline.setPlainText(sl("places.custom").generate(3, "פרק", 2))


@step(600)
def s38_windows_shots():
    for name in ("custom_book", "place_exam", "pause"):
        w = FX["w_" + name]
        shot(w, name)
        w.close()
    put("place_exam.info", FX["w_place_exam"].info.text())
    check("exam window has the book", FX["w_place_exam"].book.count() >= 1)


@step(1500)
def s39_browser_menu():
    import aqt

    b = aqt.dialogs.open("Browser", mw)
    KEEP.append(b)
    acts = [a.text() for a in b.form.menu_Notes.actions()]
    check("browser: מקם בעץ in the notes menu", "📍 מקם בעץ…" in acts, acts[-4:])
    b.close()


@step()
def s40_errors_after_stage3():
    log = sl("core.errors").read_log()
    put("log.stage3", log)
    check("no errors logged by the places part", log.strip() == "", log[:400])


@step()
def s00_places_off():
    """With places_enabled false the part doesn't start (run_check.sh … noplaces)."""
    if os.environ.get("SL_NOPLACES") != "1":
        return
    F = sl("core.features")
    check("places part is off", F.get("places").status == "off", F.get("places").status)
    check("no places items in the menu", not any("מקום" in x for x in sl("core.menu").labels()))
    check("schedule part still on", F.is_active("schedule"))
    check("home screen has no books switch when places are off",
          'data-mode="books"' not in sl("home.pages").frame("quiet", F.is_active("places"), "decks"))
    finish()


STEPS.insert(0, STEPS.pop())  # s00_places_off runs first (moved with it in 2.0.54)
