"""The checks of stage 5: the study screen. (2.0.54: one file per stage – the order of the files is the order of the steps,
see __init__.py.)"""

from .common import *  # noqa: F401,F403


# ---------------------------------------------------------------- stage 5: the study screen


@step(500)
def r01_start_review():
    C = sl("core.config")
    check("2.0.21: editing on the card and the add-on's answer buttons – off by default, F2 on",
          C.cfg("inline_edit") is False and C.cfg("answer_buttons_style") is False and C.cfg("fields_panel") is True)
    C.set_many({"inline_edit": True, "answer_buttons_style": True})  # (the tests below check them when on)
    col = mw.col
    did = col.decks.id("גמרא::מסך הלימוד")
    for i in range(5):
        n = col.new_note(_model(col))
        n.fields[0] = f"<b>מסך {i + 1}</b>: המוצא תפילין"
        n.fields[1] = f"מכניסן זוג זוג {i + 1}"
        col.add_note(n, did)
    FX["rv_did"] = did
    col.decks.select(did)
    mw.moveToState("review")


@step(2500)
def r02_card_look():
    _rv_js("[(document.getElementById('slr')||{}).className||'', document.querySelectorAll('#slr .slr-f').length,"
           " (document.getElementById('slr-top')||{}).innerText||'',"
           " getComputedStyle(document.getElementById('slr')).fontFamily, document.body.innerText.slice(0,200)]", "rv1")


@step(500)
def r03_card_look_check():
    r = FX.get("rv1") or ["", 0, "", "", ""]
    put("review.question", r)
    check("study screen: a card is shown", mw.state == "review" and mw.reviewer.card is not None, mw.state)
    check("study screen: card in the home look", "quiet" in r[0] and "question" in r[0], r[0])
    check("study screen: the question's field found on the card", r[1] >= 1, r[1])
    check("study screen: info line (repetition / progress)", "נענו 0" in r[2] and ("חזרה" in r[2] or "חדשה" in r[2]), r[2])
    check("study screen: serif font", "Frank Ruhl" in r[3], r[3])
    FX["rv_cid"] = mw.reviewer.card.id
    FX["rv_front"] = mw.reviewer.card.note().fields[0]
    shot(mw, "review_question")
    mw.reviewer.web.eval("document.querySelector('#slr .slr-f').click();")


@step(1000)
def r04_editing():
    sc = [s for s in mw.stateShortcuts]
    FX["rv_sc_off"] = bool(sc) and not any(s.isEnabled() for s in sc)
    _rv_js("[window.SLR && SLR.editing(), getComputedStyle(document.getElementById('slr-bar')).display]", "rv_edit")
    shot(mw, "review_editing")


@step(500)
def r05_type_and_finish():
    r = FX.get("rv_edit") or [False, ""]
    check("edit on the card: click opens the field for typing", r[0] is True and r[1] == "flex", r)
    check("edit on the card: Anki's study keys off while typing", FX.get("rv_sc_off"), len(mw.stateShortcuts))
    mw.reviewer.web.eval("var f=document.querySelector('.slr-f.editing'); f.innerHTML='<b>שאלה ערוכה</b> בכרטיס';"
                         "f.dispatchEvent(new Event('input',{bubbles:true}));"
                         "document.querySelector('#slr-bar [data-c=done]').dispatchEvent(new MouseEvent('mousedown',{bubbles:true}));")


@step(1200)
def r06_saved():
    note = mw.col.get_card(FX["rv_cid"]).note()
    check("edit on the card: saved to the note", note.fields[0] == "<b>שאלה ערוכה</b> בכרטיס", note.fields[0])
    check("edit on the card: Anki's keys back after editing", all(s.isEnabled() for s in mw.stateShortcuts))
    mw.reviewer.web.eval("var f=document.querySelector('#slr .slr-f'); f.click(); f.innerHTML='לא לשמור';"
                         "document.dispatchEvent(new KeyboardEvent('keydown',{key:'Escape',bubbles:true}));")


@step(1200)
def r07_escape():
    note = mw.col.get_card(FX["rv_cid"]).note()
    check("edit on the card: Esc puts it back", note.fields[0] == "<b>שאלה ערוכה</b> בכרטיס", note.fields[0])
    check("edit on the card: keys back after Esc", all(s.isEnabled() for s in mw.stateShortcuts))
    note.fields[0] = FX["rv_front"]
    mw.col.update_note(note)
    mw.reviewer.web.eval("document.dispatchEvent(new KeyboardEvent('keydown',{key:'ArrowDown',bubbles:true}));")


@step(1000)
def r08_no_arrow_on_question():
    check("arrows don't rate while the question is shown", mw.reviewer.card.id == FX["rv_cid"]
          and mw.reviewer.state == "question", mw.reviewer.state)
    mw.reviewer.web.eval("document.dispatchEvent(new KeyboardEvent('keydown',{key:'ArrowUp',bubbles:true}));")


@step(1800)
def r09_answer():
    _rv_js("(document.getElementById('slr')||{}).className||''", "rv_ans")
    _bot_js("[document.querySelectorAll('#middle .slr-key').length,"
            " [...document.querySelectorAll('#middle .nobold')].map(x=>x.textContent),"
            " getComputedStyle(document.querySelector('#middle button[data-ease=\"3\"]')).backgroundColor]", "rv_bot")


