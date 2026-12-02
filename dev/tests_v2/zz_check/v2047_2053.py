"""The checks of 2.0.47 – 2.0.53: the one bar, the look, the colours. (2.0.54: one file per stage – the order of the files is the order of the steps,
see __init__.py.)"""

from .common import *  # noqa: F401,F403


# ---------------------------------------------------------------- 2.0.47: the one bar


@step(1500)
def x47_a_model():
    C = sl("core.config")
    B = sl("home.bar")
    m = C.migrate_dict({"config_version": 6, "topbar_buttons": ["study-all", "quick", "search", "browse", "menu"],
                        "command_strip": "compact"})
    check("upgrade: the top row's order becomes the bar (search -> gap, browse -> Anki's, menu -> always last)",
          m.get("bar_items") == ["study-all", "quick-list", "spacer", "anki-browse"], m.get("bar_items"))
    check("upgrade: who had the fixed menu gets the bar on every screen, compact; nothing old removed",
          m.get("bar_where") == "all" and m.get("bar_style") == "compact" and m.get("command_strip") == "compact", m)
    m2 = C.migrate_dict({"config_version": 6, "personal_bar_actions": ["home", "add-question", "browse", "separator"],
                         "personal_bar_fixed": True})
    check("upgrade from 2.0.44-45: personal_bar_actions", m2.get("bar_items") == ["dash", "add", "anki-browse", "separator"]
          and m2.get("bar_where") == "all", m2)
    check("upgrade: a new install keeps the defaults", "bar_items" not in C.migrate_dict({}))
    check("old fixed menu's order, for the editor", C.migrate_strip_order(["home", "add", "stats", "quick"]) ==
          ["dash", "anki-add", "anki-stats", "quick-window"])
    C.set_cfg("bar_items", ["study-all", "add", "separator", "group:g1", "spacer", "sync"])
    C.set_cfg("bar_groups", {"g1": {"title": "הוספה", "items": ["add-mc", "quick-window"]}})
    C.set_cfg("bar_style", "compact")
    h = B.buttons_html(7)
    check("bar: a group, a separator, a gap, and the more button at the end", 'data-act="bar-group" data-id="g1"' in h
          and "bar-sep" in h and 'class="grow"' in h and 'data-bar="more"' in h[h.rfind("<button"):], h[-300:])
    fr = sl("home.pages.frame").frame("quiet", True, "decks", "")
    head = fr[fr.find('<div id="sl2" class="'):fr.find('" dir="rtl"')]
    check("bar: its own look on the header (a data attribute, not a class on #sl2)", 'data-bar-style="compact"' in fr
          and "compact" not in head, head)
    C.set_cfg("home_layout", "rail")
    check("bar at the side: icons only", B.display() == "icons"
          and 'data-bar-display="icons"' in sl("home.pages.frame").frame("quiet", True, "decks", ""))
    C.set_cfg("home_layout", "original")
    C.set_cfg("bar_where", "all")
    C.set_cfg("hide_anki_toolbar", True)
    check("bar everywhere: in Anki's toolbar, not again in the page", B.toolbar_host() == "ours"
          and '<header class="top"' not in sl("home.pages.frame").frame("quiet", True, "decks", ""))
    sl("home.toolbar").apply()


@step(2500)
def x47_b_toolbar():
    mw.toolbar.web.evalWithCallback(
        "[!!document.querySelector('#sl2[data-host=bar] header.top'),"
        " [...document.querySelectorAll('#sl2[data-host=bar] [data-bar]')].map(b => b.dataset.bar),"
        " document.querySelector('#sl2[data-host=bar] header.top').getAttribute('data-bar-style'),"
        " !!document.getElementById('sl2-total')]", lambda r: FX.__setitem__("x47_tb", r))
    mw.moveToState("overview")


