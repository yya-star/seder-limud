"""The checks of small screens; 2.0.10 – 2.0.25. (2.0.54: one file per stage – the order of the files is the order of the steps,
see __init__.py.)"""

from .common import *  # noqa: F401,F403


# ---------------------------------------------------------------- windows on a small screen (1366×768 at 125%)


@step(500)
def w20_small_screen():
    os.environ["SL_SCREEN"] = "%dx%d" % SMALL
    opened = {}
    for name, fn in (("settings", lambda: sl("core.settings").open_settings()),
                     ("my_schedule", lambda: sl("schedule.mysched").open_my_schedule(mw)),
                     ("memory", lambda: sl("schedule.memory").open_memory(mw, FX["d1"])),
                     ("vacations", lambda: sl("schedule.vacations").open_vacations(mw)),
                     ("assign", lambda: sl("places")._show("AssignDialog")),
                     ("place_exam", lambda: sl("places")._show("PlaceExamDialog")),
                     ("export", lambda: sl("data.dialogs").open_export().d),
                     ("restore", lambda: sl("data.dialogs").open_restore().d)):
        print("opening", name, flush=True)
        opened[name] = fn()
    FX["small"] = opened
    return
    _unused = {
        "settings": sl("core.settings").open_settings(),
        "my_schedule": sl("schedule.mysched").open_my_schedule(mw),
        "memory": sl("schedule.memory").open_memory(mw),
        "vacations": sl("schedule.vacations").open_vacations(mw),
        "assign": sl("places")._show("AssignDialog"),
        "place_exam": sl("places")._show("PlaceExamDialog"),
        "export": sl("data.dialogs").open_export().d,
        "restore": sl("data.dialogs").open_restore().d,
    }
    FX["small"] = opened


@step(1500)
def w21_small_check():
    for name, d in FX["small"].items():
        top = d.window()
        ok_size = top.height() <= SMALL[1] and top.width() <= SMALL[0]
        btns = [b for b in top.findChildren(QPushButton) if b.objectName() == "SLPrimary" and b.isVisibleTo(top)]
        inside = all(QRect(b.mapTo(top, QPoint(0, 0)), b.size()).bottom() <= top.height() for b in btns)
        check(f"small screen: '{name}' fits, its main button visible", ok_size and inside and btns,
              (top.width(), top.height(), len(btns)))
        shot(top, f"small_{name}")
        top.close()
    del os.environ["SL_SCREEN"]


# ---------------------------------------------------------------- 2.0.10: brought back from 1.11.1 and בור סוד


@step(500)
def n01_start():
    col = mw.col
    did = col.decks.id("חדש בגרסה::עשר")
    for i in range(6):
        n = col.new_note(_model(col))
        n.fields[0] = f"שאלה {i + 1} בגרסה החדשה"
        n.fields[1] = f"תשובה {i + 1}"
        col.add_note(n, did)
    FX["n_did"] = did
    col.decks.select(did)
    mw.moveToState("review")


@step(2500)
def n02_page():
    FX["n_first"] = mw.reviewer.card.id if mw.reviewer.card else None
    _rv_js("[!!document.getElementById('slr-nav-next'), document.documentElement.classList.contains('slr-fixzoom'),"
           " (document.getElementById('slr')||{}).className||'']", "n_page")
    _bot_js("[document.documentElement.className, !!document.getElementById('slr-ease-hint')]", "n_bot")


@step(500)
def n03_nav():
    r = FX.get("n_page") or [False, False, ""]
    b = FX.get("n_bot") or ["", True]
    check("2.0.10 next/prev: the arrows are on the page", r[0] is True, r)
    check("2.0.10 zoom: the card's width follows Ctrl+wheel", r[1] is True, r)
    check("2.0.10 buttons: size class, big style, no hint on the question side",
          "slr-size-large" in b[0] and "slr-styled" in b[0] and b[1] is False, b)
    sl("review.nav").go(1)


@step(1200)
def n04_nav_check():
    check("2.0.10 next: another question without answering", mw.reviewer.card and mw.reviewer.card.id != FX["n_first"]
          and mw.reviewer.state == "question", mw.reviewer.card.id if mw.reviewer.card else None)
    check("2.0.10 next: nothing was rated", not mw.col.db.scalar(f"select count() from revlog where cid = {FX['n_first']}"))
    sl("review.nav").go(-1)


@step(1200)
def n05_prev_and_panels():
    check("2.0.10 previous: back to the first question", mw.reviewer.card and mw.reviewer.card.id == FX["n_first"],
          mw.reviewer.card.id if mw.reviewer.card else None)
    rv = sl("review")
    rv.toggle_fields()
    rv.toggle_decks()


@step(1200)
def n06_panels():
    _rv_js("[document.querySelectorAll('#slr-p-fields .row').length, document.querySelectorAll('#slr-p-decks [data-deck]').length,"
           " document.documentElement.classList.contains('slr-has-decks')]", "n_panels")


@step(500)
def n07_panels_check():
    r = FX.get("n_panels") or [0, 0, False]
    nf = len(mw.reviewer.card.note().fields)
    check("2.0.10 F2: every field of the note under the card", r[0] == nf, (r, nf))
    check("2.0.10 Ctrl+L: the decks panel, with the decks", r[1] >= 2 and r[2] is True, r)
    check("2.0.10 Ctrl+L: remembered", sl("core.config").cfg("review_sidebar_open") is True)
    shot(mw, "n_panels")
    rv = sl("review")
    rv.toggle_fields()
    rv.toggle_decks()
    sl("core.config").set_many({"card_style": "scroll", "card_align": "right", "reviewer_font_size": 30})
    FX["n_keep"] = True
    mw.reviewer._showAnswer()


@step(1500)
def n08_look():
    _rv_js("[(document.getElementById('slr')||{}).className||'', getComputedStyle(document.getElementById('slr')).fontSize,"
           " getComputedStyle(document.getElementById('slr')).textAlign, !!document.getElementById('slr-p-fields'),"
           " !!document.getElementById('slr-p-decks')]", "n_look")
    _bot_js("[document.documentElement.className, (document.getElementById('slr-ease-hint')||{}).textContent||'']", "n_bot2")


@step(500)
def n09_look_check():
    r = FX.get("n_look") or ["", "", "", True, True]
    b = FX.get("n_bot2") or ["", ""]
    check("2.0.10 מגילה + align + font size on the card", "scroll" in r[0] and "al-right" in r[0] and r[1] == "30px"
          and r[2] == "right", r)
    check("2.0.10 panels closed again", r[3] is False and r[4] is False, r)
    check("2.0.10 answer side: the ease hint under the buttons, the scroll bar look", "שוב = לא ידעתי" in b[1]
          and "slr-scroll" in b[0], b)
    shot(mw, "n_scroll")
    sl("core.config").set_many({"card_style": "page", "card_align": "center", "reviewer_font_size": 0})
    mw.moveToState("deckBrowser")


@step(1500)
def n10_home_numbers():
    data = sl("home.data")
    col = mw.col
    did = FX["n_did"]
    d = data.dashboard()
    check("2.0.10 dashboard: tomorrow and this week", isinstance(d["tomorrow"], int) and d["week"] >= d["tomorrow"],
          (d["tomorrow"], d["week"]))
    h = data.heatmap()
    check("2.0.10 heatmap: four weeks ahead", h["ahead"] == 28 and sum(1 for c in h["cells"] if c.get("future")) == 28,
          h["ahead"])
    page = sl("home.pages").deck_page(did)
    check("2.0.10 deck page: tomorrow / this week, the quiet line, a plan button",
          "השבוע" in page and "deck-plan" in page and "חדשות" in page, page[:300])
    # a forgotten-again question
    cid = col.find_cards(f"did:{did}")[0]
    c = col.get_card(cid)
    c.lapses = 6
    col.update_card(c)
    check("2.0.10 forgotten again and again: listed", [x["id"] for x in data.leeches(did)] == [cid], data.leeches(did))
    lp = sl("home.pages").leeches_page(did)
    check("2.0.10 forgotten page: suspend button and browser link", "leech-suspend" in lp and "cid:" in lp)
    # a card in a filtered deck still counts in its own deck
    cnt_before = dict((x["id"], x["own"]) for x in _flat(data.deck_tree()[0])).get(did)
    sl("home.actions")._filtered("בדיקה מסוננת", [(f"did:{did}", 3)], lambda _d: None)
    FX["n_own_before"] = cnt_before


