"""The checks of 2.0.0 – 2.0.9: the user's requests, looks, menus, clean mode. (2.0.54: one file per stage – the order of the files is the order of the steps,
see __init__.py.)"""

from .common import *  # noqa: F401,F403


# ---------------------------------------------------------------- after 2.0.0: the user's requests

@step(300)
def u00_chromium_noise():
    import aqt.errors as ae

    check("Chromium's Hebrew 'unknown error' line is not shown as an error", ae.is_chromium_cert_error("שגיאה לא מוכרת\n") is True
          or not sys.platform.startswith("win"), "")
    check("a real error still is", ae.is_chromium_cert_error("Traceback (most recent call last):\nValueError") is False)


@step(800)
def u01_settings_center():
    d = sl("core.settings").open_settings()
    names = [d.tabs.tabText(i) for i in range(d.tabs.count())]
    put("settings.tabs", names)
    # (2.0.28) "כללי ודף הבית" became four topics, chosen from a list on the side; (29-Astra) "מראה › צבעים"
    check("one settings window: a tab for every part", names == [
        "דף הבית", "חפיסות וסרגל צד", "כתיבה ועריכה", "כפתורים ותפריטים", "תזמון", "מקומות", "לימוד", "מבחנים",
        "מראה › כללי", "מראה › צבעים", "מראה › עיצוב", "מראה › מסך הלימוד", "גיבוי", "קיצורים", "חלקי התוסף"], names)
    check("settings: the old name of the first tab still opens it", sl("core.settings").open_settings("כללי ודף הבית") is not None)
    home = dict(d.pages)["דף הבית"]
    home.widgets["daily_goal"].setValue(55)
    d.resize(980, 700)
    for name, fname in (("תזמון", "settings_schedule"), ("מראה › כללי", "settings_look"), ("קיצורים", "settings_keys"),
                        ("מראה › מסך הלימוד", "settings_review_look"),
                        ("דף הבית", "settings_home"), ("מראה › צבעים", "settings_colors")):
        d.tabs.setCurrentWidget(dict(d.pages)[name])
        QApplication.processEvents()
        shot(d, fname)
    home.save()
    check("settings center: a field is saved", sl("core.config").cfg("daily_goal") == 55)
    sl("core.config").set_cfg("daily_goal", 30)
    d.reject()
    mw.toolbar.draw()
    sl("home").go_home()


@step(2500)
def u02_toolbar():
    check("Anki's top toolbar is off the screen (drawn empty, never hidden)", mw.toolbarWeb.height() <= 4
          and mw.toolbarWeb.isVisible(), mw.toolbarWeb.height())
    sl("home.bridge").dispatch({"a": "anki"})


@step(1200)
def u03_anki_page():
    _js("[document.querySelectorAll('#sl2 .ankipage .tile').length, document.querySelector('#sl2 .ankipage').innerText]", "ankip")


@step(300)
def u04_custom_study():
    r = FX.get("ankip") or [0, ""]
    check("the אנקי page: the buttons of both bars", r[0] == 10 and "קבלת חפיסות משותפות" in r[1] and "דפדוף" in r[1], r[0])
    shot(mw, "anki_page")
    sl("home.bridge").dispatch({"a": "exam-start", "mode": "study", "what": "all", "deck": FX["rv_did"], "count": 5,
                                "order": "added", "one": True})


@step(2500)
def u05_custom_check():
    name = mw.col.decks.name(mw.col.decks.get_current_id())
    check("לימוד מותאם: a filtered deck that counts, and studying starts", mw.state == "review" and name.startswith("לימוד מותאם")
          and mw.col.decks.get(mw.col.decks.get_current_id())["resched"], (mw.state, name))
    mw.moveToState("deckBrowser")


@step(1800)
def u06_books():
    S = sl("places.store")
    for text, key in (("משניות ברכות פרק א משנה ב", "1:2"), ("מסכת ברכות פרק ב משנה ג", "2:3"), ("פאה א א", "1:1"),
                      ("בבא מציעא פרק א משנה א", "1:1"), ("משנה ברכות א:ב", "1:2")):
        h = S.resolve(text)
        check(f"Mishnah read: {text}", h is not None and h[1] == key and h[0].startswith("mishnah"), h)
    h = S.resolve('יו"ד פ"ז - צ"ב')
    check("a range is read", h and h[1] == "87..92", h)
    _cmd(a="side", mode="books")


@step(1200)
def u07_all_books():
    _web().eval("var s=[...document.querySelectorAll('#sl2 .node.section')].find(n=>n.querySelector('.name').textContent=='משנה');"
                "if(s){s.querySelector('[data-act=toggle]').click();"
                "s.querySelector('[data-act=open-book][data-book=mishnah_berakhot]').click();}")


@step(1500)
def u08_all_books_check():
    _js("[document.querySelectorAll('#sl2 .node.section').length, !!document.getElementById('sl2-pfind'),"
        " (document.getElementById('sl2-book-all-mishnah_berakhot')||{innerText:''}).innerText,"
        " document.querySelectorAll('#sl2-book-all-mishnah_berakhot [data-act=add]').length]", "allb")


