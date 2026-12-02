"""The checks of 2.0.33 – 2.0.39. (2.0.54: one file per stage – the order of the files is the order of the steps,
see __init__.py.)"""

from .common import *  # noqa: F401,F403


# ---------------------------------------------------------------- 2.0.33: the merge (2.0.32 + 29-Astra)


@step(1500)
def x33_a_arrow_and_studio():
    C = sl("core.config")
    st = sl("home.state")
    st.put("sidebar_hidden", False)
    fr = sl("home.pages.frame").frame("quiet", True, "decks", "")
    top = fr[fr.find('<header class="top">'):fr.find("</header>")]
    edge = fr[fr.find('class="side-resize"'):fr.find("<main")]
    check("sidebar: the arrow on its edge, not a button in the top bar", 'data-act="sidebar-switch"' in edge
          and "sidebar-switch" not in top and 'class="side-toggle"' in edge)
    C.set_cfg("start_view", "studio")
    page = sl("home.pages").dashboard()
    check("study center: resume and today's decks", "מרכז הלימוד" in page and ("studio-row" in page or "אין כרגע" in page))
    check("study center: doesn't put the bar on every screen by itself", sl("home.bar").toolbar_host() in ("anki", "empty"),
          sl("home.bar").toolbar_host())
    C.set_cfg("start_view", "original")
    sl("home").go_home()


@step(1500)
def x33_b_arrow_click():
    _web().eval("document.querySelector('#sl2 .side-toggle').click();")
    QTimer.singleShot(600, lambda: _js("[document.getElementById('sl2').classList.contains('side-hidden'),"
                                       " getComputedStyle(document.querySelector('#sl2 .side')).display]", "x33_hidden"))


@step(1500)
def x33_c_arrow_back():
    r = FX.get("x33_hidden") or [False, ""]
    check("sidebar arrow: closes the sidebar, remembered", r[0] is True and r[1] == "none"
          and sl("home.state").get("sidebar_hidden") is True, r)
    _web().eval("document.querySelector('#sl2 .side-toggle').click();")
    QTimer.singleShot(600, lambda: _js("document.getElementById('sl2').classList.contains('side-hidden')", "x33_shown"))


@step(1000)
def x33_d_palette():
    check("sidebar arrow: opens it again", FX.get("x33_shown") is False and sl("home.state").get("sidebar_hidden") is False)
    P = sl("theme.palette")
    C = sl("core.config")
    check("colours: only #RRGGBB in known places reach the CSS",
          P.valid({"bg": "#112233", "side": "red", "paper": "#12345", "x": "#000000"}) == {"bg": "#112233"})
    C.set_cfg("palette_overrides", {"quiet": {"bg": "#112233", "side": "url(x)"}})
    fr = sl("home.pages.frame").frame("quiet", True, "decks", "")
    check("colours: an own colour on the home screen, the text in contrast", 'data-palette="bg"' in fr
          and "--bg:#112233" in fr and "--ink-bg:#ffffff" in fr and "url(x)" not in fr)
    C.set_cfg("palette_overrides", {})
    check("colours: none – nothing added", "data-palette" not in sl("home.pages.frame").frame("quiet", True, "decks", ""))
    page = P.build(None)
    look = sl("theme.looks").look_class()
    check("colours page: builds with all the looks", page is not None)
    page.deleteLater()
    check("colours: every look has its four colours", all(set(("bg", "side", "paper", "accent")) <= set(P.base_colors()[k])
                                                         for k in sl("theme.looks").LOOKS), look)


@step(1500)
def x33_e_styles():
    C = sl("core.config")
    pages = sl("home.pages")
    frame = sl("home.pages.frame")
    res = {}
    for style in ("workspace", "dashboard", "library", "focus"):
        C.set_cfg("home_style", style)
        html = pages.dashboard()
        fr = frame.frame("quiet", True, "decks", html)
        res[style] = (f"style-{style}" in fr, len(html))
    check("home styles: the four draw, each its own class", all(v[0] and v[1] > 50 for v in res.values()), res)
    C.set_cfg("home_style", "default")
    # (2.0.34) the start screen is start_view's alone
    C.set_cfg("start_view", "library")
    check("start screen library: the decks as tiles", "shelves" in pages.dashboard())
    C.set_cfg("start_view", "focus")
    check("start screen focus: one main button", "focus-start" in pages.dashboard())
    check("a full overview is still reachable", "ממתינות להיום" in pages.dashboard(force_overview=True))
    C.set_cfg("home_style", "library")
    C.set_cfg("start_view", "original")
    check("the parts' look (home_style) doesn't pick the start screen", "shelves" not in pages.dashboard())
    C.set_cfg("home_style", "default")
    rv = sl("review")
    C.set_cfg("review_layout", "focus")
    card = mw.col.get_card(FX["cids"][0])
    html = rv._on_card("<b>שאלה</b>", card, "reviewQuestion")
    check("study screen layout: a class of its own on the card", "layout-focus" in html, html[:200])
    C.set_cfg("card_style", "scroll")
    check("study screen layout: not on the scroll card", "layout-focus" not in rv._on_card("x", card, "reviewQuestion"))
    C.set_many({"card_style": "page", "review_layout": "default"})