@step(1500)
def n11_filtered_counts():
    data = sl("home.data")
    did = FX["n_did"]
    fid = mw.col.decks.id_for_name("בדיקה מסוננת")
    moved = mw.col.db.scalar(f"select count() from cards where did = {fid}") if fid else 0
    own = dict((x["id"], x["own"]) for x in _flat(data.deck_tree()[0])).get(did)
    check("2.0.10 filtered deck: questions still counted in their own deck", moved == 3 and own == FX["n_own_before"],
          (moved, own, FX["n_own_before"]))
    check("2.0.10 filtered deck: still listed under their own deck", len(data.deck_cards(did)) == 6, len(data.deck_cards(did)))
    if fid:
        mw.col.decks.remove([fid])
    # new questions for the daily study: deck by deck, within each deck's limit
    tree = data.due_tree()
    new = sl("home.actions").new_by_deck(tree)
    totals = data.due_totals(tree)
    check("2.0.10 daily study: new questions within the total limit, no repeats",
          len(new) <= totals["new"] and len(set(new)) == len(new) and len(new) > 0, (len(new), totals["new"]))
    # search: every word, in any order
    res = data.search("בגרסה שאלה")
    check("2.0.10 search: words in any order", len(res) >= 6, len(res))


@step(800)
def n12_plan():
    plan = sl("schedule.plan")
    did = FX["n_did"]
    target = sl("core.day").today() + dt.timedelta(days=20)
    p = plan.plans()
    p[str(did)] = target.isoformat()
    mw.col.set_config(plan.PLANS_KEY, p)
    per = plan.apply_plan(did, background=False)
    FX["n_per"] = per


@step(800)
def n13_plan_check():
    plan = sl("schedule.plan")
    pre = sl("schedule.presets")
    did = FX["n_did"]
    conf = pre.current_config(did)
    check("2.0.10 plan: the deck's new-a-day follows the target date", FX["n_per"] and conf.new_per_day == FX["n_per"],
          (FX["n_per"], conf.new_per_day))
    check("2.0.10 plan: a preset of its own (it was shared)", not pre.sharing_decks(did), pre.sharing_decks(did))
    check("2.0.10 plan: the line on the deck page", "יעד" in plan.plan_line(did), plan.plan_line(did))
    mw.col.set_config(plan.PLANS_KEY, {})
    # an exam on given questions (from the browser)
    cids = list(mw.col.find_cards(f"did:{did}"))
    sl("core.events").emit("home_open", {"a": "exam-cids", "cids": cids, "mode": "exam"})


@step(1500)
def n14_exam_from_browser():
    s = sl("exams").current()
    check("2.0.10 exam on selected questions", s is not None and len(s.cids) == 6 and s.mode == "exam",
          len(s.cids) if s else None)
    page, _b, _c = sl("home.pages.exam").run_page()
    check("2.0.10 exam: the clock", 'class="timer"' in page, page[:200])
    sl("exams").end()
    # Anki's own windows: the browser's sidebar, the tooltips
    from aqt.browser.sidebar import SidebarStage
    from aqt.browser.sidebar.item import SidebarItem

    root = SidebarItem("", "")
    sl("theme.ankiwide").on_sidebar(False, root, SidebarStage.SAVED_SEARCHES, None)
    names = [c.name for c in root.children[0].children] if root.children else []
    check("2.0.10 browser: a סדר לימוד section in the sidebar", root.children and root.children[0].name == "סדר לימוד"
          and "ממתינות היום" in names, names)
    sl("theme.ankiwide").apply_tooltips()
    check("2.0.10 tooltips in the add-on's colours", "seder-limud tooltips" in QApplication.instance().styleSheet())
    # new questions before the reviews, in every preset
    sl("schedule").apply_new_order({"new_review_order": "new_first"})


@step(1500)
def n15_new_order():
    from anki import deck_config_pb2 as pb

    want = pb.DeckConfig.Config.ReviewMix.Value("REVIEW_MIX_BEFORE_REVIEWS")
    mixes = {sl("schedule.presets").current_config(d.id).new_mix for d in mw.col.decks.all_names_and_ids(include_filtered=False)}
    check("2.0.10 new questions before reviews: in every preset", mixes == {want}, mixes)
    check("2.0.10: no errors logged by the new parts", not [e for e in ERRORS if "2.0.10" in e], ERRORS[-3:])


# ---------------------------------------------------------------- 2.0.10 (2): the user's second round


@step(800)
def p01_anki_menu_and_sidebar():
    at = sl("home.anki_tabs")
    at.build()
    items = at.menu_titles()
    check("Anki menu: one menu 'אנקי' next to ⌂, with the top and the bottom bar's buttons",
          at.titles()[1:] == ["אנקי"] and "דפדוף" in items and "קבלת חפיסות משותפות" in items and "ייבוא קובץ" in items
          and len(items) == 10, (at.titles(), items))
    sl("home.state").put("side_mode", "decks")  # earlier steps leave the books tree on screen
    mw.moveToState("deckBrowser")


@step(1500)
def p01b_dash():
    sl("home.bridge").dispatch({"a": "dash"})  # (after the page has loaded)


@step(1200)
def p02_sidebar_page():
    _js("[document.querySelectorAll('#sl2-decks .row.deck > .mini.add').length,"
        " document.querySelectorAll('#sl2-decks .row.deck .hover .mini[data-act=add]').length,"
        " document.querySelectorAll('#sl2-decks .kids > .lvl').length, !!document.querySelector('#sl2 [data-act=collapse-all]'),"
        " !!document.querySelector('#sl2 .side-resize'), document.querySelectorAll('#sl2-decks .node.open').length,"
        " getComputedStyle(document.querySelector('#sl2-decks .row.deck > .mini.add')).opacity,"
        " !!document.querySelector('#sl2 [data-act=add-type][data-id=\"new:mc\"]')]", "p_side")


@step(500)
def p03_sidebar_check():
    r = FX.get("p_side") or [0, 1, 0, False, False, 0, "0", False]
    check("sidebar: ＋ on every deck, outside the hover group, fully shown", r[0] > 0 and r[1] == 0 and r[6] == "1", r)
    check("sidebar: a guide line to close each open level", r[2] > 0, r)
    check("sidebar: ⊟ close-all and a width handle", r[3] and r[4], r)
    check("top bar: a 'רב ברירה' button", r[7], r)
    FX["p_open"] = r[5]
    _web().eval("var l=document.querySelector('#sl2-decks .node.open > .kids > .lvl'); if(l) l.click();")


@step(800)
def p04_level_closed():
    _js("document.querySelectorAll('#sl2-decks .node.open').length", "p_open2")


@step(500)
def p05_close_all():
    check("sidebar: a click on the guide line closes that level", FX.get("p_open2") is not None
          and FX["p_open2"] < FX["p_open"], (FX.get("p_open"), FX.get("p_open2")))
    _web().eval("document.querySelector('#sl2 [data-act=collapse-all]').click();")


@step(800)
def p06_all_closed():
    _js("document.querySelectorAll('#sl2-decks .node.open').length", "p_open3")