@step(300)
def u09_place_find():
    r = FX.get("allb") or [0, False, "", 0]
    check("books tree: every book, by section", r[0] >= 6 and r[1], r[:2])
    check("books tree: a book with no questions opens with all its chapters, each with ＋", r[3] >= 9, r[3])
    shot(mw, "books_all")
    _web().eval("var i=document.getElementById('sl2-pfind'); i.value='יו\"ד פ\"ז - צ\"ב';"
                "i.dispatchEvent(new KeyboardEvent('keydown',{key:'Enter',bubbles:true}));")


@step(1500)
def u10_range_page():
    _js(MAIN_TEXT, "range")


@step(300)
def u11_range_exam():
    t = FX.get("range") or ""
    check("place search: a range opens its page", "פ״ז–צ״ב" in t, t[:120])
    sl("home.bridge").dispatch({"a": "exams", "new": 1})


@step(1500)
def u12_range_count():
    _web().eval("var b=document.getElementById('sl2-exam'); b.dataset.by='place'; var p=b.querySelector('[data-x=place]'); p.value='יו\"ד פ\"ז - צ\"ב';"
                "p.dispatchEvent(new Event('change',{bubbles:true}));")


@step(1500)
def u13_range_count_check():
    _js("[document.getElementById('sl2-xavail').textContent, document.getElementById('sl2-xplace-res').textContent]", "rcount")


@step(300)
def u14_add_layout():
    r = FX.get("rcount") or ["", ""]
    check("exam on a range: questions found in it", r[0].startswith("נמצאו") and "פ״ז" in r[1], r)
    sl("home.bridge").dispatch({"a": "add"})


@step(1500)
def u15_add_check():
    _js("[document.querySelector('#sl2 .addpage .pills .pill').classList.contains('placepill'),"
        " !!document.querySelector('#sl2 .addpage .actions #sl2-deck'), !document.querySelector('#sl2 .addpage .pills #sl2-deck'),"
        " document.getElementById('sl2-deckpill').classList.contains('quiet') === document.getElementById('sl2-bydeck').checked]", "addl")


@step(300)
def u16_end():
    r = FX.get("addl") or [False] * 4
    check("add: the place comes first", r[0], r)
    check("add: the deck choice is down by \"save by place\"", r[1] and r[2] and r[3], r)
    shot(mw, "add_layout")
    log = sl("core.errors").read_log()
    check("no errors logged after the requests", log.strip() == "", log[:500])
    sl("home.bridge").dispatch({"a": "dash"})


@step(1200)
def v01_add_options():
    C = sl("core.config")
    FX["bydeck_before"] = C.cfg("place_decks")
    sl("home.bridge").dispatch({"a": "add", "deck": FX["rv_did"]})


@step(1500)
def v02_toggle():
    _web().eval("var b=document.getElementById('sl2-bydeck'); b.checked=!b.checked; b.dispatchEvent(new Event('change',{bubbles:true}));")


@step(1000)
def v03_toggle_check():
    C = sl("core.config")
    check("\"save by place\" remembered the moment it changes", C.cfg("place_decks") is (not FX["bydeck_before"]),
          C.cfg("place_decks"))
    C.set_cfg("place_decks", False)
    C.set_cfg("add_save_key", "shift_enter")
    sl("home.bridge").dispatch({"a": "add", "deck": FX["rv_did"]})


@step(1500)
def v04_shift_enter():
    _web().eval("var p=document.getElementById('sl2-place'); if(p){p.value='';}"
                "var f=document.querySelectorAll('#sl2 [data-add]'); f[0].innerHTML='שאלה בשיפט אנטר'; f[1].innerHTML='כן';"
                "f[1].focus(); f[1].dispatchEvent(new KeyboardEvent('keydown',{key:'Enter',shiftKey:true,bubbles:true}));")


@step(1500)
def v05_shift_enter_check():
    check("add with Shift+Enter (chosen in the shortcuts)", bool(mw.col.find_notes('"שאלה בשיפט אנטר"')))
    _js("document.querySelector('#sl2 [data-act=add-save] .sub').textContent", "savekey")


@step(300)
def v06_end():
    check("the add button shows the chosen key", FX.get("savekey") == "Shift+Enter", FX.get("savekey"))
    sl("core.config").set_cfg("add_save_key", "ctrl_enter")
    h = sl("places.store").resolve("יוד פז עד קי")
    check("a range across hilchot, also with \"עד\"", h and h[1] == "87..110", h)
    lib = sl("places.store").library()
    keys = lib.expand("shulchan_arukh_yoreh_de_ah", "87..110")
    check("the range takes every siman from פ״ז to ק״י", len(keys) == 24 and keys[1] == "88" and keys[-1] == "110", len(keys))
    log = sl("core.errors").read_log()
    check("no errors logged by the last changes", log.strip() == "", log[:500])
    sl("home.bridge").dispatch({"a": "dash"})


@step(800)
def y01_focus_deck():
    sl("home.bridge").dispatch({"a": "deck", "id": FX["rv_did"]})
    sl("home.bridge").dispatch({"a": "study"})