@step(1500)
def x47_c_toolbar_check():
    r = FX.get("x47_tb") or [False, [], None, False]
    check("bar everywhere: drawn inside Anki's top toolbar, compact, with the day's number",
          r[0] and r[1][:2] == ["study-all", "add"] and r[1][-1] == "more" and r[2] == "compact" and r[3], r)
    shot(mw, "bar_everywhere_overview")
    mw.toolbar.web.evalWithCallback("SL2BAR.count(42); document.getElementById('sl2-total').textContent",
                                    lambda x: FX.__setitem__("x47_count", x))
    sl("home.bar").run_cmd({"a": "add"})  # a page of the home screen, from another screen: goes home first


@step(2500)
def x47_d_editor():
    check("bar: the number changes without a redraw", FX.get("x47_count") in ("42 ממתינות", "42"), FX.get("x47_count"))
    check("bar: a home page's command from another screen opens it at home", mw.state == "deckBrowser", mw.state)
    C = sl("core.config")
    E = sl("home.bar_editor")
    sa = E.build(mw)
    page = sa.page
    FX["x47_sa"] = sa
    keys = [page.list.item(i).data(Qt.ItemDataRole.UserRole) for i in range(page.list.count())
            if page.list.item(i).checkState() == Qt.CheckState.Checked]  # (2.0.52: the ticked rows)
    check("editor: the bar's items, with the group", keys == C.cfg("bar_items"), keys)
    page.anki_combos["anki-stats"].setCurrentIndex(page.anki_combos["anki-stats"].findData("bar"))
    keys = [page.list.item(i).data(Qt.ItemDataRole.UserRole) for i in range(page.list.count())
            if page.list.item(i).checkState() == Qt.CheckState.Checked]
    check("editor: an Anki button 'in our bar' joins the list and leaves the menu bar", "anki-stats" in keys
          and "anki-stats" not in page.pending()["anki_tabs"], page.pending()["anki_tabs"])
    page.combos["bar_style"].setCurrentIndex(page.combos["bar_style"].findData("original"))
    sa.resize(760, 900)
    shot(sa, "bar_editor")
    html = E.preview_html(page.pending())
    check("editor: the preview is the real bar", 'data-bar="study-all"' in html and 'data-bar-style="original"' in html)
    sa.save()
    check("editor: saved - only what changed", C.cfg("bar_style") == "original" and "anki-stats" in C.cfg("bar_items")
          and "anki-stats" not in C.cfg("anki_tabs"), (C.cfg("bar_style"), C.cfg("anki_tabs")))
    check("editor: Anki's menu in the menu bar follows", "סטטיסטיקה" not in sl("home.anki_tabs").menu_titles(),
          sl("home.anki_tabs").menu_titles())


@step(1500)
def x47_e_back():
    C = sl("core.config")
    FX["x47_sa"].deleteLater()
    C.set_cfg("hide_anki_toolbar", False)
    check("bar everywhere with Anki's toolbar: both, ours under Anki's", sl("home.bar").toolbar_host() == "both")
    C.set_many({"bar_where": "home", "hide_anki_toolbar": True, "bar_style": "home", "bar_groups": {},
                "bar_items": list(sl("home.bar").DEFAULT_ITEMS), "anki_tabs": list(sl("home.anki_tabs").ALL)})
    sl("home.anki_tabs").build()
    check("bar back home: Anki's toolbar empty (as before), the bar in the page", sl("home.bar").toolbar_host() == "empty"
          and '<header class="top">' in sl("home.pages.frame").frame("quiet", True, "decks", ""))
    log = sl("core.errors").read_log()
    check("no errors logged by the one bar", "bar" not in log.lower() and "toolbar" not in log.lower(), log[-500:])
    sl("home").go_home()


@step(1200)
def x47_f1_settings_fit():
    # (2.0.47) the settings window: not wider than its pages need, and inside the screen on every side
    FX["x47_fit"] = []
    _fit_open((853, 480))


@step(1200)
def x47_f2_settings_fit():
    _fit_open((1092, 614))


@step(1200)
def x47_f3_settings_fit():
    _fit_open((1920, 1040))