@step(500)
def p07_move_deck():
    check("sidebar: ⊟ closes the whole tree", FX.get("p_open3") == 0, FX.get("p_open3"))
    st = sl("home.state")
    check("sidebar: closed is remembered", len(st.get("closed_decks", [])) > 0)
    st.put("closed_decks", [])
    col = mw.col
    src = col.decks.id("גרירה::מקור")
    dst = col.decks.id("גרירה::יעד")
    n = col.new_note(_model(col))
    n.fields[0] = "שאלה לגרירה"
    col.add_note(n, src)
    FX["p_drag"] = (n.cards()[0].id, dst)
    sl("home.bridge").dispatch({"a": "move-deck", "id": n.cards()[0].id, "deck": dst})
    sl("home.bridge").dispatch({"a": "side-width", "w": 420})


@step(1500)
def p08_moved():
    cid, dst = FX["p_drag"]
    check("drag to a deck: the question moved", mw.col.get_card(cid).did == dst, mw.col.get_card(cid).did)
    check("drag to a deck: one undo step", "deck" in mw.col.undo_status().undo.lower() or mw.col.undo_status().undo,
          mw.col.undo_status().undo)
    page = sl("home.pages.frame").frame("quiet", True, "decks", "")
    check("sidebar width remembered", 'style="width:420px"' in page and sl("home.state").get("side_width") == 420)
    sl("home.bridge").dispatch({"a": "side-width", "w": 0})
    sb = sl("home.pages.sidebar")
    # a book without questions in the fixture: the whole structure down to the siman, nothing below it
    cm = sb.book_children_html("shulchan_arukh_choshen_mishpat", True)
    ber = sb.book_children_html("berakhot", True)
    check("books: down to the siman – every siman of חושן משפט under its הלכות", "הלכות דיינים" in cm
          and cm.count('data-act="place"') >= 400 and ">סעיף" not in cm, cm.count('data-act="place"'))
    check("books: down to the daf in the Gemara, under its perek", "דף ב׳" in ber and "פרק א׳" in ber and "ע״א" not in ber,
          ber[:200])
    w = sl("questions.addwindow").open_add_window()
    FX["p_win"] = w
    names = [w.panel.ntype.itemText(i) for i in range(w.panel.ntype.count())]
    from_mc = sl("questions.notetypes").MC_NAME
    check("Anki's editor: the multiple-choice type is in the list", from_mc in names, names)
    check("Anki's editor: the place's result is a fixed-size mark (no jumping)", w.panel.place_res.width() <= 30
          and w.panel.place_res.text() in ("", "✓", "?"), (w.panel.place_res.width(), w.panel.place_res.text()))
    w.panel.place.setText("יו״ד פז א")


@step(800)
def p09_add_window():
    w = FX["p_win"]
    check("Anki's editor: a recognized place = ✓ with the full name in the tooltip", w.panel.place_res.text() == "✓"
          and "יורה דעה" in w.panel.place_res.toolTip(), (w.panel.place_res.text(), w.panel.place_res.toolTip()))
    shot(w, "p_add_window")
    w.close()


@step(800)
def q01_many_decks():
    """A big collection (hundreds of decks): the tree starts closed and loads no questions until a deck
    is opened – drawing it must stay fast (it took seconds with 775 decks)."""
    col = mw.col
    st = sl("home.state")
    st.put("open_decks", [])
    for i in range(90):
        did = col.decks.id(f"הרבה חפיסות::חלק {i // 10}::חפיסה {i}")
        n = col.new_note(_model(col))
        n.fields[0] = f"שאלה בחפיסה {i}"
        col.add_note(n, did)
    sb = sl("home.pages.sidebar")
    t0 = time.time()
    html = sb.deck_tree_html()
    ms = (time.time() - t0) * 1000
    check("many decks: the tree starts closed, no questions loaded", 'class="node open"' not in html
          and 'class="q"' not in html, html.count('class="node open"'))
    check("many decks: drawn quickly", ms < 1500, f"{ms:.0f} ms")
    top = col.decks.id_for_name("הרבה חפיסות")
    sl("home.bridge").dispatch({"a": "deck-open", "id": top, "open": True})
    html = sb.deck_tree_html()
    check("many decks: an opened deck is remembered (and only it)", html.count('class="node open"') == 1
          and str(top) in st.get("open_decks", []), html.count('class="node open"'))
    st.put("open_decks", [])


# ---------------------------------------------------------------- 2.0.12: the user's third list


@step(800)
def x12_a_pages():
    C = sl("core.config")
    P = sl("home.pages")
    col = mw.col
    cid = col.find_cards("deck:*")[0]
    page = P.card_page(cid)
    check("question: opens ready to edit, without the view / edit switch", 'contenteditable="true"' in page
          and 'mode="view"' not in page, page[:200])
    C.set_cfg("card_edit_direct", False)
    check("question: the switch comes back when the setting is off", 'data-mode="view"' in P.card_page(cid))
    C.set_cfg("card_edit_direct", True)
    fr = sl("home.pages.frame").frame("quiet", True, "decks", "")
    aside = fr[fr.index("<aside"):fr.index("</aside>")]
    check("sidebar: the search, + חפיסה and + שאלה above the decks (as in 1.x)", 'id="sl2-search"' in aside
          and 'data-act="new-deck"' in aside and 'data-act="add"' in aside and 'data-act="side-sort"' in aside
          and fr.count('id="sl2-search"') == 1, fr.count('id="sl2-search"'))
    for style in ("classic", "clean"):
        C.set_cfg("home_style", style)
        check(f"style {style}: its class on the page", f"style-{style}" in sl("home.pages.frame").frame("quiet", True, "decks", ""))
    C.set_cfg("home_style", "default")
    check("style clean: three numbers on every deck", 'class="nums"' in sl("home.pages.sidebar").deck_tree_html())


@step(800)
def x12_b_sort_books_source():
    col = mw.col
    data = sl("home.data")
    did = col.decks.id("מיון::בדיקה")
    for t in ("גימל", "אלף", "בית"):
        n = col.new_note(_model(col))
        n.fields[0] = t
        col.add_note(n, did)
    added = [x["q"] for x in data.deck_cards(did, 40, "added")]
    abc = [x["q"] for x in data.deck_cards(did, 40, "abc")]
    first = col.models.get(col.get_card(col.find_cards(f"did:{did}")[0]).note().mid)["flds"][0]["name"]
    by_field = [x["q"] for x in data.deck_cards(did, 40, "field:" + first)]
    check("sidebar sort: by adding, א–ב, and by a chosen field", added == ["גימל", "אלף", "בית"]
          and abc == ["אלף", "בית", "גימל"] and by_field == abc and
          [x["q"] for x in data.deck_cards(did, 40, "newest")] == ["בית", "אלף", "גימל"], (added, abc, by_field))
    sb = sl("home.pages.sidebar")
    part = sb.part_children_html("shulchan_arukh_yoreh_de_ah", "92")
    cm = sb.book_children_html("shulchan_arukh_choshen_mishpat", True)
    check("books: the Shulchan Aruch down to the seifim (loaded when a siman opens)",
          "סעיף א׳" in part and 'data-act="open-part"' in cm, part[:150])
    # a source read from a field, flexibly
    model = _model(col)
    second = model["flds"][1]["name"]
    n = col.new_note(model)
    n.fields[0] = "שאלה עם מקור בשדה"
    n.fields[1] = "מקור: יו\"ד,צב,ג (ועיין עוד)"
    col.add_note(n, did)
    rows = sl("places.dialogs").AssignDialog.unplaced(second)
    mine = [r for r in rows if r["cid"] == n.cards()[0].id]
    check("assign: the place read from a chosen field, with extra words and commas",
          mine and "צ״ב" in mine[0]["label"] and "סעיף ג" in mine[0]["label"], mine[:1])
    d = sl("places.dialogs").AssignDialog(mw)
    names = [d.source.itemText(i) for i in range(d.source.count())]
    check("assign: a field can be chosen (and the deck's name)", names[0] == "שם החפיסה" and any(second in x for x in names),
          names[:6])
    d.close()


# ---------------------------------------------------------------- 2.0.13: exams remember, arrows, deck levels