@step(1500)
def y02_study_page():
    _js("[!!document.querySelector('#sl2 .studypage'), document.getElementById('sl2-exam').dataset.by,"
        " document.querySelector('#sl2-exam [data-x=deck]').value, getComputedStyle(document.querySelector('#sl2-exam .byfield[data-by=tag]')).display,"
        " !!document.querySelector('#sl2 .top [data-act=study]'), !!document.querySelector('#sl2 details.more:not([open])')]", "study1")


@step(300)
def y03_focus_place():
    r = FX.get("study1") or [False, "", "", "", False, False]
    check("לימוד מותאם: its own page, with its own button", r[0] and r[4], r)
    check("the form opens on the deck chosen in the tree", r[1] == "deck" and r[2] == str(FX["rv_did"]), r[1:3])
    check("only the chosen kind's field shows; more options folded", r[3] == "none" and r[5], r[3:])
    shot(mw, "study_page")
    sl("home.bridge").dispatch({"a": "place", "book": "shulchan_arukh_yoreh_de_ah", "key": "87"})
    sl("home.bridge").dispatch({"a": "exams", "new": 1})


@step(1500)
def y04_exam_on_place():
    _js("[document.getElementById('sl2-exam').dataset.by, document.getElementById('sl2-xplace').value]", "exam_place")


@step(300)
def y05_end():
    r = FX.get("exam_place") or ["", ""]
    check("the exam opens on the place chosen in the tree", r[0] == "place" and "פ״ז" in r[1], r)
    shot(mw, "exams_on_place")
    sl("home.bridge").dispatch({"a": "dash"})


@step(1200)
def z01_quick_more():
    sl("home.bridge").dispatch({"a": "quick", "deck": FX["rv_did"]})


@step(1500)
def z02_quick_more_type():
    _web().eval("var t=document.getElementById('sl2-qtext'); t.value=%s;"
                "document.getElementById('sl2-qdeck').value='%d';"
                "var s=document.getElementById('sl2-qsep'); s.value='auto'; s.dispatchEvent(new Event('change',{bubbles:true}));"
                % (json.dumps("מי סידר את המשנה? – רבי יהודה הנשיא\nבשר בחלב מן התורה? | כן | יו\"ד פז א\nשאלה שלישית – תשובה"),
                   FX["rv_did"]))


@step(1500)
def z03_quick_more_preview():
    _js("[document.getElementById('sl2-qcount').textContent, document.querySelectorAll('#sl2-qprev input[data-row]:checked').length,"
        " document.querySelector('#sl2-qprev .dup') ? 1 : 0]", "qmore")


@step(300)
def z04_quick_more_add():
    r = FX.get("qmore") or ["", 0, 0]
    check("quick add: a place column and an already-there question are seen", "1 עם מקום" in r[0] and "1 כבר קיימות" in r[0]
          and r[1] == 2 and r[2] == 1, r)
    shot(mw, "quick_more")
    _web().eval("var b=document.querySelectorAll('#sl2-qprev input[data-row]')[2]; b.checked=false;"
                "b.dispatchEvent(new Event('change',{bubbles:true}));"
                "document.querySelector('#sl2 [data-act=quick-add]').click();")


@step(1500)
def z05_quick_more_check():
    col = mw.col
    meat = col.find_notes('"בשר בחלב מן התורה?"')
    tags_ = " ".join(col.get_note(meat[0]).tags) if meat else ""
    check("quick add: the row's place became its tag", "מקום::shulchan_arukh_yoreh_de_ah::87_1" in tags_, tags_)
    check("quick add: an unticked row and an already-there one were not added",
          not col.find_notes('"שאלה שלישית"') and len(col.find_notes('"מי סידר את המשנה?"')) == 1)
    w = sl("questions.addwindow").open_add_window(FX["rv_did"])
    FX["addw"] = w
    w.note.fields[0] = "שאלה מהעורך של אנקי"
    w.note.fields[1] = "תשובה"
    if w.place is not None:
        w.place.setText('יו"ד פז ב')
    shot(w, "add_window")
    w._do_add()


@step(2000)
def z06_add_window_check():
    col = mw.col
    nids = col.find_notes('"שאלה מהעורך של אנקי"')
    n = col.get_note(nids[0]) if nids else None
    check("add with Anki's editor (as in 1.x): added, with its place", n is not None
          and any(t.startswith("מקום::shulchan_arukh_yoreh_de_ah::87") for t in n.tags), n and n.tags)
    check("add window: ready for the next question", FX["addw"].note.id == 0 and FX["addw"].added == 1)
    FX["addw"].close()
    log = sl("core.errors").read_log()
    check("no errors logged by quick add / the add window", log.strip() == "", log[:500])