@step(1500)
def x33_f_strip():
    # (2.0.47) the fixed menu is now the one bar on every screen (home/bar.py) – tested in x47; here only the full add
    did = FX["d1"]
    sl("home.bridge").dispatch({"a": "full-add", "deck": did})
    FX["x33_did"] = did


@step(2500)
def x33_g_full_add():
    from aqt import dialogs

    win = (dialogs._dialogs.get("AddCards") or [None, None])[1]
    chooser = getattr(win, "deck_chooser", None)
    check("\"Anki's editor in a window\": Anki's add window, on the chosen deck", win is not None and
          (chooser is None or chooser.selected_deck_id == FX["x33_did"]),
          getattr(chooser, "selected_deck_id", None))
    if win is not None:
        win.close()


# ---------------------------------------------------------------- 2.0.34: the four layers, interface styles, design center


@step(2500)
def x34_a_center():
    I = sl("home.interface")
    C = sl("core.config")
    check("interface: the defaults are the 'מקורי' style", I.preset_of(I.current()) == "original", I.current())
    check("interface: each style is all the layers, and is read back", all(
        set(p) == set(I.LAYER_KEYS) and I.preset_of(p) == k for k, _n, _d, p in I.PRESETS))
    v = I.preset_values("library")
    v["bar_where"] = "all"
    check("interface: one layer changed – 'מותאם אישית'", I.preset_of(v) == "custom")
    before = C.cfg("home_style")
    with C.preview({"home_style": "workspace"}):
        inside = C.cfg("home_style")
    check("preview: cfg sees a choice only inside, nothing saved", inside == "workspace" and C.cfg("home_style") == before)
    DC = sl("home.design_center")
    html = DC.preview_html(I.preset_values("library"))
    check("design center: the preview is the real page, with the style's start screen and parts",
          "style-library" in html and "shelves" in html and "pointer-events" in html)
    page = DC.build(None)
    FX["x34_page"] = page
    page.select_style("focus")
    check("design center: choosing a style fills the layers", page.pending["start_view"] == "focus"
          and page.combos["home_style"].currentData() == "focus" and page.combos["review_layout"].currentData() == "focus")
    page.combos["bar_style"].setCurrentIndex(page.combos["bar_style"].findData("compact"))
    sel = page.styles.currentItem().data(Qt.ItemDataRole.UserRole) if page.styles.currentItem() else None
    check("design center: changing a layer shows 'מותאם אישית'", sel == "custom", sel)


@step(1500)
def x34_b_save():
    page = FX["x34_page"]
    C = sl("core.config")
    page.select_style("dashboard")
    page.save()
    check("design center: saved – the layers of the style", C.cfg("home_style") == "dashboard" and C.cfg("home_layout") == "rail"
          and C.cfg("review_layout") == "dashboard", {k: C.cfg(k) for k in sl("home.interface").LAYER_KEYS})
    d = sl("core.settings").open_settings("מראה › עיצוב")
    layers = set(sl("home.interface").LAYER_KEYS)
    twice = {name: sorted(set(getattr(w, "widgets", {})) & layers) for name, w in d.pages if name != "מראה › עיצוב"}
    check("settings: the layers in one place only (two tabs can't save the same setting)",
          not any(twice.values()) and d.tabs.tabText(d.tabs.currentIndex()) == "מראה › עיצוב", twice)
    d.reject()
    page.select_style("original")
    page.save()
    check("design center: back to 'מקורי'", sl("home.interface").preset_of(sl("home.interface").current()) == "original")
    page.deleteLater()
    # a branch of a big tree: the same as in the whole tree, without building the whole tree
    col = mw.col
    did = col.decks.id("ענף::אמצע::עלה")
    n = col.new_note(_model(col))
    n.fields[0] = "שאלה בענף"
    col.add_note(n, did)
    top = col.decks.id_for_name("ענף")
    D = sl("home.data")
    full = next(x for x in D.deck_tree()[0] if x["id"] == top)
    branch = D.deck_branch(top)
    strip = lambda x: {k: (v if k != "children" else [strip(c) for c in v]) for k, v in x.items() if k not in ("collapsed",)}
    check("deck tree: a branch alone equals that branch in the whole tree", strip(full) == strip(branch),
          (strip(full), strip(branch)) if strip(full) != strip(branch) else "")
    html = sl("home.pages.sidebar").deck_tree_html(branch=top)
    check("deck tree: a branch's HTML has its decks", "אמצע" in html and "עלה" in html)