@step(800)
def x13_a_exam_remember():
    col = mw.col
    ex = sl("home.cmds.exams")
    st = sl("home.state")
    d1 = col.decks.id("זכירה::ראשונה")
    d2 = col.decks.id("זכירה::שנייה")
    for did in (d1, d2):
        for i in range(3):
            n = col.new_note(_model(col))
            n.fields[0] = f"שאלה לזכירה {did} {i}"
            col.add_note(n, did)
    FX["x13"] = (d1, d2)
    ex._defaults({}, "exams")  # the page was opened (seen now)
    sl("home.bridge").dispatch({"a": "exam-start", "from_form": True, "by": "deck", "deck": d1, "mode": "practice",
                                "count": 2, "order": "added", "source": "all", "one": True})
    sl("exams").end()
    time.sleep(0.05)
    got = ex._defaults({}, "exams")
    check("exam form: remembers the last choice (deck, practice, how many, order)",
          int(got.get("deck") or 0) == d1 and got.get("mode") == "practice" and int(got.get("count")) == 2
          and got.get("order") == "added", got)
    time.sleep(0.05)
    sl("home.bridge").dispatch({"a": "deck", "id": d2})  # chosen in the sidebar after the page was opened
    got = ex._defaults({}, "exams")
    check("exam form: a deck chosen in the sidebar since then wins", int(got.get("deck") or 0) == d2
          and int(got.get("count")) == 2, got)
    page = sl("home.pages.exam").setup_page(d2, "practice", "all", "", "", "deck", last=got)
    check("exam form: the remembered values are in the form", 'value="2"' in page and 'value="added" selected' in page,
          page[:120])
    st.put("exam_last", {})
    # an exam on one question, graded by an arrow
    sl("exams").start([col.find_cards(f"did:{d1}")[0]], "חיצים", "exam")
    sl("home.cmds.exams")._show_run()
    sl("home.bridge").dispatch({"a": "exam-answer"})


@step(1200)
def x13_b_arrow():
    _web().eval("document.dispatchEvent(new KeyboardEvent('keydown',{key:'ArrowLeft',bubbles:true}));")


@step(1200)
def x13_c_checks():
    s = sl("exams").current()
    check("exam: ← marks ידעתי (the button on the left)", s is not None and s.results and s.results[0][1] == 1.0,
          s.results if s else None)
    sl("exams").end()
    sb = sl("home.pages.sidebar").deck_tree_html()
    fr = sl("home.pages.frame").frame("quiet", True, "decks", "")
    check("deck levels: a class for each level, and on the sidebar", "lvl0" in sb and "lvl1" in sb and "deck-levels" in fr
          and "compact-search" in fr)
    d1, _d2 = FX["x13"]
    parent = mw.col.decks.id_for_name("זכירה")
    d = sl("home.cmds.decks").deck_assign({"id": parent})
    cids = {r["cid"] for r in d.rows}
    inside = set(mw.col.find_cards('"deck:זכירה"'))
    check("deck menu: assigning places on this deck's questions only", d.dids and cids and cids <= inside, (len(cids), len(inside)))
    d.close()


# ---------------------------------------------------------------- 2.0.14


@step(1500)
def x14_a_home_dash():
    st = sl("home.state")
    sl("home.bridge").dispatch({"a": "studied"})  # on another page
    check("before: on another page", (st.get("view") or {}).get("a") == "studied", st.get("view"))
    sl("home").go_home_dash()  # ⌂ דף הבית


@step(1500)
def x14_b_check():
    st = sl("home.state")
    check("⌂ דף הבית shows the overview", (st.get("view") or {}).get("a") == "dash", st.get("view"))
    _js(MAIN_TEXT, "x14_main")
    st.put("view", {"a": "studied"})
    sl("home")._on_profile()  # Anki opened
    check("opening Anki shows the overview", (st.get("view") or {}).get("a") == "dash", st.get("view"))
    _js("(function(){var b=document.querySelector('#sl2 .side-search');return b?b.getBoundingClientRect().height:-1;})()",
        "x14_search_h")


@step(500)
def x14_c_check():
    check("the overview is on screen", "ממתינות להיום" in (FX.get("x14_main") or ""), (FX.get("x14_main") or "")[:120])
    h = FX.get("x14_search_h")
    check("the sidebar search is small (one line)", h is not None and 0 < h < 40, h)


# ---------------------------------------------------------------- 2.0.15: + רב ברירה, several questions, deck colours


@step(1500)
def x15_a_setup():
    col = mw.col
    st = sl("home.state")
    did = col.decks.id("בחירה::מרובה")
    cids = []
    for i in range(4):
        n = col.new_note(_model(col))
        n.fields[0] = f"שאלה לבחירה {i}"
        col.add_note(n, did)
        cids.append(n.cards()[0].id)
    FX["x15"] = (did, cids)
    parent = col.decks.id_for_name("בחירה")
    st.put("open_decks", sorted(set(st.get("open_decks", [])) | {str(parent), str(did)}))
    st.put("closed_decks", [x for x in st.get("closed_decks", []) if x not in (str(parent), str(did))])
    st.put("side_mode", "decks")
    sl("home").go_home()


@step(1500)
def x15_b_pick():
    did, cids = FX["x15"]
    _web().eval("var qs=[...document.querySelectorAll('#sl2-cards-%d .q[data-act=card]')];"
                "if(qs[0]) qs[0].dispatchEvent(new MouseEvent('click',{bubbles:true,ctrlKey:true}));"
                "if(qs[2]) qs[2].dispatchEvent(new MouseEvent('click',{bubbles:true,shiftKey:true}));" % did)


@step(800)
def x15_c_bar():
    _js("[document.querySelectorAll('#sl2 .side .q.picked').length, !document.getElementById('sl2-multibar').hidden,"
        " (document.getElementById('sl2-multicount')||{}).textContent||'',"
        " !!document.querySelector('#sl2 .deckhead [data-act=add-type][data-id=\"new:mc\"]')]", "x15_bar")


@step(500)
def x15_d_actions():
    r = FX.get("x15_bar") or [0, False, "", False]
    check("several questions: Ctrl+click and Shift+click pick a range, the bar shows how many", r[0] == 3 and r[1]
          and "3 נבחרו" in r[2], r)
    check("+ רב ברירה above the deck tree", r[3], r)
    did, cids = FX["x15"]
    sl("home.bridge").dispatch({"a": "multi", "op": "suspend", "ids": [str(x) for x in cids[:3]]})
    other = mw.col.decks.id("בחירה::יעד")
    FX["x15_other"] = other
    sl("home.bridge").dispatch({"a": "move-deck", "deck": other, "ids": [str(x) for x in cids[2:]]})


@step(1500)
def x15_e_check():
    did, cids = FX["x15"]
    col = mw.col
    check("several questions: suspended together", all(col.get_card(c).queue == -1 for c in cids[:3])
          and col.get_card(cids[3]).queue != -1, [col.get_card(c).queue for c in cids])
    check("several questions: moved to a deck together (dragging them does the same)",
          all(col.get_card(c).did == FX["x15_other"] for c in cids[2:]), [col.get_card(c).did for c in cids])
    data = sl("home.data")
    parent = col.decks.id_for_name("בחירה")
    data.set_deck_style(parent, "#2980b9", "star")
    html = sl("home.pages.sidebar").deck_tree_html()
    check("deck colour: the deck and its sub-decks wear it", html.count("--deck-color:#2980b9") >= 3, html.count("--deck-color:#2980b9"))
    d = sl("home.deckstyle").open_deck_style(parent)
    check("deck colour: the window opens with the current choice", d.isVisible())
    d.close()
    data.set_deck_style(parent)
    check("deck colour: 'ללא' takes it off", "--deck-color:#2980b9" not in sl("home.pages.sidebar").deck_tree_html())