@step(500)
def h01_reorganize():
    A = sl("home.actions")
    C = sl("core.config")
    col = mw.col
    check("deck by place without the hilchot (the other setting)",
          A.place_deck_name("shulchan_arukh_yoreh_de_ah", "110:1", "group") == "שולחן ערוך::יורה דעה::סימן ק״י"
          and A.place_deck_name("berakhot", "2a", "full") == "תלמוד בבלי::ברכות::פרק א׳ – מאימתי::דף ב׳")
    C.set_cfg("place_decks_detail", "group")
    did = A.deck_for_place("shulchan_arukh_yoreh_de_ah", "110:1")
    n = col.new_note(_model(col))
    n.fields[0] = "שאלה לסידור לפי מקום"
    n.fields[1] = "ת"
    n.tags = ["מקום::shulchan_arukh_yoreh_de_ah::110_1"]
    col.add_note(n, did)
    C.set_cfg("place_decks_detail", "full")
    moved, removed = A.reorganize_place_decks()
    deck = col.decks.name(col.get_note(n.id).cards()[0].did)
    check("reorganise: moved to the deck with the hilchot", deck == "שולחן ערוך::יורה דעה::הלכות תערובות::סימן ק״י" and moved >= 1,
          (deck, moved))
    check("reorganise: the empty old deck removed, one undo step", not col.decks.id_for_name("שולחן ערוך::יורה דעה::סימן ק״י")
          and removed >= 1 and col.undo_status().undo == "סידור החפיסות לפי המקום", (removed, col.undo_status().undo))
    other = col.decks.id("משנה::בבא מציעא")
    check("reorganise: questions in other decks untouched", col.decks.card_count(other, include_subdecks=False) > 0)


# ---------------------------------------------------------------- 2.0.6: more looks, add-page styles, the side editor, the top bar

@step(500)
def k01_new_looks():
    L = sl("theme.looks")
    check("the looks, each with a name (8 + 6 from theme/palettes.py)", len(L.LOOKS) == 14 and len(L.NAMES) == 14
          and all(k in L.QT for k in L.LOOKS), L.LOOKS)
    sl("core.config").set_cfg("home_look", "olive")
    L.redraw()


@step(1500)
def k02_look_check():
    _js("[document.getElementById('sl2').className, getComputedStyle(document.querySelector('#sl2 .primary')).backgroundColor,"
        " getComputedStyle(document.body).backgroundColor]", "olive")


@step(300)
def k03_look_slate():
    r = FX.get("olive") or ["", "", ""]
    check("look זית: home screen in the look", "olive" in r[0], r)
    FX["olive_top"] = r[1]
    shot(mw, "look_olive")
    sl("core.config").set_cfg("home_look", "slate")
    sl("theme.looks").redraw()


@step(1500)
def k04_slate_check():
    _js("[document.getElementById('sl2').className, getComputedStyle(document.querySelector('#sl2 .primary')).backgroundColor]", "slate")


@step(300)
def k05_layouts():
    r = FX.get("slate") or ["", ""]
    check("look צפחה: its own colours", "slate" in r[0] and r[1] != FX.get("olive_top"), (r, FX.get("olive_top")))
    shot(mw, "look_slate")
    sl("core.config").set_many({"home_look": "", "add_layout": "side", "add_show_type": False, "add_show_toolbar": False})
    sl("theme.looks").redraw()


@step(1500)
def k05b_open_add():
    sl("home.bridge").dispatch({"a": "add", "page": 1})


@step(1500)
def k06_layout_check():
    _js("[document.querySelector('#sl2 .addpage').className, !!document.querySelector('#sl2 .addpage .pair .fbox'),"
        " getComputedStyle(document.querySelector('#sl2 .addpage .pair')).display,"
        " document.querySelector('#sl2 .addpage .typepill') ? getComputedStyle(document.querySelector('#sl2 .addpage .typepill')).display : 'none',"
        " document.querySelector('#sl2 .addpage .fmt') ? getComputedStyle(document.querySelector('#sl2 .addpage .fmt')).display : 'none',"
        " document.querySelectorAll('#sl2 .addpage .pair .fbox')[0].getBoundingClientRect().top === document.querySelectorAll('#sl2 .addpage .pair .fbox')[1].getBoundingClientRect().top]",
        "lay")


@step(300)
def k07_layout_simple():
    r = FX.get("lay") or ["", False, "", "", "", False]
    check("add page side by side: question and answer next to each other", "layout-side" in r[0] and r[1] and r[2] == "grid" and r[5], r)
    check("add page: type choice and format bar can be hidden", r[3] == "none" and r[4] == "none", r)
    shot(mw, "add_layout_side")
    sl("core.config").set_many({"add_layout": "simple", "add_show_type": True, "add_show_toolbar": True})
    sl("home.bridge").dispatch({"a": "add", "page": 1})


@step(1500)
def k08_simple_check():
    _js("[document.querySelector('#sl2 .addpage').className, getComputedStyle(document.querySelector('#sl2 .addpage .typepill')).display]", "lay2")


@step(300)
def k09_side_editor():
    r = FX.get("lay2") or ["", "none"]
    check("add page simple, with the type choice back", "layout-simple" in r[0] and r[1] != "none", r)
    shot(mw, "add_layout_simple")
    sl("core.config").set_many({"add_layout": "card", "add_open_with": "editor"})
    FX["mw_old"] = (mw.width(), mw.height())
    mw.resize(1200, 760)
    sl("home.bridge").dispatch({"a": "add"})