# ---------------------------------------------------------------- 2.0.35: Workspace (deck table, desk search, Ctrl+K) and Library


@step(2000)
def x35_a_table():
    C = sl("core.config")
    L = sl("home.pages.layouts")
    I = sl("home.interface")
    check("Workspace style: starts on the deck table", I.preset_values("workspace")["start_view"] == "table")
    html = L.deck_table()
    check("deck table: every deck, the numbers, sortable columns, quick actions",
          'class="deck-table"' in html and 'data-sort="review"' in html and 'data-act="study-deck"' in html
          and html.count("<tr data-id=") >= 3, html[:200])
    C.set_cfg("start_view", "table")
    sl("home").go_home_dash()  # (the start screen – go_home shows the last page)


@step(2500)
def x35_b_sort():
    # (wait for the table: the start screen may still be drawing)
    _when_ready("#sl2 .deck-table .sortby[data-sort=total]", "f.click();")
    QTimer.singleShot(1800, lambda: _js("(function(){var r=[...document.querySelectorAll('#sl2 .deck-table tbody tr')];"
                                       "return [r.map(x=>+x.dataset.total).slice(0,4), document.querySelector('#sl2 .deck-table').classList.contains('flat')];})()",
                                       "x35_sorted"))


@step(800)
def x35_c_filter():
    r = FX.get("x35_sorted") or [[], False]
    t = r[0]
    check("deck table: sorted by a column (largest first), flat", r[1] is True and t == sorted(t, reverse=True), r)
    _web().eval("var f=document.getElementById('sl2-tfilter'); f.value='גמרא'; f.dispatchEvent(new Event('input',{bubbles:true}));")
    QTimer.singleShot(300, lambda: _js("[...document.querySelectorAll('#sl2 .deck-table tbody tr')].filter(r=>!r.hidden)"
                                       ".map(r=>r.dataset.name)", "x35_filtered"))


@step(800)
def x35_d_palette():
    names = FX.get("x35_filtered") or []
    check("deck table: filter by name", bool(names) and all("גמרא" in n for n in names), names[:5])
    _web().eval("document.dispatchEvent(new KeyboardEvent('keydown',{key:'k',code:'KeyK',ctrlKey:true,bubbles:true}));")


@step(1200)
def x35_e_palette_go():
    _js("(function(){var p=document.getElementById('sl2-palette'); if(!p) return [false,0];"
        "var i=p.querySelector('input'); i.value='גמרא'; i.dispatchEvent(new Event('input',{bubbles:true}));"
        "return [true, p.querySelectorAll('li:not(.none)').length, document.activeElement===i];})()", "x35_pal")
    QTimer.singleShot(300, lambda: _web().eval(
        "var i=document.querySelector('#sl2-palette input'); if(i) i.dispatchEvent(new KeyboardEvent('keydown',{key:'Enter',bubbles:true}));"))