@step(800)
def x15_f_lost_undo_step():
    """The user's log: "target undo op not found" (something cleared Anki's undo queue in the middle of an
    action) failed the action. Now the action goes on."""
    col = mw.col
    undo = sl("core.undo")
    pos = undo.start(col, "בדיקה")
    try:  # first: Anki's own error for a step that is gone (the error in the log)
        col.merge_undo_entries(pos + 9999)
        real = ""
    except Exception as e:  # noqa: BLE001
        real = str(e)
    try:
        undo.finish(col, pos + 9999)  # a step that is gone, as when another add-on cleared the queue
        ok = True
    except Exception as e:  # noqa: BLE001
        ok = str(e)
    check("undo: Anki says 'target undo op not found' for a lost step", "undo" in real.lower(), real)
    check("undo: a lost step doesn't fail the action", ok is True, ok)
    undo.finish(col, pos)
    did = mw.col.decks.id("לבדיקת ביטול")
    out = sl("exams.center").move_in(did)  # one of the actions in the log
    check("move to exams-only: works (one undo step)", out.startswith(sl("exams.center").root_name()), out)
    sl("exams.center").move_out(mw.col.decks.id_for_name(out))
    st = sl("home.state")
    st.put("welcome_done", True)  # (the first-run page comes before everything else)
    st.put("view", {"a": "card", "id": 1})  # a question deleted since
    page = sl("home.views").current_page([])
    check("a deleted question's page → the overview, no error", "ממתינות להיום" in page and (st.get("view") or {}).get("a") == "dash")


@step(500)
def x16_row_colour_switch():
    C = sl("core.config")
    F = sl("home.pages.frame")
    C.set_cfg("deck_color_mode", "row")
    check("deck colour over the whole row: the option's class", "color-rows" in F.frame("quiet", True, "decks", ""))
    C.set_cfg("deck_color_mode", "icon")
    C.set_cfg("side_switch", False)
    fr = F.frame("quiet", True, "books", "")
    check("the decks / books switch hidden: the decks shown, only ⊟ stays", 'data-act="side"' not in fr
          and 'data-act="collapse-all"' in fr and '<div id="sl2-decks" class="tree" >' in fr, fr[fr.find("side-head"):][:200])
    C.set_cfg("side_switch", True)
    fr = F.frame("quiet", True, "decks", "")
    row = fr[fr.find('class="deckhead-row"'):fr.find('class="searchbox side-search"')]
    check("⊟ sits in the decks' row (next to ⇅), with or without the switch", 'data-act="collapse-all"' in row
          and 'data-act="side-sort"' in row, row[:200])
    check("⊟ also beside the books' place search", 'data-act="collapse-all"' in sl("home.pages.sidebar").books_html())
    from aqt.qt import QIcon

    icons = sl("core.icons")
    check("Torah icons drawn", all(isinstance(icons.qicon(n), QIcon) for n in ("torah", "tablets", "gemara", "menorah",
                                                                            "magen", "shofar", "lulav", "kos", "temple", "yad")))


@step(1500)
def x18_a_bor_sod():
    col = mw.col
    st = sl("home.state")
    st.put("welcome_done", True)
    did = col.decks.id("עיון::בדיקה")
    for i, key in enumerate(("92:3", "92:1")):
        n = col.new_note(_model(col))
        n.fields[0] = f"שאלת עיון {i}"
        n.fields[1] = f"תשובת עיון {i}"
        n.tags = [sl("places.tags").make_tag("shulchan_arukh_yoreh_de_ah", key)]
        col.add_note(n, did)
        FX["x18_cid"] = n.cards()[0].id
    P = sl("home.pages")
    rp = P.reader_page("shulchan_arukh_yoreh_de_ah", "92")
    check("all questions here: in the order of the seifim, answers hidden", rp.find("שאלת עיון 1") < rp.find("שאלת עיון 0")
          and rp.count('class="a-side" hidden') >= 2, rp[:200])
    check("place page: the button", 'data-act="place-read"' in P.place_page("shulchan_arukh_yoreh_de_ah", "92"))
    sb = sl("home.pages.sidebar")
    sb.set_favorite("shulchan_arukh_yoreh_de_ah", "92", True)
    html = sb.books_html()
    check("favourites: at the top of the books tree", "★ שלי" in html and html.find("★ שלי") < html.find("הספרים שלי"))
    sb.set_favorite("shulchan_arukh_yoreh_de_ah", "92", False)
    check("favourites: taken off", "★ שלי" not in sb.books_html())
    n = col.get_card(FX["x18_cid"]).note()
    n.fields[1] = '<img src="x" onerror="alert(1)">טקסט'
    col.update_note(n)
    page = P.card_page(FX["x18_cid"])
    check("a field with code: shown without it, not edited in place", "onerror" not in page and "עורך מלא" in page
          and "טקסט" in page and "onerror" in col.get_card(FX["x18_cid"]).note().fields[1])
    sl("home.bridge").dispatch({"a": "place-read", "book": "shulchan_arukh_yoreh_de_ah", "key": "92"})


@step(1200)
def x18_b_reveal():
    _web().eval("document.querySelector('#sl2 .readcard [data-act=read-reveal]').click();")


@step(800)
def x18_c_check():
    _js("document.querySelectorAll('#sl2 .readcard .a-side:not([hidden])').length", "x18_open")
    sl("home.actions").question_from(FX["x18_cid"], "קטע מסומן <b>")


@step(2500)
def x18_d_check():
    check("all questions here: a click shows one answer", FX.get("x18_open") == 1, FX.get("x18_open"))
    wins = [w for w in QApplication.topLevelWidgets() if type(w).__name__ == "AddWindow" and w.isVisible()]
    ok = bool(wins) and "קטע מסומן &lt;b&gt;" in wins[-1].panel.note.fields[1] and "צ״ב" in wins[-1].panel.place_res.toolTip()
    check("question from a selection: editor opens with the text and the place", ok,
          (len(wins), wins[-1].panel.note.fields[1] if wins else None))
    for w in wins:
        w.close()


# ---------------------------------------------------------------- 2.0.21: answer buttons and editing off by default


@step(500)
def x21_a_defaults():
    C = sl("core.config")
    C.set_many({"inline_edit": False, "answer_buttons_style": False})
    col = mw.col
    did = col.decks.id("כפתורים::ברירת מחדל")
    for i in range(3):
        n = col.new_note(_model(col))
        n.fields[0] = f"שאלה בלי עריכה {i}"
        n.fields[1] = f"תשובה {i}"
        col.add_note(n, did)
    col.decks.select(did)
    mw.moveToState("review")


@step(2500)
def x21_b_look():
    _rv_js("document.querySelectorAll('#slr .slr-f').length", "x21_wrapped")
    _bot_js("document.documentElement.classList.contains('slr-styled')", "x21_styled")
    sl("review").toggle_fields()


@step(1200)
def x21_c_panel():
    check("editing off: the card's fields aren't made editable", FX.get("x21_wrapped") == 0, FX.get("x21_wrapped"))
    check("the add-on's answer buttons off: Anki's own buttons", FX.get("x21_styled") is False, FX.get("x21_styled"))
    _rv_js("[document.querySelectorAll('#slr-p-fields .slr-f').length,"
           " (function(){var f=document.querySelector('#slr-p-fields .slr-f'); if(!f) return false; f.click();"
           " return f.isContentEditable;})()]", "x21_panel")


@step(800)
def x21_d_check():
    r = FX.get("x21_panel") or [0, False]
    check("F2 without editing on the card: every field, and a click edits", r[0] >= 2 and r[1] is True, r)
    mw.reviewer.web.eval("document.dispatchEvent(new KeyboardEvent('keydown',{key:'Escape',bubbles:true}));")
    sl("review").toggle_fields()
    mw.moveToState("deckBrowser")


# ---------------------------------------------------------------- 2.0.19: the deck page, quick add