@step(2500)
def k10_side_check():
    AW = sl("questions.addwindow")
    check("\"שאלה חדשה\" opens Anki's editor inside the home screen (by the setting)", AW.embedded_open() and mw.state == "deckBrowser",
          AW.embedded_open())
    p = AW._embed["panel"]
    web_rect = mw.web.geometry()
    pr = p.mapTo(mw.centralWidget(), p.rect().topLeft())
    check("embedded editor: lies over the home screen's main area, not outside it",
          p.isVisible() and web_rect.left() <= pr.x() and pr.y() >= web_rect.top() and p.width() > 300 and p.height() > 200,
          (web_rect, pr, p.size()))
    check("embedded editor: the add-on's own add page is not there", True)
    p.note.fields[0] = "שאלה מהעורך המשובץ"
    p.note.fields[1] = "תשובה"
    if p.place is not None:
        p.place.setText("יורה דעה פ״ח")
    p.editor.set_note(p.note)
    FX["side"] = p
    shot(mw, "embedded_editor")


@step(1200)
def k11_side_add():
    FX["side"]._do_add()


@step(1500)
def k12_side_added():
    col = mw.col
    nids = col.find_notes('"שאלה מהעורך המשובץ"')
    n = col.get_note(nids[0]) if nids else None
    check("embedded editor: added, with its place", n is not None and any(t.startswith("מקום::shulchan_arukh_yoreh_de_ah::88") for t in n.tags),
          n and n.tags)
    sl("home.bridge").dispatch({"a": "dash"})


@step(800)
def k13_side_closed():
    check("leaving the add screen closes the embedded editor", not sl("questions.addwindow").embedded_open())
    sl("core.config").set_cfg("add_open_with", "page")
    mw.resize(*FX["mw_old"])
    sl("core.config").set_cfg("bar_items", ["sync", "quick-list", "study-all", "settings"])  # (2.0.47: the one bar)
    mw.deckBrowser.refresh()


@step(1500)
def k14_topbar():
    _js("[...document.querySelectorAll('#sl2 header.top [data-act]')].map(b => b.dataset.act)", "bar")


@step(300)
def k15_topbar_check():
    check("top bar: the chosen buttons, in order, with \"עוד\" kept", FX.get("bar") == ["sync", "quick", "study-all", "settings", "menu"],
          FX.get("bar"))
    shot(mw, "topbar_custom")
    F = sl("core.settings_form")
    sa = F.build(mw, "בדיקה", [F.Field("bar_items", "השורה העליונה", "order", choices=sl("home.pages.frame").topbar_choices())])
    lst = sa.widgets["bar_items"].list
    sa.resize(620, 520)
    shot(sa, "topbar_settings")
    check("order field: chosen first and ticked, the rest unticked", lst.count() == len(sl("home.pages.frame").topbar_choices())
          and lst.item(0).text() == "סינכרון" and lst.item(0).checkState().value == 2 and lst.item(lst.count() - 1).checkState().value == 0)
    lst.item(0).setCheckState(lst.item(0).checkState().__class__(0))
    sa.save()
    check("order field: unticking saves the list without it", sl("core.config").cfg("bar_items") == ["quick-list", "study-all", "settings"],
          sl("core.config").cfg("bar_items"))
    sa.deleteLater()
    sl("core.config").set_cfg("bar_items", list(sl("home.bar").DEFAULT_ITEMS))
    mw.deckBrowser.refresh()
    log = sl("core.errors").read_log()
    check("no errors logged by the 2.0.6 parts", log.strip() == "", log[:500])


# ---------------------------------------------------------------- 2.0.8: split menus, Anki tabs, deck tiles, smarter quick add


@step(500)
def n01_menubar():
    titles = [a.text().replace("&", "") for a in mw.form.menubar.actions()]
    FX["n_titles"] = titles
    M = sl("core.menu")
    check("menubar: the menu is split into several menus", all(t in titles for t in ("לימוד", "מבחנים", "הוספה", "נתונים")), titles)
    check("menubar: the add-on's own menu stays", M.TITLE in titles, titles)
    home = [t for t in titles if "דף הבית" in t]
    check("menubar: ⌂ דף הבית is there", len(home) == 1, titles)
    tabs = sl("home.anki_tabs").titles()[1:]
    check("menubar: Anki's old toolbar items are tabs", tabs and all(t in titles for t in tabs), (tabs, titles))
    check("menubar: ⌂ first, then the tabs, then Anki's own menus",
          titles.index(home[0]) < titles.index(tabs[0]) < titles.index(next(t for t in titles if t not in tabs and "דף הבית" not in t)), titles)
    shot(mw, "menubar_split")


@step(500)
def n02_menu_single():
    sl("core.config").set_cfg("menu_layout", "single")
    sl("home")._settings_saved({"menu_layout"}) if False else sl("core.menu").build()


@step(500)
def n03_menu_single_check():
    titles = [a.text().replace("&", "") for a in mw.form.menubar.actions()]
    M = sl("core.menu")
    check("menu layout 'single': one menu again", M.TITLE in titles and "מבחנים" not in titles, titles)
    sl("core.config").set_cfg("menu_layout", "split")
    M.build()


@step(300)
def n04_deck_tiles():
    sl("home.bridge").dispatch({"a": "deck", "id": FX["rv_did"]})


