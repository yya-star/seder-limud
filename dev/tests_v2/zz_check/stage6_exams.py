"""The checks of stage 6: exams, practice, question types. (2.0.54: one file per stage – the order of the files is the order of the steps,
see __init__.py.)"""

from .common import *  # noqa: F401,F403


# ---------------------------------------------------------------- stage 6: exams, practice, question types


@step(500)
def x01_mc_in_review():
    col = mw.col
    nt = sl("questions.notetypes")
    m = nt.ensure_model()
    did = col.decks.id("גמרא::רב ברירה")
    n = col.new_note(m)
    n[nt.F_Q] = "מי אומר שנים אוחזין?"
    n[nt.F_CORRECT] = "משנה בבא מציעא"
    n[nt.F_WRONG[0]] = "משנה ברכות"
    n[nt.F_WRONG[1]] = "משנה שבת"
    n[nt.F_EXPL] = "הפרק הראשון"
    col.add_note(n, did)
    FX["mc_nid"] = n.id
    FX["mc_did"] = did
    col.decks.select(did)
    mw.moveToState("review")


@step(2500)
def x02_mc_review_check():
    _rv_js("[document.querySelectorAll('#slr .slr-f').length, document.querySelectorAll('.sl-opt').length,"
           " document.querySelectorAll('.sl-opt .slr-f').length]", "mc_rv")


@step(500)
def x03_mc_key():
    r = FX.get("mc_rv") or [0, 0, 0]
    check("multiple choice in review: options shown", r[1] == 3, r)
    check("multiple choice in review: the question editable, the options not", r[0] >= 1 and r[2] == 0, r)
    shot(mw, "review_mc")
    _key("2", mw.reviewer.web)


@step(1500)
def x04_mc_key_check():
    check("multiple choice in review: key 2 picks an option", mw.reviewer.state == "answer", mw.reviewer.state)
    mw.moveToState("deckBrowser")


@step(1500)
def x05_exams_page():
    sl("home.bridge").dispatch({"a": "exams", "new": 1})


@step(2000)
def x06_exams_form():
    _js("[(document.getElementById('sl2-xavail')||{}).textContent||'', !!document.getElementById('sl2-xcenter'),"
        " document.querySelectorAll('#sl2 .top [data-act=exams]').length]", "x_form")


@step(300)
def x07_start_exam():
    FX["x_revs"] = mw.col.db.scalar("select count() from revlog")
    r = FX.get("x_form") or ["", False, 0]
    check("exams page: questions counted live", r[0].startswith("נמצאו"), r[0])
    check("exams page: decks for exams only shown", r[1])
    check("top bar: מבחן ותרגול button", r[2] == 1, r[2])
    shot(mw, "exams_setup")
    _web().eval("var b=document.getElementById('sl2-exam'); b.dataset.by='deck'; b.querySelector('[data-x=deck]').value='%d';"
                "b.querySelector('[data-x=count]').value='3'; b.querySelector('[data-x=order]').value='added';"
                "b.querySelector('[data-act=exam-start]').click();" % FX["rv_did"])


@step(1500)
def x08_exam_question():
    s = sl("exams").current()
    FX["x_cids"] = list(s.cids) if s else []
    check("exam started with 3 questions, in order", s is not None and len(s.cids) == 3 and s.mode == "exam",
          s and s.cids)
    _js(SHADOW, "x_q")


@step(300)
def x09_answer_key():
    check("exam: the card shown in its own box", "מסך 1" in (FX.get("x_q") or ""), FX.get("x_q"))
    shot(mw, "exam_question")
    _key(" ")


@step(1200)
def x10_answer_check():
    s = sl("exams").current()
    check("exam: space shows the answer", s.state == "answer", s.state)
    _js(SHADOW, "x_a")


@step(300)
def x11_grade():
    check("exam: the answer shown", "מכניסן" in (FX.get("x_a") or ""), FX.get("x_a"))
    shot(mw, "exam_answer")
    _key("3")


@step(1000)
def x12_second():
    _key(" ")


@step(1000)
def x13_second_grade():
    _key("1")


@step(1000)
def x14_third():
    _key(" ")


@step(1000)
def x15_third_grade():
    _key("2")


@step(1500)
def x16_summary():
    s = sl("exams").current()
    sm = s.summary()
    check("exam: done after 3", s.state == "done", s.state)
    check("exam: score 50%", sm["score"] == 50.0 and sm["knew"] == 1 and sm["half"] == 1 and sm["bad"] == 1, sm)
    h = sl("exams.history").load()
    check("exam saved in the history, with its mistakes", h and h[-1]["total"] == 3 and len(h[-1]["missed"]) == 2,
          h[-1:] if h else h)
    check("exam left the schedule alone (no reviews written)", mw.col.db.scalar("select count() from revlog") == FX["x_revs"])
    _js("document.querySelector('#sl2 .exsum') ? document.querySelector('#sl2 .exsum').innerText : ''", "x_sum")