@step(1500)
def x19_a_deck_page():
    C = sl("core.config")
    P = sl("home.pages")
    did = FX["d1"]
    html = P.deck_page(did)
    check("deck page: 'לימוד החפיסה' studies this deck (not the custom-study page)",
          'data-act="study-deck"' in html and "לימוד החפיסה" in html, html[:300])
    check("deck page: a prominent 'מבחן ותרגול' button", 'class="primary big-exam"' in html and "מבחן ותרגול" in html)
    check("deck page: the buttons above the numbers", 0 < html.find('class="mainacts"') < html.find('class="stats"'))
    C.set_cfg("deck_page_buttons_top", False)
    html = P.deck_page(did)
    check("deck page: the setting off – the numbers first", 0 < html.find('class="stats"') < html.find('class="mainacts"'))
    C.set_cfg("deck_page_buttons_top", True)
    nav = sl("home.cmds.navigate")
    st = sl("home.state")
    st.put("add_keep", True)
    st.put("add_place", ["יו״ד פז א", "יורה דעה פז א"])
    check("a question from a deck: without last time's place", nav._place_text({"deck": did}) == ("", ""),
          nav._place_text({"deck": did}))
    check("a question from elsewhere: last time's place stays", nav._place_text({})[0] == "יו״ד פז א")
    check("a question from a place: that place", nav._place_text({"deck": did, "book": "shulchan_arukh_yoreh_de_ah",
                                                                  "key": "92"})[0] != "")
    C.set_cfg("add_from_deck_no_place", False)
    check("the setting off: from a deck too, last time's place", nav._place_text({"deck": did})[0] == "יו״ד פז א")
    C.set_cfg("add_from_deck_no_place", True)
    w = sl("questions.addwindow").open_add_window(did, "", blank=True)
    place = getattr(w.panel, "place", None)
    check("the add window from a deck: the place field empty", place is None or place.text() == "",
          place.text() if place is not None else None)
    w.close()
    st.put("add_place", ["", ""])
    sl("home.bridge").dispatch({"a": "study-deck", "id": did})


@step(2000)
def x19_b_studying():
    did = FX["d1"]
    check("'לימוד החפיסה': studying that deck", mw.state in ("review", "overview")
          and mw.col.decks.get_current_id() == did, (mw.state, mw.col.decks.get_current_id(), did))
    Q = sl("questions.quickwin")
    check("quick add: the desktop shortcut's file is recognised", Q._is_ours('"C:\\x\\quick.slqadd"')
          and not Q._is_ours("C:\\x\\deck.apkg"))
    sc = Q._open.get("key")
    check("quick add: the key works all over Anki", sc is not None and sc.key().toString() == "Alt+Q",
          sc.key().toString() if sc is not None else None)
    w = Q.open_quick()  # in the middle of studying
    check("quick add: the small window opens (also while studying)", w is not None and w.isVisible())
    check("quick add: the deck of the question being studied", w.deck.currentData() == did
          or mw.state != "review", (w.deck.currentData(), did))
    w.deck.setCurrentIndex(w.deck.findData(did))
    w.question.setPlainText("שאלה מהירה לבדיקה")
    w.answer.setPlainText("שורה אחת\nשורה שתיים")
    if w.place is not None:
        w.place.setText("")
    ok = w.add()
    nids = mw.col.find_notes('"שאלה מהירה לבדיקה"')
    n = mw.col.get_note(nids[0]) if nids else None
    check("quick add: the question added to the chosen deck", ok and len(nids) == 1
          and n.cards()[0].did == did and "שורה אחת<br>שורה שתיים" in n.fields[1], (ok, nids))
    check("quick add: ready for the next one", w.question.toPlainText() == "" and "נוספה" in w.msg.text())
    w.question.setPlainText("   ")
    check("quick add: an empty question isn't added", w.add() is False)
    Q.close()
    check("quick add: closed", Q._open["win"] is None)
    mw.moveToState("deckBrowser")


@step(1500)
def x20_a_quick_rich():
    """2.0.20: the quick window right to left, bold & highlight, the place's deck, several questions."""
    from aqt.qt import Qt, QTextCursor

    C = sl("core.config")
    Q = sl("questions.quickwin")
    did = FX["d1"]
    w = Q.open_quick()
    w.set_mode(0)
    check("quick add: right to left", w.layoutDirection() == Qt.LayoutDirection.RightToLeft)
    w.deck.setCurrentIndex(w.deck.findData(did))
    w.question.setPlainText("מה דין חלב")
    cur = w.question.textCursor()
    cur.movePosition(QTextCursor.MoveOperation.Start)
    cur.movePosition(QTextCursor.MoveOperation.EndOfWord, QTextCursor.MoveMode.KeepAnchor)
    w.question.setTextCursor(cur)
    Q._format(w.question, "b")
    w.answer.setPlainText("אסור")
    cur = w.answer.textCursor()
    cur.select(QTextCursor.SelectionType.Document)
    w.answer.setTextCursor(cur)
    Q._format(w.answer, "h")
    q_html, a_html = Q.rich_html(w.question.document()), Q.rich_html(w.answer.document())
    check("quick add: bold kept as <b>", q_html == "<b>מה</b> דין חלב", q_html)
    check("quick add: highlight kept", "background-color" in a_html and "אסור" in a_html, a_html)
    w.question.setHtml('<span style="font-family:Arial; font-size:30pt; color:red">גדול</span> <a href="x">קישור</a>')
    check("quick add: pasted fonts / colours / links left out", Q.rich_html(w.question.document()) == "גדול קישור",
          Q.rich_html(w.question.document()))
    w.question.setPlainText("שאלה לחפיסת המקום")
    if w.place is not None and w.by_place is not None:
        C.set_cfg("place_decks", True)
        w.by_place.setChecked(True)
        w.place.setText("יו״ד פז א")
        check("quick add: with a place, the deck is the place's", not w.deck.isEnabled() and "✓" in w.place_res.text(),
              w.place_res.text())
        ok = w.add()
        nids = mw.col.find_notes('"שאלה לחפיסת המקום"')
        deck = mw.col.decks.name(mw.col.get_note(nids[0]).cards()[0].did) if nids else ""
        check("quick add: added to the place's deck", ok and "סימן" in deck and deck.startswith("שולחן ערוך"), deck)
        w.by_place.setChecked(False)
        C.set_cfg("place_decks", False)
        w.place.setText("זה לא מקום בכלל")
        w.question.setPlainText("עוד שאלה")
        check("quick add: a place that isn't understood – not added", w.add() is False and "לא זוהה" in w.msg.text())
        w.place.setText("")
    w.set_mode(1)
    w.many.setPlainText("שאלה רבים א – תשובה א\nשאלה רבים ב | תשובה ב\nשאלה רבים ג – תשובה ג")
    FX["x20_w"] = w


@step(1200)
def x20_b_quick_many():
    w = FX["x20_w"]
    did = FX["d1"]
    check("several questions: counted", "זוהו 3" in w.many_count.text(), w.many_count.text())
    ok = w.add()
    nids = mw.col.find_notes('"שאלה רבים*"')
    check("several questions: all added, to the chosen deck", ok and len(nids) == 3
          and all(mw.col.get_note(n).cards()[0].did == did for n in nids), (ok, len(nids)))
    check("several questions: the box empties", w.many.toPlainText().strip() == "" and "נוספו 3" in w.msg.text(),
          (w.many.toPlainText(), w.msg.text()))
    w.many.setPlainText("שאלה רבים א – תשובה א")
    check("several questions: one already there isn't added again", w.add() is False)
    w.set_mode(0)
    sl("questions.quickwin").close()
    C = sl("core.config")
    F = sl("theme.frameless")
    from aqt.qt import QDialog, QVBoxLayout, Qt, QWidget

    d = QDialog()
    QVBoxLayout(d)
    check("frameless windows: off by default – nothing changes", F.make_frameless(d) is False
          and not d.windowFlags() & Qt.WindowType.FramelessWindowHint)
    C.set_cfg("frameless_windows", True)
    check("frameless windows: on – a title bar of the add-on's own",
          F.make_frameless(d) is True and bool(d.windowFlags() & Qt.WindowType.FramelessWindowHint)
          and d.findChild(QWidget, "slTitleBar") is not None)
    d.deleteLater()
    from aqt import dialogs

    was_open = dialogs._dialogs.get("Browser", [None, None])[1] is not None
    b = dialogs.open("Browser", mw)
    if not was_open:
        check("frameless windows: the browser, with ─ ☐ ✕ of its own", getattr(b, "_sl_frameless", False)
              and bool(b.windowFlags() & Qt.WindowType.FramelessWindowHint) and b.findChild(QWidget, "slWinBtns") is not None)
    FX["x20_browser"] = b
    C.set_cfg("frameless_windows", False)