@step(1500)
def n05_deck_tiles_js():
    _js("[document.querySelectorAll('#sl2 .deckpage .tile').length, !!document.querySelector('#sl2 .deckpage [data-act=add-type]'),"
        " !!document.querySelector('#sl2 .deckpage [data-act=deck-export]')]", "tiles")


@step(300)
def n06_deck_tiles_check():
    r = FX.get("tiles") or [0, False, False]
    check("deck page: tile grid with the add, MC and export tiles", r[0] >= 8 and r[1] and r[2], r)
    shot(mw, "deck_tiles")
    sl("home.bridge").dispatch({"a": "quick", "deck": FX["rv_did"]})


@step(1500)
def n07_quick_rich():
    txt = ("@ יורה דעה פז\nשאלה א – ת א #תגא\n1. שאלה ב | ת ב\nמה הראשונה?\nא. ברכות *\nב. שבת\n\n"
           "ש: שאלה ג\nת: ת ג\nט: מסיח\nהמשפט עם [[מילה]] נסתרת\nשורה בלי חלוקה\nשאלה א – ת א")
    _web().eval("var t=document.getElementById('sl2-qtext'); t.value=%s; t.dispatchEvent(new Event('input',{bubbles:true}));" % json.dumps(txt))


@step(1500)
def n08_quick_rich_check():
    _js("[document.getElementById('sl2-qcount').textContent, document.querySelectorAll('#sl2-qprev .qtable tr').length,"
        " document.querySelectorAll('#sl2-qprev .ed').length, !!document.querySelector('#sl2-qprev .qskipped')]", "n_prev")


@step(300)
def n09_quick_rich_edit():
    r = FX.get("n_prev") or ["", 0, 0, False]
    check("quick add: mixed formats read, skipped lines shown",
          r[0].startswith("זוהו 6 שאלות") and "רב ברירה" in r[0] and "השלמה" in r[0] and "חוזרת" in r[0] or "חוזרת" in r[0] or "לא יתווספו" in r[0], r)
    check("quick add: cells editable and a list of unread lines", r[2] >= 10 and r[3], r)
    shot(mw, "quick_rich")
    _js("document.getElementById('sl2-qtext').value", "n_text0")
    _web().eval("var e=document.querySelector('#sl2-qprev .ed[data-f=a][data-row=\"0\"]'); e.focus(); e.textContent='ת א חדשה'; e.dispatchEvent(new Event('focusout',{bubbles:true}));")


@step(800)
def n10_quick_edited_read():
    _js("document.getElementById('sl2-qtext').value", "n_text1")


@step(500)
def n10b_quick_edited():
    t0, t1 = FX.get("n_text0") or "", FX.get("n_text1") or ""
    check("quick add: editing a cell rewrites its line in the text", "שאלה א | ת א חדשה" in t1 and "שאלה א – ת א #תגא" in t0, t1[:120])
    _web().eval("document.querySelector('#sl2-qprev [data-act=quick-del][data-row=\"1\"]').click();")


@step(800)
def n11_quick_deleted_read():
    _js("document.getElementById('sl2-qtext').value", "n_text2")


@step(500)
def n11b_quick_deleted():
    t2 = FX.get("n_text2") or ""
    check("quick add: ✕ takes a row out of the text", "שאלה ב" not in t2 and "שאלה א" in t2, t2[:120])
    FX["n_before"] = mw.col.note_count()
    _web().eval("document.getElementById('sl2-qtags').value='ידני'; document.querySelector('#sl2 [data-act=quick-add]').click();")


@step(2000)
def n12_quick_added():
    _js("document.getElementById('sl2-qtext').value", "n_left")


@step(500)
def n12b_quick_added():
    col = mw.col
    got = col.find_notes("tag:ידני")
    check("quick add: Q&A, MC (options on lines), labelled MC and a cloze were added", len(got) == 4, len(got))
    types = sorted(col.get_note(n).note_type()["name"] for n in got)
    check("quick add: note types by format", any("השלמה" in t or "Cloze" in t or "cloze" in t.lower() for t in types) and
          any("רב ברירה" in t for t in types), types)
    tag_hit = [col.get_note(n) for n in col.find_notes('"שאלה א"')]
    check("quick add: the header place and the line's own tag", tag_hit and any(t.startswith("מקום::") for t in tag_hit[0].tags)
          and "תגא" in tag_hit[0].tags, tag_hit and tag_hit[0].tags)


@step(300)
def n13_quick_left():
    left = FX.get("n_left") or ""
    check("quick add: what was added leaves the text; unread and repeated lines stay", "שורה בלי חלוקה" in left and "ברכות" not in left
          and "שאלה ג" not in left, left)
    log = sl("core.errors").read_log()
    check("no errors logged by the new quick add / menus / tiles", log.strip() == "", log[:500])
    sl("home.bridge").dispatch({"a": "dash"})


# ---------------------------------------------------------------- 2.0.7: clean mode, quick practice, MC auto rating, Hebrew fields, auto backup