@step(300)
def x17_tag():
    t = FX.get("x_sum") or ""
    check("summary page: score and questions to review", "סיכום המבחן" in t and "50%" in t and "שאלות לחזרה" in t, t[:200])
    shot(mw, "exam_summary")
    _web().eval("document.querySelector('#sl2 [data-act=exam-tag]').click();")


@step(1500)
def x18_tagged():
    tagged = mw.col.find_notes('"tag:מבחן::לחזרה"')
    check("mistakes tagged מבחן::לחזרה", len(tagged) == 2, len(tagged))
    _web().eval("document.querySelector('#sl2 [data-act=exam-again][data-mode=practice]').click();")


@step(1500)
def x19_practice():
    s = sl("exams").current()
    check("practice on the mistakes", s.mode == "practice" and len(s.cids) == 2, (s.mode, s.cids))
    _key(" ")


@step(900)
def x20_practice_miss():
    FX["p_first"] = sl("exams").current().current
    _key("1")


@step(900)
def x21_practice_next():
    s = sl("exams").current()
    check("practice: a question not known comes back", FX["p_first"] in s.queue and s.state == "question",
          (s.queue, s.state))
    sl("home.bridge").dispatch({"a": "exam-finish"})


@step(1200)
def x22_mc_exam():
    sl("home.bridge").dispatch({"a": "exam-start", "deck": 0, "source": "mc", "all": True, "one": True,
                                "order": "random", "mode": "exam"})


@step(1500)
def x23_mc_pick():
    R = sl("exams").RUN
    s = R["session"]
    check("multiple-choice exam: only the multiple-choice question", s and len(s.cids) == 1, s and s.cids)
    pos = [k for k, _h in R["opts"]].index(0)
    FX["mc_pos"] = pos
    shot(mw, "exam_mc_question")
    _key(str(pos + 1))


@step(1500)
def x24_mc_check():
    s = sl("exams").current()
    check("multiple choice in an exam: the right option counts as known", s.results == [(s.cids[0], 1.0)]
          and s.state == "graded", (s.results, s.state))
    _js("(function(){var h=document.getElementById('sl2-excard');return h.shadowRoot.querySelectorAll('.sl-correct').length"
        "+'|'+h.shadowRoot.textContent;})()", "mc_after")


@step(300)
def x25_mc_after():
    t = FX.get("mc_after") or ""
    check("multiple choice in an exam: marked and explained", t.startswith("1|") and "הפרק הראשון" in t, t[:120])
    shot(mw, "exam_mc_answer")
    _key(" ")


@step(1200)
def x26_center():
    check("multiple-choice exam done", sl("exams").current().state == "done")
    center = sl("exams.center")
    col = mw.col
    did = FX["mc_did"]
    before = col.decks.get(did)["conf"]
    new = center.move_in(did)
    deck = col.decks.get(did)
    conf = col.decks.get_config(deck["conf"])
    check("exam center: deck moved under the exams deck", new == "מבחנים בלבד::גמרא::רב ברירה" and col.decks.name(did) == new,
          col.decks.name(did))
    check("exam center: 0 new / 0 reviews a day", conf["name"] == center.PRESET and conf["new"]["perDay"] == 0
          and conf["rev"]["perDay"] == 0, conf["name"])
    check("exam center: listed", any(d == did for d, _n, _c in center.exam_decks()), center.exam_decks())
    check("exam center: one undo step", "מבחנים" in (col.undo_status().undo or ""), col.undo_status().undo)
    back = center.move_out(did)
    check("exam center: back to study with its options", back == "גמרא::רב ברירה" and col.decks.get(did)["conf"] == before,
          (back, col.decks.get(did)["conf"], before))
    center.move_in(did)
    sl("home.bridge").dispatch({"a": "exams", "new": 1, "focus": "center"})


@step(2000)
def x27_center_page():
    _js("document.getElementById('sl2-xcenter').innerText", "x_center")


@step(300)
def x28_end():
    t = FX.get("x_center") or ""
    check("exam center page lists the deck", "רב ברירה" in t and "החזרה ללימוד" in t, t[:200])
    shot(mw, "exams_center")
    sl("home.bridge").dispatch({"a": "dash"})
    js = [x for x in JS_LOG if "sl2" in x.lower() or "home" in x.lower() or "slr" in x.lower()]
    check("no JavaScript errors in exams", not js, js[:3])
    log = sl("core.errors").read_log()
    check("no errors logged by exams", log.strip() == "", log[:500])


@step(1500)
def q01_add_mc_type():
    sl("home.bridge").dispatch({"a": "add-type", "id": "new:mc", "deck": FX["rv_did"]})


@step(1500)
def q02_add_mc_fields():
    _js("[[...document.querySelectorAll('#sl2 [data-add]')].filter(f=>!f.closest('.extra[hidden]')).length,"
        " document.querySelectorAll('#sl2 .flabel.good').length, document.getElementById('sl2-type').selectedOptions[0].text]",
        "q_mc")