@step(800)
def x20_c_close():
    b = FX.get("x20_browser")
    if b is not None:
        b.close()


# ---------------------------------------------------------------- 2.0.23: מקורות מאוצריא, drag, the decks' head, backup


@step(1500)
def x23_a_api():
    import sys as _sys

    api = sl("api")
    C = sl("core.config")
    check("api.py: name and version for other add-ons", api.API_NAME == "seder_limud" and api.API_VERSION >= 1)
    hit = api.find_place(["זה לא מקום", "יו״ד פז א"])
    check("api: find_place – the first text that is a place", bool(hit) and hit[0] == "shulchan_arukh_yoreh_de_ah", hit)
    check("api: count_at", isinstance(api.count_at("shulchan_arukh_yoreh_de_ah", "92"), int))
    FX["x23_ozs"] = "otzaria_sources" in _sys.modules
    FX["x23_orig"] = api.source_opener()
    if FX["x23_ozs"]:
        check("מקורות מאוצריא (2.1): gave Seder Limud its opener", callable(FX["x23_orig"]))
    calls = []
    api.register_source_opener(lambda note=None, place=None: calls.append((note, place)))
    cid = FX["cids"][0]
    page = sl("home.pages").card_page(cid)
    check("question page: 📜 מקור when another add-on opens sources", 'data-act="source"' in page)
    sl("home.bridge").dispatch({"a": "source", "id": cid})
    check("question page: 📜 מקור gives the question's note", len(calls) == 1
          and calls[0][0] is not None and calls[0][0].id == mw.col.get_card(cid).nid, calls)
    add = sl("home.pages").add_page(FX["d1"], "", "")
    check("add page (the add-on's own): 📜 next to מאיפה", 'data-act="add-source"' in add)
    sl("home.bridge").dispatch({"a": "add-source", "place": "יו״ד פז א", "fields": ["שאלה מדף ההוספה", "תשובה"]})
    check("add page: 📜 – the place written and the question so far (not added yet)", len(calls) == 2
          and calls[1][1] and calls[1][1][0] == "shulchan_arukh_yoreh_de_ah" and calls[1][0].fields[0] == "שאלה מדף ההוספה"
          and not calls[1][0].id, calls[1:])
    sl("home.bridge").dispatch({"a": "add-source", "place": "", "fields": ["x"]})
    check("add page: 📜 without a place – nothing opens", len(calls) == 2)
    del calls[1:]
    FX["x23_calls"] = calls
    sl("home.bridge").dispatch({"a": "drag", "on": 1})
    on = mw.web.allow_drops
    sl("home.bridge").dispatch({"a": "drag", "on": 0})
    check("drag: Anki's page takes a drop only while a question is dragged", on is True and mw.web.allow_drops is False)
    fr = sl("home.pages.frame").frame("quiet", True, "decks", "")
    check("top bar: ⤓ גיבוי", 'data-act="backup"' in fr)
    check("top bar: a row the user kept as the default gets גיבוי", "topbar_buttons" not in
          sl("core.config").migrate_dict({"config_version": 4, "topbar_buttons": list(sl("core.config").TOPBAR_2_0_10)}))
    did = FX["d1"]
    html = sl("home.pages").deck_page(did)
    check("deck page: study and exam right below the title", 0 < html.find('class="mainacts"') < html.find('class="tiles"')
          < html.find('class="stats"') and html.find("titlerow") < html.find("mainacts"))
    check("deck page: 'מבחן ותרגול' in the regular colour (no gold rule)",
          ".big-exam {" not in open(os.path.join(os.path.dirname(sl("home").__file__), "web", "home.css"), encoding="utf-8").read())
    del C
    # the drag, as the page does it: dragstart → allowed, drop on a deck → moved, dragend → not allowed
    col = mw.col
    src_did, dst_did = col.decks.id("גרירה::מקור"), col.decks.id("גרירה::יעד")
    n = col.new_note(_model(col))
    n.fields[0] = "שאלה לגרירה"
    col.add_note(n, src_did)
    FX["x23_drag"] = (n.cards()[0].id, dst_did)
    st = sl("home.state")
    st.put("open_decks", sorted(set(st.get("open_decks", [])) | {str(col.decks.id_for_name("גרירה"))}))
    st.put("side_mode", "decks")
    sl("home").go_home()


@step(3000)
def x23_b_drag():
    cid, dst = FX["x23_drag"]
    # (wait for the home page: it may still be drawing after go_home)
    _when_ready("#sl2 .row.dropdeck[data-id=\"%d\"]" % dst,
        "var b=document.createElement('button');b.className='q';b.setAttribute('draggable','true');"
        "b.dataset.id='%d';document.querySelector('#sl2 .side').appendChild(b);window._sl2dt=new DataTransfer();"
        "b.dispatchEvent(new DragEvent('dragstart',{bubbles:true,dataTransfer:window._sl2dt}));" % cid)
    QTimer.singleShot(1500, lambda: FX.__setitem__("x23_drops_on", mw.web.allow_drops))
    QTimer.singleShot(1700, lambda: _web().eval(
        "(function(){var r=document.querySelector('#sl2 .row.dropdeck[data-id=\"%d\"]');"
        "if(r)r.dispatchEvent(new DragEvent('drop',{bubbles:true,cancelable:true,dataTransfer:window._sl2dt}));"
        "document.dispatchEvent(new DragEvent('dragend',{bubbles:true}));})();" % dst))


@step(1500)
def x23_c_dropped():
    cid, dst = FX["x23_drag"]
    check("drag: dragging a question allows the drop", FX.get("x23_drops_on") is True, FX.get("x23_drops_on"))
    check("drag: dropped on a deck – the question moved there", mw.col.get_card(cid).did == dst, mw.col.get_card(cid).did)
    check("drag: after dragging, drops not allowed again", mw.web.allow_drops is False)
    _js("(function(){var s=document.querySelector('#sl2 .side');var row=document.querySelector('#sl2 .deckhead-row');"
        "s.style.width='215px';SL2.fitHead();var narrow=row.className;s.style.width='600px';SL2.fitHead();"
        "var wide=row.className;s.style.width='';SL2.fitHead();return [narrow,wide,row.scrollWidth<=row.clientWidth+1];})()",
        "x23_head")


