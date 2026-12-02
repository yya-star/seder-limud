"""The checks of stage 7: the look everywhere. (2.0.54: one file per stage – the order of the files is the order of the steps,
see __init__.py.)"""

from .common import *  # noqa: F401,F403


# ---------------------------------------------------------------- stage 7: the look everywhere, icons, browser column

@step(800)
def t01_look_borsod():
    sl("theme.looks").apply_look("borsod")


@step(1500)
def t02_toolbar():
    mw.toolbar.web.evalWithCallback("document.documentElement.dataset.slLook||''", lambda r: FX.__setitem__("tb_look", r))
    mw.col.decks.select(FX["rv_did"])
    mw.moveToState("review")


@step(2500)
def t03_bottom():
    mw.bottomWeb.evalWithCallback("[document.documentElement.dataset.slLook||'', getComputedStyle(document.body).backgroundColor]",
                                  lambda r: FX.__setitem__("bb_look", r))


@step(500)
def t04_look_check():
    c = sl("core.config").cfg
    check("one look for all: Qt windows follow (בור סוד)", c("theme_preset") == "bor_sod")
    check("Anki's top bar in the look", FX.get("tb_look") == "borsod", FX.get("tb_look"))
    b = FX.get("bb_look") or ["", ""]
    check("the study screen's bottom bar in the look", b[0] == "borsod" and b[1] == "rgb(22, 63, 92)", b)
    shot(mw, "review_borsod_bars")
    sl("theme.looks").apply_look("dark")


@step(1800)
def t05_dark_review():
    shot(mw, "review_dark_bars")
    mw.moveToState("deckBrowser")


@step(1800)
def t06_dark_home():
    shot(mw, "home_dark_bars")
    sl("theme.looks").apply_look("quiet")
    acts = [a for m_ in sl("core.menu")._menus for a in m_.actions() if not a.isSeparator()]
    with_icon = [a.text() for a in acts if not a.icon().isNull()]
    check("menu: line icons instead of emoji", len(with_icon) >= 10 and not any(x[:1] in "📍📚📝⚙" for x in with_icon),
          with_icon[:4])
    check("menu: labels still known by their full text", any(x.startswith("📍") for x in sl("core.menu").labels()))


@step(1800)
def t06b_hover():
    _web().eval("var b=document.querySelector('#sl2 [data-act=add]'); b.dispatchEvent(new MouseEvent('mouseover',{bubbles:true}));")


@step(800)
def t07_tip():
    _js("[document.querySelector('#sl2 [data-act=add]').dataset.tip||'', document.querySelector('#sl2 [data-act=add]').hasAttribute('title'),"
        " Math.max(...[...document.querySelectorAll('#sl2 .row.deck')].map(r=>r.offsetHeight))]", "tip")


@step(300)
def t08_browser():
    r = FX.get("tip") or ["", True, 999]
    check("sidebar rows stay compact (no style clash)", r[2] < 50, r[2])
    check("hover tips in the add-on's style (not the plain title)", "שאלה חדשה" in r[0] and r[1] is False, r)
    from aqt import dialogs

    FX["browser"] = dialogs.open("Browser", mw)


@step(1500)
def t09_browser_check():
    b = FX["browser"]
    cols = b.table._model.columns
    col_mod = sl("places.column")
    check("browser: the מקום column is offered", col_mod.KEY in cols and cols[col_mod.KEY].cards_mode_label == "מקום",
          list(cols)[-3:])
    lbl = col_mod.label_for_tags("x מקום::shulchan_arukh_yoreh_de_ah::87_1")
    check("browser: the column's text", "פ״ז" in lbl or "פז" in lbl, lbl)
    shot(b, "browser")
    b.close()
    log = sl("core.errors").read_log()
    check("no errors logged by the look / icons / column", log.strip() == "", log[:500])