@step(800)
def x47_g_settings_fit_check():
    for size, d in FX.get("x47_fit") or []:
        g = d.frameGeometry()
        inside = g.left() >= 0 and g.top() >= 0 and g.right() <= size[0] and g.bottom() <= size[1]
        check(f"settings window on a {size[0]}x{size[1]} screen: inside it on every side", inside,
              (g.x(), g.y(), g.width(), g.height()))
        if size[0] >= 1900:
            check("settings window on a big screen: not wider than its pages need", d.width() <= 960, d.width())
            shot(d, "settings_fit_big")
        if size[0] < 900:
            shot(d, "settings_fit_small")
        d.close()
    os.environ.pop("SL_SCREEN", None)


# ---------------------------------------------------------------- 2.0.48: the look in tabs, the light / dark choice kept


@step(1200)
def x48_a_tabs():
    C = sl("core.config")
    d = sl("core.settings").open_settings("מראה › מסך הלימוד")
    look = d.tabs.currentWidget()
    check("look of the study screen: its own tab, with the card and the answer buttons",
          d.tabs.tabText(d.tabs.currentIndex()) == "מראה › מסך הלימוד" and "review_style" in look.boxes
          and "card_style" in look.combos and "arrow_rating" not in look.boxes, list(look.boxes))
    do = dict(d.pages)["לימוד"]
    check("'לימוד': what the screen does, not its look", "arrow_rating" in do.boxes and "review_style" not in do.boxes)
    check("the old tab name 'מראה' opens 'מראה › כללי'",
          sl("core.settings").open_settings("מראה").tabs.currentWidget() is not None)
    look.combos["card_align"].setCurrentIndex(look.combos["card_align"].findData("right"))
    before = C.cfg("arrow_rating")
    look.save()
    check("look tab: saves only its own settings", C.cfg("card_align") == "right" and C.cfg("arrow_rating") == before)
    C.set_cfg("card_align", "center")
    gen = dict(d.pages)["מראה › כללי"]
    check("grade buttons of exams and practice: a choice in 'מראה › כללי'", "answer_button_style" in gen.widgets)
    for w in QApplication.topLevelWidgets():
        if isinstance(w, QDialog) and w.windowTitle().startswith("הגדרות"):
            w.reject()


@step(1200)
def x48_b_light_dark():
    C = sl("core.config")
    L = sl("theme.looks")
    keep = (C.cfg("home_look"), C.cfg("color_mode"))
    C.set_cfg("color_mode", "light")
    L.apply_look("olive")
    check("choosing a look keeps 'always light'", C.cfg("color_mode") == "light" and C.cfg("home_look") == "olive")
    L.apply_look("dark")
    check("the dark look turns it dark", C.cfg("color_mode") == "dark")
    L.apply_look("quiet")
    check("leaving the dark look undoes only that", C.cfg("color_mode") == "auto", C.cfg("color_mode"))
    m = C.migrate_dict({"config_version": 7, "density": "compact"})
    check("upgrade: density 'compact' -> the windows' style 'compact', the old key kept",
          m.get("ui_style") == "compact" and m.get("density") == "compact", m)
    check("upgrade: a chosen windows' style is not changed",
          C.migrate_dict({"config_version": 7, "density": "compact", "ui_style": "book"}).get("ui_style") == "book")
    L.apply_look(keep[0] or "quiet")
    C.set_cfg("color_mode", keep[1])
    log = sl("core.errors").read_log()
    check("no errors logged by 2.0.48", "settings" not in log.lower() and "look" not in log.lower(), log[-400:])
    sl("home").go_home()


# ---------------------------------------------------------------- 2.0.49: Anki's menus in a button of the bar