@step(300)
def q03_add_mc_save():
    r = FX.get("q_mc") or [0, 0, ""]
    check("add form: multiple choice made when chosen", "רב ברירה" in r[2], r[2])
    check("add form: multiple choice opens question, correct and 2 wrong", r[0] == 4 and r[1] == 1, r)
    shot(mw, "add_mc")
    _web().eval("var f=document.querySelectorAll('#sl2 [data-add]'); f[0].innerHTML='כמה אבות מלאכות?'; f[1].innerHTML='ל״ט';"
                "f[2].innerHTML='ל״ח'; f[3].innerHTML='מ׳'; document.querySelector('#sl2 [data-act=add-save]').click();")


@step(1500)
def q04_add_mc_check():
    nids = mw.col.find_notes('"כמה אבות מלאכות?"')
    n = mw.col.get_note(nids[0]) if nids else None
    nt = sl("questions.notetypes")
    check("add form: multiple-choice question saved", n is not None and n.note_type()["name"] == nt.MC_NAME
          and n[nt.F_CORRECT] == "ל״ט" and n[nt.F_WRONG[1]] == "מ׳", n and n.fields)
    mw.moveToState("overview")


@step(1200)
def q05_quick_from_menu():
    sl("home").open_page({"a": "quick"})


@step(2500)
def q06_quick_type():
    check("menu opens the quick-add page from another screen", mw.state == "deckBrowser")
    _web().eval("var t=document.getElementById('sl2-qtext'); t.value=%s;"
                "document.getElementById('sl2-qdeck').value='%d'; document.getElementById('sl2-qtags').value='רשימה';"
                "var s=document.getElementById('sl2-qsep'); s.value='auto'; s.dispatchEvent(new Event('change',{bubbles:true}));"
                % (json.dumps("מי סידר את המשנה? – רבי יהודה הנשיא\nכמה ימים נברא העולם? | ששה | שבעה | חמשה\n"
                              "שורה בלי חלוקה\nמה שם המסכת הראשונה – ברכות"), FX["rv_did"]))


@step(1500)
def q07_quick_preview():
    _js("[document.getElementById('sl2-qcount').textContent, document.querySelectorAll('#sl2-qprev .qtable tr').length,"
        " document.getElementById('sl2-qgo').disabled]", "q_prev")


@step(300)
def q08_quick_add():
    r = FX.get("q_prev") or ["", 0, True]
    check("quick add: preview with types", r[0] == "זוהו 3 שאלות · 1 רב ברירה · 1 שורות לא זוהו" and r[1] == 4 and r[2] is False, r)
    shot(mw, "quick_add")
    FX["q_before"] = mw.col.note_count()
    _web().eval("document.querySelector('#sl2 [data-act=quick-add]').click();")


@step(1500)
def q09_quick_check():
    col = mw.col
    nids = col.find_notes('"tag:רשימה"')
    names = sorted(col.get_note(n).note_type()["name"] for n in nids)
    check("quick add: 3 questions added with the tag", col.note_count() == FX["q_before"] + 3 and len(nids) == 3, names)
    check("quick add: one multiple choice, two question & answer",
          names.count("רב ברירה (סדר לימוד)") == 1 and names.count("שאלה ותשובה (סדר לימוד)") == 2, names)
    check("quick add: in the chosen deck", all(col.get_note(n).cards()[0].did == FX["rv_did"] for n in nids))
    check("quick add: one undo step", bool(col.undo_status().undo), col.undo_status().undo)
    _web().eval("var t=document.getElementById('sl2-qtext'); t.value='שאלה למבחן – תשובה';"
                "t.dispatchEvent(new Event('input',{bubbles:true}));"
                "document.getElementById('sl2-qexam').checked=true; document.getElementById('sl2-qtags').value='';")


@step(1200)
def q09b_quick_exam_click():
    _web().eval("document.querySelector('#sl2 [data-act=quick-add]').click();")


@step(1500)
def q10_quick_exam():
    col = mw.col
    nids = col.find_notes('"שאלה למבחן"')
    deck = col.decks.name(col.get_note(nids[0]).cards()[0].did) if nids else ""
    check("quick add: exams only → the deck's exams twin", deck == "מבחנים בלבד::גמרא::מסך הלימוד", deck)
    log = sl("core.errors").read_log()
    check("no errors logged while adding", log.strip() == "", log[:500])
    sl("home.bridge").dispatch({"a": "dash"})


@step(1500)
def d01_dark_exam():
    sl("core.config").set_cfg("home_look", "dark")
    mw.deckBrowser.refresh()


@step(1500)
def d02_dark_start():
    sl("home.bridge").dispatch({"a": "exam-start", "deck": FX["rv_did"], "count": 1, "order": "added", "one": True,
                                "mode": "practice"})


@step(1500)
def d03_dark_color():
    _js("(function(){var h=document.getElementById('sl2-excard');var c=h.shadowRoot.querySelector('.card');"
        "return getComputedStyle(c).color;})()", "dark_color")


@step(300)
def d04_dark_check():
    c = FX.get("dark_color") or ""
    nums = [int(x) for x in re.findall(r"\d+", c)[:3]] or [0, 0, 0]
    check("exam card readable in the dark look", sum(nums) > 450, c)
    shot(mw, "exam_dark")
    sl("home.bridge").dispatch({"a": "exam-finish"})
    sl("core.config").set_cfg("home_look", "")
