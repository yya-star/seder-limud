"""The checks of stage 4: the home screen. (2.0.54: one file per stage – the order of the files is the order of the steps,
see __init__.py.)"""

from .common import *  # noqa: F401,F403


# ---------------------------------------------------------------- stage 4: the home screen (HTML)


@step(2500)
def w01_welcome():
    mw.moveToState("deckBrowser")
    QTimer.singleShot(1500, lambda: _js("[!!document.querySelector('#sl2 .welcome'), document.querySelectorAll('#sl2 .lookcard').length]",
                                        "welcome"))


@step(800)
def w02_welcome_check():
    r = FX.get("welcome") or [False, 0]
    if FX.get("upgrade"):
        check("coming from 1.x: no welcome page (the look stays)", r[0] is False, r)
        return
    check("first install: welcome page with every look", r[0] is True and r[1] == len(sl("theme.looks").LOOKS), r)  # (2.0.51: 13)
    _js("[document.querySelector('#sl2 .lookmini').offsetWidth, document.querySelector('#sl2 .lookcard').offsetWidth]", "lookw")
    shot(mw, "welcome")
    _web().eval("document.querySelector('#sl2 .lookcard[data-look=parchment]').click();")


@step(2500)
def w03_tour():
    if FX.get("upgrade"):
        return
    _js("[(document.getElementById('sl2-tour')||{}).innerText||'', !!document.querySelector('#sl2 .welcome')]", "tour1")


@step(500)
def w04_tour_check():
    if FX.get("upgrade"):
        return
    r = FX.get("tour1") or ["", True]
    w = FX.get("lookw") or [0, 1]
    check("welcome: the look previews fill their cards", w[0] > w[1] * 0.8, w)
    c = sl("core.config").cfg
    check("choosing a look sets every screen", c("home_look") == "parchment" and c("theme_preset") == "parchment", c("home_look"))
    check("after the choice: the tour starts", "לימוד יומי" in r[0] and r[1] is False, r[0][:80])
    shot(mw, "tour_1")
    _web().eval("document.querySelector('#sl2-tour [data-t=next]').click();")


@step(800)
def w05_tour_next():
    if FX.get("upgrade"):
        return
    _js("[SL2.tourStep(), (document.getElementById('sl2-tour')||{}).innerText||'']", "tour2")


@step(500)
def w06_tour_end():
    if FX.get("upgrade"):
        return
    r = FX.get("tour2") or [-1, ""]
    check("tour: next step", r[0] == 1 and "החפיסות והספרים" in r[1], r)
    shot(mw, "tour_2")
    _key0("Escape")


@step(800)
def w07_tour_gone():
    if FX.get("upgrade"):
        return
    _js("!!document.getElementById('sl2-tour')", "tour3")
    # back to the defaults the later checks expect (look by theme_preset)
    sl("core.config").set_many({"home_look": "", "theme_preset": "navy_gold", "color_mode": "auto"})
    sl("theme.looks").redraw()


@step(1500)
def w08_after():
    if not FX.get("upgrade"):
        check("tour: Esc ends it", FX.get("tour3") is False, FX.get("tour3"))
    check("welcome done is remembered", sl("home.state").get("welcome_done") is True)


@step(2500)
def s50_home_open():
    mw.moveToState("deckBrowser")
    QTimer.singleShot(1500, lambda: _js("[!!document.getElementById('sl2'), document.querySelectorAll('tr.deck').length,"
                                        " document.getElementById('sl2').innerText]", "home1"))


@step(800)
def s51_home_dashboard():
    r = FX.get("home1") or [False, -1, ""]
    put("home.dashboard_text", r[2][:600])
    check("home drawn inside Anki's deck list page", r[0] is True, r)
    check("Anki's own deck rows are not shown", r[1] == 0, r[1])
    # (2.0.12: "+ חפיסה" / "+ שאלה" sit in the decks' head; a sub-deck is made from a deck's ⋯ menu or page)
    for t in ("לימוד יומי", "שאלה חדשה", "חפיסה", "יעד יומי", "ממתינות להיום", "לוח הלימוד", "חפיסות"):
        check(f"overview shows: {t}", t in r[2], r[2][:200])
    check("home screen: Anki's bottom buttons left out", mw.deckBrowser.drawLinks == [])
    check("home screen: the bottom bar is never hidden (hiding it made the window jump)", mw.bottomWeb.isVisible())
    shot(mw, "home_dashboard")
    _web().eval("document.querySelector('#sl2 .row.deck [data-act=deck][data-id=\"%d\"]').click()" % FX["d1"])


@step(1500)
def s52_deck_page():
    _js(MAIN_TEXT, "deck_text")


@step(500)
def s53_deck_page_check():
    t = FX.get("deck_text") or ""
    put("home.deck_text", t[:400])
    check("clicking a deck (real click → pycmd) opens its page", "בבא מציעא" in t and "לימוד החפיסה" in t, t[:200])
    check("deck page: exam line from the schedule part", "מבחן" in t, t[:300])
    shot(mw, "home_deck")
    _cmd(a="card", id=FX["cids"][0], mode="view")