@step(1500)
def x35_f_after():
    r = FX.get("x35_pal") or [False, 0, False]
    check("Ctrl+K: the window opens, finds decks as one types, the typing goes into it", r[0] is True and r[1] >= 1 and r[2] is True, r)
    v = sl("home.state").get("view") or {}
    check("Ctrl+K: Enter opens what was found (a deck page)", v.get("a") == "deck", v)
    sl("core.config").set_cfg("command_palette", False)
    calls = []
    nav = sl("home.cmds.navigate")
    keep = nav.run
    nav.run = lambda js: calls.append(js)
    try:
        sl("home.bridge").dispatch({"a": "palette"})
    finally:
        nav.run = keep
    sl("core.config").set_cfg("command_palette", True)
    check("Ctrl+K: off in the settings – nothing opens", not any("palette" in c for c in calls), calls[:1])
    # the desk: search in the deck's questions
    C = sl("core.config")
    C.set_cfg("deck_view", "desk")
    did = FX["d1"]
    L = sl("home.pages.layouts")
    allq = L.deck_workspace(did, "desk")
    some = L.deck_workspace(did, "desk", 0, "זה לא נמצא בשום שאלה")
    check("desk: search in the deck's questions", "workspace-pick" in allq and "לא נמצאו שאלות" in some)
    page = sl("home.pages").deck_page(did)
    check("desk: a search box and 'שאלה חדשה' above the list", 'id="sl2-wsearch"' in page and 'data-act="add"' in page)
    C.set_many({"deck_view": "original", "start_view": "library"})
    sl("home.state").put("pinned_decks", [did])
    sl("home.state").put("recent_decks", [did])
    sl("home").go_home_dash()


@step(1500)
def x35_g_library():
    L = sl("home.pages.layouts")
    html = L.library()
    check("library: continue, favourites, all the decks; ★ on the tiles", "המשך ללמוד" in html and "מועדפים" in html
          and "כל החפיסות" in html and 'data-act="lib-pin"' in html and 'class="shelf-star on"' in html)
    check("library: a tile is not a button inside a button", "<button class=\"tile" not in html)
    res = L.library_results("גמרא")
    check("library: the search finds decks at every level", "shelf-open" in res, res[:120])
    if sl("core.features").is_active("places"):
        books = L.library(0, "books")
        check("library: the books shelf", 'data-tab="books"' in books and ("ספרים" in books))
    did = FX["d1"]
    sl("home.bridge").dispatch({"a": "lib-pin", "id": did})
    check("library: ★ takes a deck out of the favourites", did not in (sl("home.state").get("pinned_decks") or []))
    D = sl("home.data")
    a = D.last_review_by_deck()
    b = D.last_review_by_deck()
    check("last studied: kept until a new review (same answer, no second scan)", a == b and D._last_review["key"] is not None)
    _web().eval("var s=document.getElementById('sl2-lsearch'); if(s){s.value='גמ'; s.dispatchEvent(new Event('input',{bubbles:true}));}")


@step(1200)
def x35_h_search_ui():
    _js("[document.getElementById('sl2-library').classList.contains('searching'), !document.getElementById('sl2-lresults').hidden,"
        " document.querySelectorAll('#sl2-lresults .shelf').length]", "x35_ls")


@step(500)
def x35_i_done():
    r = FX.get("x35_ls") or [False, False, 0]
    check("library search: the results instead of the shelves while typing", r[0] is True and r[1] is True and r[2] >= 1, r)
    sl("core.config").set_cfg("start_view", "original")
    sl("home").go_home()


# ---------------------------------------------------------------- 2.0.36: Dashboard and Focus; the code moves


@step(1500)
def x36_a_dashboard():
    C = sl("core.config")
    D = sl("home.data")
    G = sl("home.pages.designs")
    I = sl("home.interface")
    check("Dashboard style: starts on the dashboard", I.preset_values("dashboard")["start_view"] == "dashboard")
    f = D.forecast_days(14)
    a = D.answers_by_day(30)
    check("dashboard data: 14 days of forecast, 30 days of answers (today last)", len(f) == 14 and len(a) == 30
          and a[-1] == D.answers_today()[0], (f[:3], a[-3:]))
    check("dashboard data: retention needs enough answers; time per answer has a default",
          D.retention() in (None,) or 0 <= D.retention() <= 100, D.seconds_per_answer())
    html = G.dashboard_home()
    check("dashboard: the numbers, two charts, today's decks, the main button",
          html.count('class="kpi') >= 5 and html.count('class="dchart"') == 2 and "חפיסות היום" in html
          and 'data-act="study-all"' in html and "<svg" in html, html[:200])
    svg = G._bars([3, 0, 5], "בדיקה", goal=4)
    check("charts: a bar per value, a goal line, the number on hover", svg.count("<rect") == 2 and 'class="goal"' in svg
          and "<title>5" in svg)
    C.set_cfg("start_view", "dashboard")
    check("start screen dashboard", "dboard" in sl("home.pages").dashboard())