@step(1500)
def x49_a_menus_on():
    C = sl("core.config")
    A = sl("home.anki_menus")
    bar = mw.form.menubar
    check("Anki's menus: off by default, the menu bar as usual", not C.cfg("bar_anki_menus") and not A.squeezed()
          and bar.maximumHeight() > 1000)
    FX["x49_titles"] = [a.text() for a in bar.actions() if not a.isSeparator() and a.isVisible()]
    C.set_many({"bar_anki_menus": True, "bar_where": "all"})
    check("on, with the bar on every screen: the menu bar squeezed, not hidden (its shortcuts keep working)",
          A.squeezed() and bar.maximumHeight() == 0 and bar.isVisible())
    m = A.build_menu()
    inside = [a for a in m.actions() if not a.isSeparator()]
    originals = [a for a in bar.actions() if not a.isSeparator() and a.isVisible()]
    check("the button's menu: Anki's original menus (the same objects), then the way back",
          inside[:len(originals)] == originals and inside[-1].text() == "החזר את שורת התפריטים",
          [a.text() for a in inside])
    for a in list(m.actions()):
        m.removeAction(a)
    m.deleteLater()
    check("the menus still belong to the menu bar", [a.text() for a in bar.actions() if not a.isSeparator() and a.isVisible()]
          == FX["x49_titles"])
    h = sl("home.bar").buttons_html(3)
    check("the bar: a 'תפריטים' button first", h.lstrip().startswith('<button class="ghost" data-act="bar-menus"'), h[:120])
    mw.moveToState("overview")


@step(1500)
def x49_b_other_screen():
    A = sl("home.anki_menus")
    check("bar on every screen: squeezed on another screen too", A.squeezed() and mw.form.menubar.maximumHeight() == 0)
    sl("core.config").set_cfg("bar_where", "home")
    check("bar only at home, on another screen: the menu bar back", not A.squeezed()
          and mw.form.menubar.maximumHeight() > 1000, mw.state)
    sl("home").go_home()


@step(1500)
def x49_c_home_and_back():
    A = sl("home.anki_menus")
    check("bar only at home, at home: squeezed", A.squeezed(), mw.state)
    A.turn_off()
    check("the way back: off, and the menu bar back", not sl("core.config").cfg("bar_anki_menus") and not A.squeezed()
          and mw.form.menubar.maximumHeight() > 1000)
    sl("core.config").set_cfg("bar_anki_menus", True)
    A.restore()
    check("closing the profile (restore): the menu bar back", mw.form.menubar.maximumHeight() > 1000)
    sl("core.config").set_cfg("bar_anki_menus", False)
    log = sl("core.errors").read_log()
    check("no errors logged by Anki's menus in the bar", "menus" not in log.lower(), log[-400:])


# ---------------------------------------------------------------- 2.0.50: the label under the icon, one button its own way


@step(1200)
def x50_a_display():
    C = sl("core.config")
    B = sl("home.bar")
    C.set_many({"bar_items": ["study-all", "add", "spacer", "sync", "settings"], "bar_display": "below",
                "bar_button_display": {}})
    h = B.buttons_html(5)
    check("label under the icon: every button", h.count('data-show="below"') == 4 and "<span>שאלה חדשה</span>" in h, h[:300])
    C.set_many({"bar_display": "auto", "bar_button_display": {"sync": "both", "add": "icons", "settings": "below"}})
    h = B.buttons_html(5)
    sync = h[h.find('data-bar="sync"') - 40:h.find('data-bar="sync"') + 300]
    add = h[h.find('data-bar="add"') - 40:h.find('data-bar="add"') + 60]
    check("one button its own way: sync with a label, add as an icon, settings with the label under it",
          '<button class="ghost"' in sync and "סנכרון" in sync and '<button class="icon"' in add
          and h.count('data-show="below"') == 1, (sync[:120], add))
    C.set_cfg("home_layout", "rail")
    check("at the side: icons only, whatever a button chose", 'data-show="below"' not in B.buttons_html(5)
          and '<button class="ghost" data-act="sync"' not in B.buttons_html(5))
    C.set_cfg("home_layout", "original")
    E = sl("home.bar_editor")
    sa = E.build(mw)
    page = sa.page
    for i in range(page.list.count()):
        if page.list.item(i).data(Qt.ItemDataRole.UserRole) == "study-all":
            page.list.setCurrentRow(i)
    page.one.setCurrentIndex(page.one.findData("text"))
    check("editor: the chosen button's own way, shown in the list and saved", page.pending()["bar_button_display"]
          .get("study-all") == "text" and "כיתוב בלבד" in page.list.currentItem().text(), page.pending()["bar_button_display"])
    shot(sa, "bar_editor_one")
    sa.save()
    check("editor: saved", C.cfg("bar_button_display").get("study-all") == "text", C.cfg("bar_button_display"))
    sa.deleteLater()
    C.set_many({"bar_items": list(B.DEFAULT_ITEMS), "bar_display": "auto", "bar_button_display": {}})
    log = sl("core.errors").read_log()
    check("no errors logged by 2.0.50", "bar" not in log.lower(), log[-400:])