@step(1200)
def s54_card_view():
    _js(MAIN_TEXT, "card_text")


@step(500)
def s55_card_edit():
    t = FX.get("card_text") or ""
    # (2.0.12: by default a question opens ready to edit, so there's no view / edit switch – x12 checks it)
    check("question page: the question in view mode", "שאלה 1" in t and "חוזרת" in t, t[:200])
    shot(mw, "home_card")
    _cmd(a="card", id=FX["cids"][0], mode="edit")
    _when_ready("#sl2 .field.edit[data-i='1']",
                "f.innerHTML='יחלוקו – <b>נערך</b>'; f.dispatchEvent(new Event('input',{bubbles:true}));"
                # timers are throttled in an offscreen page: leave the field directly (saves at once)
                "f.dispatchEvent(new FocusEvent('focusout',{bubbles:true}));")


@step(2500)
def s56_card_saved():
    _js("[!!document.querySelector(\"#sl2 .field.edit[data-i='1']\"), (document.querySelector(\"#sl2 .field.edit[data-i='1']\")||{}).innerHTML, (document.getElementById('sl2-saved')||{}).textContent, document.getElementById('sl2-main').innerHTML.slice(0,300)]", "editdbg", lambda r: put("home.edit_debug", r))
    note = mw.col.get_card(FX["cids"][0]).note()
    check("editing in the page saves the field", "נערך" in note.fields[1], note.fields[1])
    shot(mw, "home_card_edit")
    _cmd(a="place", book="shulchan_arukh_orach_chayim", key="308")


@step(1200)
def s57_place_page():
    _js(MAIN_TEXT, "place_text")


@step(500)
def s58_place_check():
    t = FX.get("place_text") or ""
    check("place page", "סימן ש״ח" in t and "למד את המקום הזה" in t, t[:200])
    shot(mw, "home_place")
    _cmd(a="study-place", book="shulchan_arukh_orach_chayim", key="308")


@step(2500)
def s59_studied_place():
    col = mw.col
    did = col.decks.current()["id"]
    check("למד את המקום → a filtered deck of the place", col.decks.is_filtered(did)
          and col.decks.name(did).startswith("מקום – "), col.decks.name(did))
    sl("home").go_home()


@step(2500)
def s60_add_page():
    _cmd(a="add", book="shulchan_arukh_orach_chayim", key="308:3", deck=FX["d1"])


@step(500)
def s61_add_fill():
    shot(mw, "home_add")
    _when_ready("#sl2 [data-add='1']",
                "var a=document.querySelectorAll('#sl2 [data-add]'); a[0].innerHTML='שאלה חדשה מהכרטיס';"
                "a[1].innerHTML='תשובה'; document.querySelector('#sl2 [data-act=add-save]').click();")


@step(2500)
def s62_add_check():
    T = sl("places.tags")
    nids = mw.col.find_notes('"שאלה חדשה מהכרטיס"')
    tags_ = mw.col.get_note(nids[0]).tags if nids else []
    check("add as a card: the question was added", len(nids) == 1, nids)
    check("add at a place: with the place tag", ("shulchan_arukh_orach_chayim", "308:3") in T.places_of(tags_), tags_)
    _js("[document.getElementById('sl2-added').innerText, document.querySelector('#sl2 [data-add]').innerHTML]",
        "added")


@step(500)
def s63_add_after():
    r = FX.get("added") or ["", "x"]
    check("after adding: a confirmation and empty fields", "נוספה" in r[0] and r[1] == "", r)
    total = sl("home.data").due_totals(sl("home.data").due_tree())["total"]
    FX["due_total"] = total
    _cmd(a="study-all")


@step(2500)
def s64_study_all():
    col = mw.col
    did = col.decks.current()["id"]
    n = len(col.find_cards(f"did:{did}"))
    check("לימוד יומי: a filtered deck of everything due today", col.decks.name(did) == "לימוד יומי" and n > 0,
          (col.decks.name(did), n, FX.get("due_total")))
    put("home.study_all", [n, FX.get("due_total")])
    sl("home").go_home()


@step(2500)
def s65_books():
    _web().eval("document.querySelector('#sl2 [data-act=side][data-mode=books]').click()")


@step(1200)
def s66_open_book():
    _web().eval("document.querySelector('#sl2 [data-act=open-book][data-book=shulchan_arukh_orach_chayim]').click()")


@step(1200)
def s67_books_check():
    _js("[!document.getElementById('sl2-books').hidden, document.getElementById('sl2-books').textContent]", "books")


@step(500)
def s68_books_after():
    r = FX.get("books") or [False, ""]
    put("home.books_text", r[1][:400])
    check("books tree shown", r[0] is True, r)
    check("book opens with its places and questions", "סימן ש״ח" in r[1] and "שאלה חדשה מהכרטיס" in r[1], r[1][:300])
    shot(mw, "home_books")
    _cmd(a="studied")


@step(1200)
def s69_studied():
    _js(MAIN_TEXT, "studied")


@step(500)
def s70_studied_check():
    t = FX.get("studied") or ""
    check("מה למדתי page", "מה למדתי" in t and "נלמדו" in t, t[:200])
    _cmd(a="activity-view")