@step(1500)
def x36_b_focus():
    C = sl("core.config")
    G = sl("home.pages.designs")
    html = G.focus_home()
    check("focus: one main button, how long it takes / where to start, the goal",
          html.count("focus-start") == 1 and "focus-progress" in html and "ממתינות היום" in html)
    C.set_many({"home_style": "focus", "start_view": "focus"})
    fr = sl("home.pages.frame").frame("quiet", True, "decks", G.focus_home())
    top = fr[fr.find('<header class="top">'):fr.find("</header>")]
    check("focus: a quiet top row – every button still there, behind '⋯ כל הפעולות'",
          'data-act="focus-more"' in top and 'id="sl2-focus-tools"' in top and " hidden>" in top and 'data-act="study-all"' in top)
    sl("home").go_home_dash()


@step(1500)
def x36_c_focus_ui():
    _js("[document.activeElement && document.activeElement.classList.contains('focus-start'),"
        " (function(){var b=document.querySelector('#sl2 .focus-more'); if(!b) return null; b.click();"
        " return !document.getElementById('sl2-focus-tools').hidden;})()]", "x36_focus")


@step(600)
def x36_d_moves():
    r = FX.get("x36_focus") or [False, None]
    check("focus: the main button has the keyboard (Enter starts); '⋯ כל הפעולות' opens the buttons", r == [True, True], r)
    sl("core.config").set_many({"home_style": "default", "start_view": "original"})
    import inspect

    check("code: the remembered state is one module (core.state), the old name answers", sl("home.state").get is sl("core.state").get)
    check("code: home.actions still answers for the moved save functions",
          sl("home.actions").deck_for_place is sl("questions.saving").deck_for_place)
    src = "".join(inspect.getsource(sl(m)) for m in ("questions.addwindow", "questions.quickwin", "questions.saving"))
    check("code: the questions part doesn't import the home part", "from ..home" not in src)
    sl("home").go_home_dash()


# ---------------------------------------------------------------- 2.0.37: the profile's life (Synapse's ideas)


@step(800)
def x37_a_later():
    F = sl("core.features")
    Q = sl("core.qt")
    FX["x37_ran"] = []
    Q.later(100, lambda: FX["x37_ran"].append("same profile"), "test")
    Q.later(150, lambda: FX["x37_ran"].append("old profile"), "test")
    gen = F.generation()
    F._generation[0] += 1  # as if the profile closed in between (without closing it)
    FX["x37_gen"] = gen
    Q.later(50, lambda: FX["x37_ran"].append("new profile"), "test")


@step(600)
def x37_b_check():
    F = sl("core.features")
    ran = FX.get("x37_ran")
    check("later(): what a closed profile set doesn't run; the new one's does", ran == ["new profile"], ran)
    B = sl("data.backup")
    B._auto["armed"] = True
    data = F.get("data")
    if data and data.active:
        data.on_close()
        check("closing: the backup part re-arms for the next profile", B._auto["armed"] is False)
    check("closing: each part has its own clean-up step", any(f.on_close for f in F.FEATURES))
    src = open(sl("review.mc").__file__, encoding="utf-8").read() + open(sl("data.backup").__file__, encoding="utf-8").read()
    check("delayed actions go through later() (multiple-choice auto rate, backups)", "QTimer.singleShot" not in src)
    U = sl("core.ui")
    C = sl("core.config")
    m = U.menu(mw, "בדיקה")
    check("menus (2.0.37): the add-on's menus are rounded, in the look's colours", "border-radius" in m.styleSheet()
          and m.layoutDirection() == Qt.LayoutDirection.RightToLeft, m.styleSheet()[:80])
    C.set_cfg("menus_style", False)
    check("menus: off – Anki's own menus", U.menu(mw).styleSheet() == "")
    C.set_cfg("menus_style", True)
    css = open(os.path.join(os.path.dirname(sl("home").__file__), "web", "designs.css"), encoding="utf-8").read()
    check("styles on the inner screens: deck page, adding, exams for each style",
          all(f".style-{s} " in css and ".addpage" in css and ".exsum" in css for s in ("workspace", "dashboard", "library", "focus")))


# ---------------------------------------------------------------- 2.0.38: Anki's own windows in the look