@step(800)
def x23_d_quick():
    from aqt.qt import QPushButton, QScrollArea

    r = FX.get("x23_head") or ["", "", False]
    check("a narrow sidebar: the buttons get smaller, one row", ("tight" in r[0]) and "tight" not in r[1], r)
    api = sl("api")
    store = sl("places.store")
    Q = sl("questions.quickwin")
    mw.pm.profile.pop(Q.GEOM_KEY + "Geom", None)  # (as the first time: no size kept)
    w = Q.open_quick()
    w.set_mode(0)
    from aqt.qt import QApplication as _QA, QCursor as _QC

    area = (_QA.screenAt(_QC.pos()) or _QA.primaryScreen()).availableGeometry()
    g = w.frameGeometry()
    check("quick add (2.0.36): the first time on the left third of the screen, its whole height",
          abs(g.left() - area.left()) <= 2 and abs(w.width() - max(260, area.width() // 3)) <= 2
          and w.height() >= min(area.height() - 60, 300), (g, area))
    hint = w.minimumSizeHint()
    check("quick add (2.0.36): no scroll bar – everything shrinks with the window", w.findChild(QScrollArea) is None
          and hint.width() <= 340 and hint.height() <= 360, (hint.width(), hint.height()))
    w.resize(330, 260)
    res = {}
    if w.place is not None:
        for text in ("יו״ד פז א", "שבת ב.", "ברכות ב ע״א", "בראשית א ב", "משנה ברכות א ב", "או״ח א", "רמב״ם תפילה א א"):
            w.place.setText(text)
            hit = store.resolve(text)
            res[text] = (w.place_res.text(), bool(hit and hit[1]))
        put("quick.places", res)
        check("quick add: a place is recognised (✓) like in the add window",
              all(v[0].startswith("✓") == v[1] for v in res.values()) and res["יו״ד פז א"][0].startswith("✓"), res)
        src = [b for b in w.findChildren(QPushButton) if b.text() == "📜"]
        check("quick add: 📜 next to the place (when sources open)", len(src) == 1)
        w.place.setText("יו״ד פז א")
        w.question.setPlainText("שאלה למקור")
        if src:
            src[0].click()
        calls = FX["x23_calls"]
        check("quick add: 📜 – the place and the question so far", len(calls) == 2 and calls[1][1] and
              calls[1][1][0] == "shulchan_arukh_yoreh_de_ah" and "שאלה למקור" in calls[1][0].fields[0], calls[1:])
        w.place.setText("")
    Q.close()
    api.register_source_opener(FX["x23_orig"])  # back to the real one (מקורות מאוצריא), if it's here
    # the add window: the place written in "מאיפה" is the place for Anki's editor inside it
    aw = sl("questions.addwindow").open_add_window(FX["d1"], "יו״ד פז א")
    FX["x23_aw"] = aw


@step(2500)
def x23_e_editor():
    aw = FX["x23_aw"]
    api = sl("api")
    p = api.place_for_editor(aw.panel.editor)
    check("api: place_for_editor – the place written in the add window", p and p[0] == "shulchan_arukh_yoreh_de_ah", p)
    check("api: place_for_editor – another editor: none", api.place_for_editor(object()) is None)
    if FX.get("x23_ozs"):
        import sys as _sys

        ed = _sys.modules.get("otzaria_sources.ui.editor")
        check("מקורות מאוצריא: 📜 in Anki's editor", ed is not None)
        aw.panel.editor.note.fields[0] = "מה הדין בבשר בחלב"
        if ed is not None:
            ed.open_from_editor(aw.panel.editor)  # what the 📜 button does


@step(6000)
def x23_f_source_window():
    if FX.get("x23_ozs"):
        wins = [w for w in QApplication.topLevelWidgets() if type(w).__name__ == "SourceWindow" and w.isVisible()]
        check("מקורות מאוצריא: from the add window (before the question is added) – the source opens", bool(wins),
              [type(w).__name__ for w in QApplication.topLevelWidgets() if w.isVisible()])
        if wins:
            w = wins[0]
            area = sl("core.ui").available_screen(w)
            check("מקורות 2.4: beside a separate window – a framed window (min / max / close), the screen's height",
                  getattr(w, "_framed", None) is True and w.frameGeometry().height() >= area.height() - 4,
                  (w.frameGeometry(), area))
        for w in wins:
            w.close()
    FX["x23_aw"].close()


# ---------------------------------------------------------------- 2.0.25 (+ מקורות מאוצריא 2.2): the source beside the writing


@step(1500)
def x25_a_side():
    import sys as _sys

    from aqt.qt import QRect

    api = sl("api")
    check("api: version 2 (beside, side_room)", api.API_VERSION >= 2)
    g = mw.geometry()
    api.side_room(True, g.left() + 400)
    _js("[(document.getElementById('sl2')||{dataset:{}}).dataset.sourceRoom||'',"
        " getComputedStyle(document.getElementById('sl2-main')).paddingLeft]", "x25_room")
    FX["x25_ozs"] = "otzaria_sources.ui.window" in _sys.modules
    if FX["x25_ozs"]:
        W = _sys.modules["otzaria_sources.ui.window"]
        scr = QRect(0, 0, 1920, 1040)
        r, _m, inside = W.side_plan(QRect(1000, 50, 900, 900), scr)
        check("מקורות 2.2: a window with room on the screen – the source next to it, outside",
              r is not None and not inside and r.right() < 1000 and r.width() >= W.MIN_SIDE, (r, inside))
        r, _m, inside = W.side_plan(QRect(0, 0, 1920, 1040), scr)
        check("מקורות 2.2: a window over the whole screen – inside it", r is None and inside)
        r, _m, inside = W.side_plan(QRect(0, 0, 640, 1040), scr)
        check("מקורות 2.3: room on both sides – the source on the right of the window (the quick add window's left third)",
              r is not None and r.left() > 640 and r.height() == 1040, r)


@step(6000)  # (the wait comes after the step: the source opens in the background)
def x25_a2_room():
    r = FX.get("x25_room") or ["", ""]
    check("side_room: the home page makes room on its left", r[0] == "1" and r[1] not in ("", "0px"), r)
    sl("api").side_room(False)
    if FX.get("x25_ozs"):
        # the add page: 📜 → the source on the left of Anki's window, the page moves right
        sl("home.bridge").dispatch({"a": "add-source", "place": "יו״ד פז א", "fields": ["מה הדין בבשר בחלב", ""]})


@step(1000)
def x25_b_opened():
    if FX.get("x25_ozs"):
        wins = [w for w in QApplication.topLevelWidgets() if type(w).__name__ == "SourceWindow" and w.isVisible()]
        w = wins[0] if wins else None
        check("מקורות 2.2: from the add page – the source opens beside it, not over all of Anki",
              w is not None and getattr(w, "_side", False) and w.geometry().width() < mw.geometry().width(),
              (w.geometry() if w else None, mw.geometry()))
        FX["x25_win"] = w
        _js("(document.getElementById('sl2')||{dataset:{}}).dataset.sourceRoom||''", "x25_room_open")


@step(1000)
def x25_c_closed():
    import sys as _sys

    w = FX.get("x25_win")
    if w is not None:
        check("מקורות 2.2: the page moved only when the source sits inside Anki's window",
              (FX.get("x25_room_open") == "1") == bool(getattr(w, "_room", False)), (FX.get("x25_room_open"), w._room))
        w.hide()
        _js("(document.getElementById('sl2')||{dataset:{}}).dataset.sourceRoom||''", "x25_room_closed")
    svc = _sys.modules.get("otzaria_sources.ui.service")
    if svc is not None:
        # the library isn't found on this computer → choose seforim.db; the choice is saved in db_path
        otzdb = _sys.modules["otzaria_sources.core.otzdb"]
        real, _how = otzdb.find_db("")
        orig_find, orig_ask = otzdb.find_db, svc._ask_db_path
        mgr, name = mw.addonManager, "otzaria_sources"
        try:
            otzdb.find_db = lambda override="": ((real, "db_path") if override == str(real) else (None, "לא נמצא"))
            svc._ask_db_path = lambda: str(real)
            svc.reset()
            svc._state["asked"] = False
            src = svc.sources_or_ask()
            check("מקורות 2.2: library not found – choosing seforim.db opens it and keeps the choice",
                  src is not None and (mgr.getConfig(name) or {}).get("db_path") == str(real), mgr.getConfig(name))
        finally:
            otzdb.find_db, svc._ask_db_path = orig_find, orig_ask
            conf = dict(mgr.getConfig(name) or {}, db_path="")
            mgr.writeConfig(name, conf)
            svc.reset()
            svc._state["asked"] = False


@step(600)
def x25_d_check():
    if FX.get("x25_win") is not None:
        check("מקורות 2.2: closing the source – the page back in place", FX.get("x25_room_closed") == "", FX.get("x25_room_closed"))