# ---------------------------------------------------------------- 2.0.51: the colours – new looks in one place, ten own colours


@step(1500)
def x51_a_looks():
    C = sl("core.config")
    L = sl("theme.looks")
    P = sl("theme.palettes")
    T = sl("theme.theme")
    PA = sl("theme.palette")
    new = list(P.LOOKS)
    check("the looks written in one place (5 in 2.0.51 + אנקי in 2.0.53): in the list, the windows and the colours' tab",
          len(new) == 6 and all(k in L.LOOKS and k in T.PRESETS and k in PA.base_colors() for k in new)
          and len(L.NAMES) == 14, new)
    check("the older looks are untouched (their CSS still read from home.css)",
          PA.base_colors()["olive"]["accent"] == "#3d5a3a" and PA.base_colors()["quiet"]["bg"] == "#f5f2ec")
    check("one place makes the CSS of every page", all(f"#sl2.{k} " in P.css("home") and f"#slr.{k} " in P.css("review")
                                                         and f'data-sl-look="{k}"' in P.css("chrome") for k in new))
    FX["x51_keep"] = (C.cfg("home_look"), C.cfg("color_mode"), C.cfg("palette_overrides"))
    C.set_cfg("color_mode", "light")
    L.apply_look("mint")
    check("choosing a new look keeps 'always light'", C.cfg("color_mode") == "light" and C.cfg("theme_preset") == "mint")
    sl("home").go_home()


@step(2500)
def x51_b_home():
    _js("[document.getElementById('sl2').className.split(' ')[0],"
        " getComputedStyle(document.getElementById('sl2')).getPropertyValue('--accent').trim(),"
        " !!document.getElementById('sl2-looks-home')]", "x51_home")


@step(800)
def x51_c_home_check():
    r = FX.get("x51_home") or ["", "", False]
    check("a new look on the home page: its colours arrive", r[0] == "mint" and r[1].lower() == "#08776b" and r[2], r)
    shot(mw, "look_mint")
    C = sl("core.config")
    C.set_cfg("palette_overrides", {"mint": {"text": "#eeeeee", "accent-ink": "#ffff00", "bg": "#101010"}})
    PA = sl("theme.palette")
    a = PA.attributes("mint")
    check("own colours: the chosen text colour wins over the computed one", "--ink-accent:#ffff00" in a
          and 'data-palette="text accent-ink bg"' in a, a)
    d = sl("core.settings").open_settings("מראה › צבעים")
    page = dict(d.pages)["מראה › צבעים"]
    page = getattr(page, "page", page)
    page.refresh()
    check("colours' tab: ten colours to change", len(page.buttons) == 10, list(page.buttons))
    check("colours' tab: a warning when text is hard to read on its background", page.warn.isVisibleTo(page)
          and "טקסט" in page.warn.text(), page.warn.text())
    d.reject()


@step(800)
def x51_d_review():
    C = sl("core.config")
    R = sl("review")
    css_vars = []
    style = R._own_colours(css_vars)
    check("own colours on the study screen: the card's variables and the screen's background",
          "--text:#eeeeee" in css_vars and "--bg:#101010" in css_vars and "#101010" in style, (css_vars, style))
    keep = FX["x51_keep"]
    C.set_cfg("palette_overrides", keep[2] or {})
    sl("theme.looks").apply_look(keep[0] or "quiet")
    C.set_cfg("color_mode", keep[1])
    log = sl("core.errors").read_log()
    check("no errors logged by the colours", "look" not in log.lower() and "colour" not in log.lower(), log[-400:])
    sl("home").go_home()


# ---------------------------------------------------------------- 2.0.52: tick what is in the bar; Anki's menus and the settings in it