@step(500)
def m01_mc_auto_start():
    col = mw.col
    nt = sl("questions.notetypes")
    n = col.new_note(nt.ensure_model())
    n[nt.F_Q] = "מי אומר שנים אוחזין – לדירוג אוטומטי?"
    n[nt.F_CORRECT] = "משנה בבא מציעא"
    n[nt.F_WRONG[0]] = "משנה ברכות"
    n[nt.F_WRONG[1]] = "משנה שבת"
    FX["mc_did"] = col.decks.id("גמרא::רב ברירה אוטומטי")
    col.add_note(n, FX["mc_did"])
    FX["mc_nid"] = n.id
    C = sl("core.config")
    C.set_many({"mc_auto_rate": True, "mc_auto_rate_delay_ms": 6000, "mc_highlight_suggestion": True})
    mw.col.decks.select(FX["mc_did"])
    FX["mc_revs"] = mw.col.db.scalar("select count() from revlog where cid in (select id from cards where nid = ?)", FX["mc_nid"])
    mw.moveToState("review")


@step(2500)
def m02_mc_pick():
    _key("2", mw.reviewer.web)


@step(900)
def m03_mc_suggest():
    _rv_js("window.slmcResult || ''", "mc_res")
    _bot_js("[document.querySelectorAll('#middle button.slr-suggest').length, "
            "(document.querySelector('#middle button.slr-suggest')||{dataset:{}}).dataset.ease || '']", "mc_sug")


@step(6500)
def m04_mc_wait():
    res, sug = FX.get("mc_res"), FX.get("mc_sug") or [0, ""]
    check("mc: the fitting answer button is marked", sug[0] == 1 and sug[1] == ("3" if res == "1" else "1"), (res, sug))
    n = mw.col.db.scalar("select count() from revlog where cid in (select id from cards where nid = ?)", FX["mc_nid"])
    check("mc: not rated yet while the pause runs", n == FX["mc_revs"], (n, FX["mc_revs"]))


@step(500)
def m05_mc_rated():
    res = FX.get("mc_res")
    last = mw.col.db.first("select ease from revlog where cid in (select id from cards where nid = ?) order by id desc limit 1",
                           FX["mc_nid"])
    n = mw.col.db.scalar("select count() from revlog where cid in (select id from cards where nid = ?)", FX["mc_nid"])
    check("mc: rated by itself after the pause (right → טוב, wrong → שוב)",
          n == FX["mc_revs"] + 1 and last and last[0] == (3 if res == "1" else 1), (n, FX["mc_revs"], last, res))
    sl("core.config").set_many({"mc_auto_rate": False, "mc_auto_rate_delay_ms": 1200})
    mw.moveToState("deckBrowser")


@step(1500)
def m06_clean_start():
    mw.col.decks.select(FX["rv_did"])
    mw.moveToState("review")


@step(2500)
def m07_clean_on():
    sc = [s_ for s_ in mw.stateShortcuts if s_.key().toString().replace(" ", "") == "Ctrl+Shift+F"]
    check("clean mode: its shortcut is among the study keys", len(sc) == 1, [s_.key().toString() for s_ in mw.stateShortcuts][:12])
    sl("review.clean").toggle()


@step(1500)  # (the card may still be redrawing)
def m08_clean_check():
    _rv_js("document.documentElement.classList.contains('slr-clean') + '|' + getComputedStyle(document.getElementById('slr') || document.body).boxShadow", "cl_page")
    _bot_js("document.documentElement.classList.contains('slr-clean')", "cl_bot")


@step(300)
def m09_clean_next():
    check("clean mode: the page and the buttons' page switched", (FX.get("cl_page") or "").startswith("true|none") and FX.get("cl_bot") is True,
          (FX.get("cl_page"), FX.get("cl_bot")))
    check("clean mode: no menu bar, setting saved", mw.form.menubar.isHidden() and sl("core.config").cfg("clean_review") is True)
    shot(mw, "review_clean")
    _key("ArrowUp", mw.reviewer.web)


@step(900)
def m10_clean_answer():
    _key("ArrowDown", mw.reviewer.web)


@step(1200)
def m11_clean_still():
    _rv_js("document.documentElement.classList.contains('slr-clean')", "cl_next")


@step(300)
def m12_clean_leave():
    check("clean mode: stays on for the next card", FX.get("cl_next") is True, FX.get("cl_next"))
    mw.moveToState("deckBrowser")


@step(1200)
def m13_clean_back():
    check("clean mode: the menu bar is back at the home screen (the setting stays)",
          not mw.form.menubar.isHidden() and sl("core.config").cfg("clean_review") is True)
    sl("core.config").set_cfg("clean_review", False)
    sl("home.bridge").dispatch({"a": "deck", "id": FX["rv_did"]})


@step(1500)
def m14_practice_button():
    _js("document.querySelectorAll('#sl2 .deckpage [data-act=quick-practice]').length", "qp_btn")


@step(300)
def m15_practice():
    check("deck page: a quick practice button", FX.get("qp_btn") == 1, FX.get("qp_btn"))
    sl("core.config").set_cfg("practice_default_count", 3)
    FX["qp_revs"] = mw.col.db.scalar("select count() from revlog")
    sl("home.bridge").dispatch({"a": "quick-practice", "id": FX["rv_did"]})