@step(2500)
def x38_a_browser():
    from aqt import dialogs

    A = sl("theme.ankiwindows")
    was_open = (dialogs._dialogs.get("Browser") or [None, None])[1] is not None
    b = dialogs.open("Browser", mw)
    FX["x38_b"] = b
    sheet = b.styleSheet()
    check("Anki's browser in the look: rounded fields, the selection and the table header in the look's colours",
          A.START in sheet and "selection-background-color" in sheet and "QHeaderView::section" in sheet, was_open)
    check("Anki's browser: the rows keep Anki's own colours (flags, suspended) – no row background set",
          "QTableView::item" not in sheet and "alternate-background-color" not in sheet)
    b.setStyleSheet("QLabel#other { color: red; }\n" + b.styleSheet())
    A.apply(b)
    check("Anki's browser: another add-on's style on it stays, ours once", "QLabel#other" in b.styleSheet()
          and b.styleSheet().count(A.START) == 1)
    C = sl("core.config")
    C.set_cfg("anki_windows_style", False)
    A.restyle()
    check("the setting off: our style taken off the open windows (the others' stays)",
          A.START not in b.styleSheet() and "QLabel#other" in b.styleSheet())
    C.set_cfg("anki_windows_style", True)
    sl("core.events").emit("look_changed")
    check("a change of look reaches the open windows", A.START in b.styleSheet())
    b.move(-6000, -6000)
    A.keep_on_screen(b)
    area = sl("core.ui").available_screen(b)
    g = b.frameGeometry()
    check("a window outside the screen comes back onto it", area.contains(g.topLeft()), (g, area))
    mw.onAddCard()


@step(2000)
def x38_b_add():
    from aqt import dialogs

    A = sl("theme.ankiwindows")
    win = (dialogs._dialogs.get("AddCards") or [None, None])[1]
    check("Anki's add window in the look", win is not None and A.START in win.styleSheet())
    if win is not None:
        win.close()
    b = FX.get("x38_b")
    if b is not None:
        b.close()


# ---------------------------------------------------------------- 2.0.39: the sidebar's toggle, quick add at full height


@step(1500)
def x39_a_toggle():
    C = sl("core.config")
    F = sl("home.pages.frame")
    fr = F.frame("quiet", True, "decks", "")
    check("sidebar toggle: the quiet corner by default", 'data-sidetoggle="corner"' in fr and 'class="side-toggle"' in fr)
    C.set_cfg("side_toggle", "bar")
    fr = F.frame("quiet", True, "decks", "")
    top = fr[fr.find('<header class="top">'):fr.find("</header>")]
    check("sidebar toggle 'bar': a small button at the start of the top row", 'class="side-toggle-bar icon"' in top
          and 'data-sidetoggle="bar"' in fr)
    C.set_cfg("side_toggle", "edge")
    check("sidebar toggle 'edge'", 'data-sidetoggle="edge"' in F.frame("quiet", True, "decks", ""))
    C.set_cfg("side_toggle", "bar")
    sl("home").go_home()


@step(1500)
def x39_b_bar_click():
    _when_ready("#sl2 .side-toggle-bar", "f.click();")
    QTimer.singleShot(900, lambda: _js("[document.getElementById('sl2').classList.contains('side-hidden'),"
                                       " document.querySelector('#sl2 .side-toggle-bar').getAttribute('aria-expanded')]", "x39_bar"))


@step(1200)
def x39_c_quick():
    r = FX.get("x39_bar") or [False, ""]
    check("sidebar toggle 'bar': it closes the sidebar, and says so", r == [True, "false"], r)
    _web().eval("var b=document.querySelector('#sl2 .side-toggle-bar'); if(b) b.click();")
    sl("core.config").set_cfg("side_toggle", "corner")
    Q = sl("questions.quickwin")
    w = Q.open_quick()
    FX["x39_w"] = w
    from aqt.qt import Qt as _Qt

    check("quick add: minimise / maximise buttons", bool(w.windowFlags() & _Qt.WindowType.WindowMaximizeButtonHint))


@step(800)
def x39_d_height():
    w = FX["x39_w"]
    area = sl("core.ui").available_screen(w)
    check("quick add (full height): the screen's whole height, only the width changes",
          w.minimumHeight() == w.maximumHeight() and w.frameGeometry().height() >= area.height() - 4,
          (w.minimumHeight(), w.maximumHeight(), w.frameGeometry(), area))
    sl("questions.quickwin").close()
    sl("home").go_home()