@step(1500)
def x52_a_items():
    C = sl("core.config")
    B = sl("home.bar")
    entries = B.menu_entries()
    paths = [p for p, _a in entries]
    check("Anki's menus: their commands listed by path (other add-ons' too)", len(entries) > 10
          and any(" › " in p for p in paths), paths[:6])
    path = next(p for p in paths if " › " in p)
    tabs = B.settings_tabs()
    check("settings: every tab can be a button", "דף הבית" in tabs and "חלקי התוסף" in tabs, tabs)
    FX["x52_path"] = path
    C.set_many({"bar_items": ["study-all", B.MENU + path, B.SETTINGS + "מראה › צבעים", "sync"], "bar_display": "auto"})
    h = B.buttons_html(1)
    check("the bar: a command of Anki's menus and a settings tab as buttons",
          'data-id="menu:' in h and 'data-id="settings:מראה › צבעים"' in h, h[:400])
    B.run(B.SETTINGS + "מראה › צבעים")


@step(1500)
def x52_b_run():
    d = next((w for w in QApplication.topLevelWidgets() if isinstance(w, QDialog) and w.isVisible()
              and w.windowTitle().startswith("הגדרות")), None)
    check("a settings button opens its tab", d is not None and d.tabs.tabText(d.tabs.currentIndex()) == "מראה › צבעים",
          d.tabs.tabText(d.tabs.currentIndex()) if d else None)
    if d is not None:
        d.reject()
    B = sl("home.bar")
    C = sl("core.config")
    check("a command no longer in the menus: not shown, no error", not B.available(B.MENU + "אין › כזה"))
    E = sl("home.bar_editor")
    sa = E.build(mw)
    page = sa.page
    rows = {page.list.item(i).data(Qt.ItemDataRole.UserRole): page.list.item(i) for i in range(page.list.count())}
    check("editor: every action in the list, ticked or not", all(k in rows for k in B.ACTIONS)
          and rows["sync"].checkState() == Qt.CheckState.Checked and rows["look"].checkState() == Qt.CheckState.Unchecked)
    rows["look"].setCheckState(Qt.CheckState.Checked)
    rows["sync"].setCheckState(Qt.CheckState.Unchecked)
    got = page.pending()["bar_items"]
    check("editor: a tick adds, an untick removes", "look" in got and "sync" not in got
          and got[1] == B.MENU + FX["x52_path"], got)
    sa.resize(760, 900)
    shot(sa, "bar_editor_ticks")
    sa.save()
    check("editor: saved", C.cfg("bar_items") == got, C.cfg("bar_items"))
    sa.deleteLater()
    C.set_many({"bar_items": list(B.DEFAULT_ITEMS), "home_layout": "rail", "bar_display": "auto"})
    fr = sl("home.pages.frame").frame("quiet", True, "decks", "")
    check("the side bar: icons only, without the home style's wide 'בית' button", 'data-bar-display="icons"' in fr
          and "design-home" not in fr)
    C.set_cfg("home_layout", "original")
    did = FX["d1"]
    page_html = sl("home.pages.deck").deck_page(did)
    check("deck page: 'שיוך למקום בעץ' among its actions", 'data-act="deck-assign"' in page_html)
    lib = sl("home.pages.layouts")
    check("library tiles: no progress bar", "<progress" not in lib._shelf(
        {"id": 1, "new": 2, "learn": 0, "review": 3, "children": [], "full": "א", "name": "א", "last_review": 0},
        set(), {1: 4}))
    os.environ["SL_SCREEN"] = "853x480"
    FX["x52_d"] = sl("core.settings").open_settings("מראה › עיצוב")


@step(1500)
def x52_c_design_center():
    from aqt.qt import QBoxLayout

    d = FX["x52_d"]
    dc = dict(d.pages)["מראה › עיצוב"]
    page = dc.widget() if hasattr(dc, "widget") and dc.widget() is not None else dc
    box = page.layout()
    check("design center in a narrow window: the preview beside the choices", isinstance(box, QBoxLayout)
          and box.direction() == QBoxLayout.Direction.LeftToRight, (page.width(), box.direction() if box else None))
    d.tabs.setCurrentWidget(dc)
    shot(d, "design_center_narrow")
    d.close()
    os.environ.pop("SL_SCREEN", None)
    log = sl("core.errors").read_log()
    check("no errors logged by 2.0.52", "bar" not in log.lower(), log[-400:])
    sl("home").go_home()