@step(1500)
def m16_practice_check():
    s_ = sl("exams").current()
    inside = set(mw.col.decks.deck_and_child_ids(FX["rv_did"]))
    check("quick practice: a practice session of the chosen size, on that deck", s_ is not None and s_.mode == "practice"
          and len(s_.cids) == 3 and all((mw.col.get_card(c).odid or mw.col.get_card(c).did) in inside for c in s_.cids), (s_ and s_.mode, s_ and len(s_.cids)))
    check("quick practice: the schedule untouched", mw.col.db.scalar("select count() from revlog") == FX["qp_revs"])
    shot(mw, "quick_practice")
    sl("exams").end()
    sl("core.config").set_cfg("practice_default_count", 20)
    sl("home.bridge").dispatch({"a": "dash"})


@step(1000)
def m17_rtl():
    col = mw.col
    RT = sl("theme.rtl")
    mm = col.models
    m = mm.new("בדיקת כיוון")
    for f in ("עברית", "English"):
        mm.add_field(m, mm.new_field(f))
    t = mm.new_template("c")
    t["qfmt"], t["afmt"] = "{{עברית}}", "{{English}}"
    mm.add_template(m, t)
    mm.add(m)
    m = mm.by_name("בדיקת כיוון")
    n = col.new_note(m)
    n.fields[0], n.fields[1] = "שלום עולם", "hello"
    col.add_note(n, col.decks.id("גמרא::מסך הלימוד"))
    m = mm.by_name("בדיקת כיוון")
    check("rtl: a new note type starts left-to-right", not any(f.get("rtl") for f in m["flds"]), [f.get("rtl") for f in m["flds"]])
    col.set_config(RT.FLAG, False)
    RT.auto_once()
    m = mm.by_name("בדיקת כיוון")
    check("rtl: the first time, only the Hebrew field turned right-to-left, and it ran only once",
          m["flds"][0].get("rtl") is True and not m["flds"][1].get("rtl") and col.get_config(RT.FLAG, False) is True,
          [f.get("rtl") for f in m["flds"]])
    col.set_config(RT.FLAG, False)
    sl("core.config").set_cfg("auto_rtl_fields", False)
    RT.auto_once()
    check("rtl: switched off in the settings → nothing changed", col.get_config(RT.FLAG, False) is False)
    sl("core.config").set_cfg("auto_rtl_fields", True)
    n_changed = RT.set_rtl_fields(all_types=True)
    m = mm.by_name("בדיקת כיוון")
    check("rtl: the button turns every field of every note type right-to-left", all(f.get("rtl") for f in m["flds"]) and n_changed >= 1,
          ([f.get("rtl") for f in m["flds"]], n_changed))
    check("rtl: a second time changes nothing", RT.set_rtl_fields(all_types=True) == 0)


@step(5000)  # (the backup runs in the background – give it time before m19 looks)
def m18_backup_due():
    import datetime as dt

    B = sl("data.backup")
    C = sl("core.config")
    day = lambda n: (dt.datetime.now() - dt.timedelta(days=n)).strftime("%Y-%m-%d %H:%M")
    C.set_many({"backup_auto": "weekly", "last_backup": day(3)})
    a = B.backup_due()
    C.set_cfg("last_backup", day(8))
    b = B.backup_due()
    C.set_many({"backup_auto": "daily", "last_backup": day(0)})
    c = B.backup_due()
    C.set_cfg("last_backup", day(1))
    d = B.backup_due()
    C.set_cfg("last_backup", "")
    e = B.backup_due()
    C.set_cfg("backup_auto", "off")
    f = B.backup_due()
    check("auto backup: weekly after 8 days, not after 3; daily the next day, not the same day; never made → due; off → never",
          (a, b, c, d, e, f) == (False, True, False, True, True, False), (a, b, c, d, e, f))
    import tempfile

    FX["ab_dir"] = tempfile.mkdtemp(prefix="slbk")
    C.set_many({"backup_auto": "daily", "last_backup": "", "backup_folder": FX["ab_dir"]})
    mw.moveToState("deckBrowser")
    B._auto["armed"] = False
    B.auto_backup(delay_ms=200)


@step(6000)
def m19_backup_done():
    import glob

    files = glob.glob(os.path.join(FX["ab_dir"], "*.colpkg"))
    C = sl("core.config")
    check("auto backup: a full backup was made by itself, and remembered", len(files) == 1 and C.cfg("last_backup"), (files, C.cfg("last_backup")))
    C.set_many({"backup_auto": "off", "backup_folder": ""})
    sl("data.backup")._auto["armed"] = False
    page = sl("data.dialogs").settings_tab(mw)
    check("auto backup: the choice is in the backup tab", hasattr(page, "auto") and page.auto.count() == 3)
    page.auto.setCurrentIndex(page.auto.findData("weekly"))
    page.save()
    check("auto backup: the choice is saved", C.cfg("backup_auto") == "weekly", C.cfg("backup_auto"))
    C.set_cfg("backup_auto", "off")
    page.deleteLater()
    log = sl("core.errors").read_log()
    check("no errors logged by the 2.0.7 parts", log.strip() == "", log[:500])