@step(500)
def r10_answer_check():
    check("↑ shows the answer", mw.reviewer.state == "answer", mw.reviewer.state)
    b = FX.get("rv_bot") or [0, [], ""]
    put("review.buttons", b[1])
    check("answer side shown in the look", "answer" in (FX.get("rv_ans") or ""), FX.get("rv_ans"))
    check("answer buttons: key written on each", b[0] >= 4, b[0])
    check("answer buttons: styled", b[2] == "rgb(46, 125, 79)", b[2])
    check("answer buttons: no number glued to a word", not any(re.search(r"\d[⁦-⁩‎‏]*[֐-׿]", t)
                                                             for t in b[1]), b[1])
    shot(mw, "review_answer")
    sl("review").show_why()


@step(1000)
def r11_why():
    _rv_js("(document.getElementById('slr-why')||{}).innerText||''", "rv_why")


@step(500)
def r12_why_check():
    w = FX.get("rv_why") or ""
    put("review.why", w)
    check("למה השאלה כאן: shown with the answers' meaning", "למה השאלה" in w and "אם תענו" in w, w[:200])
    shot(mw, "review_why")
    FX["rv_revs"] = mw.col.db.scalar("select count() from revlog where cid = ?", FX["rv_cid"])
    mw.reviewer.web.eval("document.dispatchEvent(new KeyboardEvent('keydown',{key:'ArrowDown',bubbles:true}));")


@step(1500)
def r13_arrow_rated():
    last = mw.col.db.first("select ease from revlog where cid = ? order by id desc limit 1", FX["rv_cid"])
    n = mw.col.db.scalar("select count() from revlog where cid = ?", FX["rv_cid"])
    check("↓ on the answer = טוב", n == FX["rv_revs"] + 1 and last and last[0] == 3, (n, last))
    check("next card shown after rating", mw.reviewer.card is not None and mw.reviewer.state == "question",
          mw.reviewer.state)
    _rv_js("(document.getElementById('slr-top')||{}).innerText||''", "rv_top2")


@step(500)
def r14_progress():
    check("info line counts the answered card", "נענו 1" in (FX.get("rv_top2") or ""), FX.get("rv_top2"))
    sl("core.config").set_cfg("home_look", "borsod")
    mw.reviewer._redraw_current_card()


@step(800)
def r14b_long_card():
    long = " ".join(["שנים אוחזין בטלית, זה אומר אני מצאתיה וזה אומר אני מצאתיה."] * 60)
    mw.reviewer.web.eval("var c=document.getElementById('slr'); c.querySelector('.slr-f').innerHTML=%s; SLR.fit();"
                         % json.dumps(long))
    _rv_js("[parseFloat(document.getElementById('slr').style.fontSize)||26, document.getElementById('slr').offsetHeight,"
           " window.innerHeight]", "rv_fit")


@step(800)
def r14c_long_card_check():
    f = FX.get("rv_fit") or [26, 0, 0]
    check("long card made smaller to fit the screen", f[0] < 26, f)
    shot(mw, "review_long")
    mw.reviewer._redraw_current_card()


@step(1800)
def r15_borsod():
    _rv_js("(document.getElementById('slr')||{}).className||''", "rv_bs")


@step(500)
def r16_borsod_check():
    check("study screen follows the בור סוד look", "borsod" in (FX.get("rv_bs") or ""), FX.get("rv_bs"))
    shot(mw, "review_borsod")
    sl("core.config").set_cfg("home_look", "")
    sl("core.config").set_cfg("review_style", False)
    mw.reviewer._redraw_current_card()


@step(1800)
def r17_plain():
    _rv_js("(document.getElementById('slr')||{}).className||''", "rv_plain")


@step(500)
def r18_end_review():
    check("look switched off: Anki's own card", "plain" in (FX.get("rv_plain") or ""), FX.get("rv_plain"))
    sl("core.config").set_cfg("review_style", True)
    mw.moveToState("deckBrowser")


@step(1500)
def r19_after():
    check("back home: Anki's keys all on", all(s.isEnabled() for s in mw.stateShortcuts))
    js = [x for x in JS_LOG if "review" in x.lower() or "slr" in x.lower() or "bottom" in x.lower()]
    check("no JavaScript errors on the study screen", not js, js[:3])
    d = sl("core.settings").open_settings("מסך הלימוד")  # (2.0.48: its old name opens "לימוד")
    page = d.tabs.currentWidget()
    check("settings: the study screen tab", d.tabs.tabText(d.tabs.currentIndex()) == "לימוד")
    page.boxes["arrow_rating"].setChecked(False)
    page.trigger.setCurrentIndex(1)
    shot(d, "settings_review")
    page.save()
    d.reject()
    c = sl("core.config").cfg
    check("settings: study screen choices saved", c("arrow_rating") is False and c("inline_edit_trigger") == "dbl",
          (c("arrow_rating"), c("inline_edit_trigger")))
    sl("core.config").set_many({"arrow_rating": True, "inline_edit_trigger": "click"})
    log = sl("core.errors").read_log()
    check("no errors logged by the study screen", log.strip() == "", log[:500])