@step(1200)
def s71_heatmap():
    _js("document.querySelectorAll('#sl2 .heat i').length", "heat")


@step(500)
def s72_borsod():
    check("heatmap view", (FX.get("heat") or 0) > 150, FX.get("heat"))
    _cmd(a="activity-view")
    sl("core.config").set_cfg("theme_preset", "bor_sod")
    sl("home").go_home()


@step(2500)
def s73_borsod_check():
    _js("document.getElementById('sl2').className", "theme")


@step(500)
def s74_borsod_shot():
    check("בור סוד look", FX.get("theme") == "borsod", FX.get("theme"))
    shot(mw, "home_borsod")
    sl("core.config").set_cfg("theme_preset", "navy_gold")
    _cmd(a="card", id=FX["cids"][1])
    mw.deckBrowser.refresh()


@step(2500)
def s75_redraw_keeps_page():
    _js(MAIN_TEXT, "after_redraw")


@step(1500)  # a deck with nothing left opens Anki's "congrats" page – leaving it before it loads makes Anki alert
def s76_overview_link():
    t = FX.get("after_redraw") or ""
    check("Anki redrawing the page keeps the page you were on", "שאלה 2" in t, t[:150])
    mw.col.decks.select(FX["d1"])
    mw.moveToState("overview")


@step(1500)
def s77_back_home():
    check("bottom bar shown outside the home screen", mw.bottomWeb.isVisible())
    sl("home").go_home()


@step(1500)
def s78a_sidebar_questions():
    _cmd(a="side", mode="decks")
    sl("home").go_home()


@step(1200)
def s78b_sidebar_questions_check():
    _js("[document.getElementById('sl2-cards-%d').innerText, document.querySelectorAll('#sl2 .row.deck .mini[data-act=add]').length,"
        " (document.querySelector('#sl2 .fgroup')||{}).innerText||'', document.querySelector('#sl2 .fgroup .row.filt') ? 1 : 0,"
        " [...document.querySelectorAll('#sl2 > .body > .side > #sl2-decks > .node > .row.deck .name span')].map(x=>x.textContent)]"
        % FX["d1"], "side")


@step(500)
def s78c_sidebar_after():
    r = FX.get("side") or ["", 0, "", 0, []]
    put("home.side", [r[0][:200], r[1], r[2][:100], r[4]])
    check("questions themselves under their deck in the sidebar", "שאלה 1" in r[0], r[0][:120])
    check("a + (new question) beside every deck", r[1] >= 5, r[1])
    check("filtered decks grouped at the bottom", "חפיסות מסוננות" in r[2] and r[3] == 1, r[2][:80])
    check("filtered decks not among the study decks", not any(n.startswith(("לימוד יומי", "מקום –")) for n in r[4]), r[4])
    shot(mw, "home_side_questions")
    sl("core.config").set_cfg("home_look", "parchment")
    sl("home").go_home()


@step(2500)
def s78d_look():
    _js("document.getElementById('sl2').className", "look")


@step(500)
def s78e_look_check():
    check("look switch: קלף", FX.get("look") == "parchment", FX.get("look"))
    shot(mw, "home_parchment")
    sl("core.config").set_cfg("home_look", "dark")
    sl("home").go_home()


@step(2500)
def s78f_dark():
    shot(mw, "home_dark")
    sl("core.config").set_cfg("home_look", "")
    _cmd(a="add", book="shulchan_arukh_yoreh_de_ah", key="87:1", deck=FX["d1"])


@step(500)
def s78g_add_by_place():
    _when_ready("#sl2 [data-add='1']",
                "document.getElementById('sl2-bydeck').checked=true; var a=document.querySelectorAll('#sl2 [data-add]');"
                "a[0].innerHTML='שאלה בחפיסה לפי המקום'; document.querySelector('#sl2 [data-act=add-save]').click();")


@step(2500)
def s78h_add_by_place_check():
    col = mw.col
    nids = col.find_notes('"שאלה בחפיסה לפי המקום"')
    deck = col.decks.name(col.get_note(nids[0]).cards()[0].did) if nids else ""
    check("deck by place: made and used (with the hilchot)", deck == "שולחן ערוך::יורה דעה::הלכות בשר בחלב::סימן פ״ז", deck)
    check("deck by place remembered as the choice", sl("core.config").cfg("place_decks") is True)


@step(2000)
def s78i_classic_once():
    sl("home").set_classic_once()


@step(2500)
def s78j_classic_check():
    check("classic deck list once: Anki's bottom buttons are back", len(mw.deckBrowser.drawLinks) >= 2,
          mw.deckBrowser.drawLinks)
    sl("home").go_home()


@step(2000)
def s78_end_home():
    check("⌂ goes back to the home screen", mw.state == "deckBrowser")
    js = [x for x in JS_LOG if "home" in x or "sl2" in x.lower()]
    put("home.js_errors", JS_LOG[:10])
    check("no JavaScript errors on the home page", not js, js[:3])
    log = sl("core.errors").read_log()
    put("log.stage4", log)
    check("no errors logged by the home screen", log.strip() == "", log[:500])