# ---------------------------------------------------------------- 2.0.53: from the design lab and the user's notes


@step(1500)
def x53_a_side_names():
    C = sl("core.config")
    F = sl("home.pages.frame")
    check("sidebar: long deck names get the room (on by default)", "wrap-names" in F.frame("quiet", True, "decks", ""))
    C.set_cfg("side_wrap_names", False)
    check("sidebar: off – one line, as before", "wrap-names" not in F.frame("quiet", True, "decks", ""))
    C.set_cfg("side_wrap_names", True)
    sl("home").go_home()


@step(2500)
def x53_b_measure():
    _js("(function(){var r=document.querySelector('#sl2 .side.wrap-names #sl2-decks .row.deck');"
        "if(!r) return null; var n=r.querySelector('.name span'), h=r.querySelector('.hover');"
        "return [getComputedStyle(n).whiteSpace, getComputedStyle(h).position];})()", "x53_side")


@step(800)
def x53_c_pages():
    r = FX.get("x53_side") or [None, None]
    check("sidebar: the name may take a second line, ⋯ takes no place", r == ["normal", "absolute"], r)
    shot(mw, "side_wrap_names")
    C = sl("core.config")
    D = sl("home.pages.deck")
    col = mw.col
    did = col.decks.id("בדיקה 53::חלק א::פרק ב")
    FX["x53_did"] = did
    h = D.deck_page(did)
    check("deck page: the path – a button back to each deck above", h.count('class="small" data-act="deck"') >= 2
          and "חלק א" in h and "deck-path" in h, h[:300])
    keep = C.cfg("start_view")
    C.set_cfg("start_view", "library")
    h = D.deck_page(did)
    check("deck page in the library: the path back to the shelves, from the lowest deck too",
          'data-act="library"' in h and "כל החפיסות" in h)
    lib = sl("home.pages.layouts").library(col.decks.id_for_name("בדיקה 53"))
    check("library: the deck's actions apart from the decks under it", "lib-actions" in lib and "lib-sub" in lib)
    C.set_cfg("start_view", keep)


@step(800)
def x53_d_anki():
    C = sl("core.config")
    B = sl("home.bar")
    L = sl("theme.looks")
    check("the look 'אנקי': in the list, the windows' colours and the pages", "anki" in L.LOOKS
          and "anki" in sl("theme.theme").PRESETS and "#sl2.anki " in sl("theme.palettes").css("home"))
    C.set_many({"bar_style": "anki", "bar_display": "auto"})
    h = B.buttons_html(4)
    check("bar like Anki's: words only, its own look on the header", B.display() == "text" and "<svg" not in
          h[:h.find('data-bar="more"')] and 'data-bar-style="anki"' in B.header_attrs(), h[:200])
    C.set_cfg("bar_style", "home")
    keep = (C.cfg("home_look"), C.cfg("color_mode"))
    L.apply_look("anki")
    sl("home").go_home()
    FX["x53_keep"] = keep


@step(2500)
def x53_e_shot():
    C = sl("core.config")
    C.set_cfg("bar_style", "anki")
    sl("home").go_home()


@step(2000)
def x53_f_done():
    shot(mw, "look_anki_bar_anki")
    C = sl("core.config")
    keep = FX["x53_keep"]
    C.set_cfg("bar_style", "home")
    sl("theme.looks").apply_look(keep[0] or "quiet")
    C.set_cfg("color_mode", keep[1])
    try:
        mw.col.decks.remove([FX["x53_did"], mw.col.decks.id_for_name("בדיקה 53::חלק א"), mw.col.decks.id_for_name("בדיקה 53")])
    except Exception:
        pass
    log = sl("core.errors").read_log()
    check("no errors logged by 2.0.53", "deck page" not in log.lower() and "library" not in log.lower(), log[-400:])
    sl("home").go_home()
