"""The checks of stage 2: schedule. (2.0.54: one file per stage – the order of the files is the order of the steps,
see __init__.py.)"""

from .common import *  # noqa: F401,F403


# ---------------------------------------------------------------- stage 2: schedule


@step()
def s10_fixture():
    """The same collection as the 1.x regression test (so results can be compared)."""
    mw.resize(1250, 860)
    col = mw.col
    basic = _model(col)
    d1 = col.decks.id("משנה::בבא מציעא")
    d2 = col.decks.id("משנה::ברכות")
    cids = []
    for i in range(24):
        n = col.new_note(basic)
        n.fields[0] = f"<b>שאלה {i + 1}</b>: שנים אוחזין בטלית"
        n.fields[1] = f"יחלוקו {i + 1}"
        col.add_note(n, d1 if i < 16 else d2)
        cids += [c.id for c in n.cards()]
    for i, cid in enumerate(cids[:12]):
        col.sched.set_due_date([cid], f"{3 + i * 3}!")
    col.sched.set_due_date(cids[12:16], "0!")
    for i, cid in enumerate(cids[12:16]):
        col.db.execute("update cards set due = ? where id = ?", col.sched.today - i, cid)
    FX.update(d1=d1, d2=d2, cids=cids)
    sl("core.config").set_cfg("vacations", [{"start": "2027-04-01", "end": "2027-04-10", "yearly": False,
                                             "name": "בדיקה"}])
    put("fixture.counts", [col.card_count(), col.note_count()])


@step()
def s11_same_as_1x():
    """Results that must equal "סדר לימוד" 1.11.1 on the same collection and day."""
    H = sl("schedule.hebcal")
    OD = sl("schedule.offdays")
    MV = sl("schedule.moves")
    E = sl("schedule.examdate")
    day = sl("core.day")
    d0 = dt.date(2026, 9, 1)
    got = {
        "hebcal.texts": [H.both_text(d0 + dt.timedelta(days=i)) for i in range(0, 760, 7)],
        "hebcal.yt": [str(d0 + dt.timedelta(days=i)) for i in range(760) if H.is_yom_tov(d0 + dt.timedelta(days=i))],
        "hebcal.months": [[list(x) for x in H.months_of_year(y)] for y in (5786, 5787, 5790)],
        "schedule.easy": OD.current().easy_days(),
        "schedule.moves": [[f, t, len(ids)] for f, t, ids in MV.off_day_moves(14)],
        "examdate.late": len(E.late_cards(FX["d1"], day.today() + dt.timedelta(days=12))),
        "examdate.offsets": E.study_offsets(day.today() + dt.timedelta(days=12)),
    }
    t = day.today()
    got["schedule.off_days"] = [i for i in range(400) if OD.is_off_day(t + dt.timedelta(days=i))]
    for k, v in got.items():
        put(k, v)
    base_path = os.environ.get("SL_BASELINE", "")
    if not base_path or not os.path.exists(base_path):
        check("1.x baseline available", False, "set SL_BASELINE")
        return
    base = json.load(open(base_path, encoding="utf-8"))
    base["schedule.off_days"] = [i for i, _r in base["schedule.off"]]
    for k, v in got.items():
        check(f"same as 1.11.1: {k}", json.loads(json.dumps(v)) == base[k], f"got {str(v)[:120]} / 1.x {str(base[k])[:120]}")


@step()
def s12_easy_days():
    col = mw.col
    want = [1.0, 1.0, 1.0, 1.0, 1.0, 0.0, 1.0]
    confs = col.decks.get_deck_configs_for_update(FX["d1"]).all_config
    check("easy days given to every preset at start-up",
          all(list(c.config.config.easy_days_percentages) == want for c in confs),
          [list(c.config.config.easy_days_percentages) for c in confs])
    check("easy days marker", col.get_config("sederLimudEasyDaysApplied") == want)


@step()
def s12b_without_mode_alias():
    """Some Anki builds (Windows 26.09.4) have no anki.decks.UpdateDeckConfigsMode: still works."""
    import anki.decks as D

    saved = D.__dict__.pop("UpdateDeckConfigsMode", None)
    saved2 = D.__dict__.pop("UpdateDeckConfigs", None)
    try:
        mw.col.set_config("sederLimudEasyDaysApplied", None)
        changed = sl("schedule").sync_easy_days(background=False)
        check("easy days work without anki.decks.UpdateDeckConfigsMode", changed is True)
        mw.col.set_config("sederLimudEasyDaysApplied", None)
        sl("schedule.presets").update(mw, FX["d1"], lambda c: None, children=True, background=False)
        check("apply to children works without the alias", True)
    finally:
        if saved is not None:
            D.UpdateDeckConfigsMode = saved
        if saved2 is not None:
            D.UpdateDeckConfigs = saved2
        mw.col.set_config("sederLimudEasyDaysApplied", [1.0, 1.0, 1.0, 1.0, 1.0, 0.0, 1.0])


@step()
def s13_moves():
    MV = sl("schedule.moves")
    # make sure a review falls on a day off within two weeks, whatever weekday the check runs on
    OD = sl("schedule.offdays")
    today = sl("core.day").today()
    off = next((d for d in range(1, 15) if OD.current().is_off(today + dt.timedelta(days=d))), None)
    if off is not None and not MV.off_day_moves(14):
        mw.col.sched.set_due_date([FX["cids"][11]], f"{off}!")
    before = MV.off_day_moves(14)
    n = MV.apply_moves(mw, 14, quiet=True, background=False)
    check("moves: all off-day reviews moved", n == sum(len(i) for _f, _t, i in before) and n > 0, (n, before))
    check("moves: nothing left on days off", MV.off_day_moves(14) == [])
    check("moves: one undo step", mw.col.undo_status().undo == "סידור חזרות מימי חופש", mw.col.undo_status().undo)


@step()
def s14_exam_date():
    E = sl("schedule.examdate")
    OD = sl("schedule.offdays")
    day = sl("core.day")
    col = mw.col
    date = day.today() + dt.timedelta(days=12)
    late = E.late_cards(FX["d1"], date)
    E.set_exam(FX["d1"], date)
    moved = E.spread(FX["d1"], date)
    check("exam: every late question moved", moved == len(late) and moved > 0, (moved, len(late)))
    dues = [r[0] - col.sched.today for r in col.db.all(
        "select due from cards where did = ? and queue = 2", FX["d1"])]
    check("exam: all reviews before the exam", max(dues) < 12, dues)
    # only the days ahead: a question already overdue (due yesterday) isn't moved by the spread, and
    # whether yesterday was a day off depends on the day the test runs
    off = [d for d in dues if d >= 0 and OD.is_off_day(day.today() + dt.timedelta(days=d))]
    check("exam: none moved to a day off", not off, off)
    put("exam.line", E.exam_line(FX["d1"]))
    check("exam line", E.exam_line(FX["d1"]).startswith("📅 מבחן:") and "עוד 12 ימים" in E.exam_line(FX["d1"]))
    # an answer that would send a question past the exam brings it to the last days
    cid = col.db.scalar("select id from cards where did = ? and queue = 2 limit 1", FX["d1"])
    col.sched.set_due_date([cid], "30")
    E.on_answer(None, col.get_card(cid), 3)
    left = col.get_card(cid).due - col.sched.today
    check("exam: answered question comes back in the last 3 days", 12 - 3 <= left <= 11
          and not OD.is_off_day(day.today() + dt.timedelta(days=left)), left)
    E.daily()
    check("exam: future exam kept by daily()", str(FX["d1"]) in E.exams())
    E.set_exam(FX["d2"], day.today() - dt.timedelta(days=1))
    E.daily()
    check("exam: past exam removed by daily()", str(FX["d2"]) not in E.exams())


@step()
def s15_days_instead_of_minutes():
    """"נקודת פתיחה בימים" with Anki's own steps: 1 / 3 / 5 / 8 days."""
    P = sl("schedule.presets")
    MS = sl("schedule.mysched")
    col = mw.col
    did = col.decks.id("בדיקת מרווחים")
    D = 1440.0

    def days_steps(conf):
        P.set_list(conf.learn_steps, [1 * D, 5 * D])
        P.set_list(conf.relearn_steps, [3 * D])
        conf.graduating_interval_good = MS.graduating_good(5)
        conf.graduating_interval_easy = 8

    P.update(mw, did, days_steps, own_preset=True, own_name="בדיקה", background=False, fsrs=False)
    n = col.new_note(_model(col))
    n.fields[0] = "שאלה חדשה"
    col.add_note(n, did)
    cid = n.cards()[0].id
    got = _first_answers(cid)
    put("steps.sm2", got)
    # easy graduates as a review card, which Anki may shift by a day (fuzz / Easy Days)
    check("SM-2: new question 1 / 3 / 5 / ~8 days", got[:3] == [1, 3, 5] and 6 <= got[3] <= 10, got)
    labels = col.sched.describe_next_states(col._backend.get_scheduling_states(cid))
    put("steps.sm2_labels", list(labels))
    # a review question that is forgotten comes back after 3 days
    n2 = col.new_note(_model(col))
    n2.fields[0] = "שאלה ותיקה"
    col.add_note(n2, did)
    rc = n2.cards()[0].id
    col.sched.set_due_date([rc], "0!")
    lapse = _days_of(col._backend.get_scheduling_states(rc).again)
    check("SM-2: forgotten question after 3 days", lapse == 3, lapse)
    # the same with FSRS: again / hard / good from the steps, easy by FSRS
    P.update(mw, did, lambda conf: None, background=False, fsrs=True)
    got = _first_answers(cid)
    put("steps.fsrs", got)
    check("FSRS: new question 1 / 3 / 5 days, easy by FSRS", got[:3] == [1, 3, 5] and got[3] >= 5, got)
    lapse = _days_of(col._backend.get_scheduling_states(rc).again)
    check("FSRS: forgotten question after 3 days", lapse == 3, lapse)
    P.update(mw, did, lambda conf: None, background=False, fsrs=False)
    FX["steps_deck"] = did


@step(1200)
def s16_my_schedule_open():
    MS = sl("schedule.mysched")
    d = MS.open_my_schedule(mw, FX["steps_deck"])
    KEEP.append(d)
    FX["ms"] = d
    check("my schedule reads days mode", d.mode_days.isChecked() and d.again.value() == 1 and d.good.value() == 5,
          (d.mode_days.isChecked(), d.again.value(), d.good.value()))
    check("my schedule reads lapse days", d.lapse_days_rb.isChecked() and d.lapse.value() == 3)
    put("ms.preview_days", d.preview_lines())


@step(600)
def s17_my_schedule_shots():
    d = FX["ms"]
    shot(d, "my_schedule_intervals")
    d.tabs.setCurrentIndex(1)
    shot(d, "my_schedule_days")
    d.tabs.setCurrentIndex(0)
    d.apply_preset(0)  # צפוף
    check("preset צפוף", (d.again.value(), d.good.value(), d.easy.value(), d.lapse.value()) == (1, 3, 5, 1))
    put("ms.preview_tight", d.preview_lines())
    check("preview names each button", "קשה ← מחרתיים" in d.preview_lines()[0], d.preview_lines()[0])
    d.save()


@step(1500)
def s18_my_schedule_saved():
    P = sl("schedule.presets")
    conf = P.current_config(FX["steps_deck"])
    check("saved: steps 1d 3d", list(conf.learn_steps) == [1440.0, 4320.0], list(conf.learn_steps))
    check("saved: relearn 1d", list(conf.relearn_steps) == [1440.0], list(conf.relearn_steps))
    check("saved: max interval half a year", conf.maximum_review_interval == 180, conf.maximum_review_interval)
    # opening and saving without touching the steps keeps them as they are (minutes here)
    MS = sl("schedule.mysched")
    did = FX["d2"]
    before = list(P.current_config(did).learn_steps)
    d = MS.open_my_schedule(mw, did)
    check("minutes mode read", d.mode_min.isChecked() and d.min_steps.text() == "1m 10m", d.min_steps.text())
    if d.scope and d.scope.shared:
        d.scope.all.setChecked(True)
    d.save()
    FX["d2_steps"] = before


@step(1500)
def s19_untouched_save():
    P = sl("schedule.presets")
    check("save without touching steps keeps them", list(P.current_config(FX["d2"]).learn_steps) == FX["d2_steps"])


@step(1200)
def s19b_all_decks_open():
    MS = sl("schedule.mysched")
    d = MS.open_my_schedule(mw)
    KEEP.append(d)
    check("my schedule: all decks is the default", d.all_rb.isChecked() and not d.deck.isEnabled())
    check("my schedule: no shared-preset question for all decks", d.scope is None and d.save_btn.isEnabled())
    put("ms.all_info", d.preset_info.text())
    d.apply_preset(1)  # רגיל
    shot(d, "my_schedule_all")
    d.save()


@step(1500)
def s19c_all_decks_saved():
    data = mw.col.decks.get_deck_configs_for_update(FX["d1"])
    got = [(c.config.name, list(c.config.config.learn_steps), list(c.config.config.relearn_steps),
            c.config.config.maximum_review_interval) for c in data.all_config]
    put("ms.all_saved", got)
    check("all decks: every preset got the same schedule",
          all(x[1:] == ([1440.0, 7200.0], [4320.0], 365) for x in got) and len(got) > 1, got)


@step(800)
def s19d_settings_window():
    ST = sl("core.settings")
    C = sl("core.config")
    d = ST.open_settings()
    KEEP.append(d)
    page = dict(d.pages)["חלקי התוסף"].page
    check("settings: a switch for each part", set(page.boxes) >= {"schedule_enabled", "places_enabled"},
          list(page.boxes))
    shot(d, "settings_parts")
    page.boxes["places_enabled"].setChecked(False)
    page.save()
    check("settings: switching a part off is saved", C.cfg("places_enabled") is False)
    C.set_cfg("places_enabled", True)
    d.close()
    check("settings in the menu", "⚙  הגדרות התוסף…" in sl("core.menu").labels())


@step(3000)
def s20_memory_dialog():
    M = sl("schedule.memory")
    d = M.open_memory(mw, FX["d1"])
    KEEP.append(d)
    FX["mem"] = d


@step(500)
def s21_memory_saved():
    d = FX["mem"]
    shot(d, "memory_dialog")
    prices = [p.text() for p in d.picker._prices.values()]
    put("memory.prices_shape", [bool(re.search(r"חזר|אין שאלות", p)) for p in prices])
    check("memory prices computed", all(p and p != "מחשב…" for p in prices), prices)
    check("save waits for a scope choice", not d.ok.isEnabled() if d.scope.shared else d.ok.isEnabled())
    d.picker._radios["exam"].setChecked(True)
    if d.scope.shared:
        d.scope.this.setChecked(True)
    d.save()


@step(1500)
def s22_memory_check():
    P = sl("schedule.presets")
    data = mw.col.decks.get_deck_configs_for_update(FX["d1"])
    cur = P.current_of(data)
    check("memory goal saved in an own preset", abs(cur.config.config.desired_retention - 0.95) < 1e-6
          and cur.use_count == 1, (cur.config.name, cur.config.config.desired_retention, cur.use_count))


@step(800)
def s23_small_windows():
    V = sl("schedule.vacations")
    E = sl("schedule.examdate")
    v = V.open_vacations(mw)
    KEEP.append(v)
    v.preset("בין הזמנים – ניסן", (1, 1), (1, 29))
    v.add()
    put("vacations.list", [v.list.item(i).text() for i in range(v.list.count())])
    shot(v, "vacations")
    check("vacation added to list", v.list.count() == 2, v.list.count())
    v.reject()
    e = E.open_exam_date(mw, FX["d1"])
    KEEP.append(e)
    put("examdate.result", e.result.text())
    shot(e, "exam_date")
    check("exam date window result line", "שאלות" in e.result.text() or "עוד" in e.result.text(), e.result.text())
    e.reject()


@step()
def s24_freeze():
    MV = sl("schedule.moves")
    C = sl("core.config")
    day = sl("core.day")
    col = mw.col
    C.set_cfg("off_day_mode", "freeze")
    t = day.today()
    last = t - dt.timedelta(days=8)  # a week back: one Shabbat passed
    col.set_config(MV.FREEZE_KEY, last.isoformat())
    OD = sl("schedule.offdays")
    k = sum(1 for i in range(1, 8) if OD.is_off_day(last + dt.timedelta(days=i)))
    cid = col.db.scalar("select id from cards where queue = 2 and odid = 0 order by due desc limit 1")
    due0 = col.get_card(cid).due
    n = MV.freeze_on_open(background=False)
    check("freeze: reviews moved forward by the days off", n > 0 and col.get_card(cid).due == due0 + k, (n, k))
    check("freeze: marker set to today", col.get_config(MV.FREEZE_KEY) == t.isoformat())
    C.set_cfg("off_day_mode", "before")


@step()
def s25_backlog():
    MV = sl("schedule.moves")
    col = mw.col
    ids = [c for c in FX["cids"][:6]]
    for i, cid in enumerate(ids):
        col.db.execute("update cards set queue = 2, type = 2, ivl = ?, due = ? where id = ?", 5 + i, col.sched.today - 3 - i, cid)
    groups, target, n = MV.spread_backlog_plan(3)
    put("backlog.plan", [[o, len(g)] for o, g in groups])
    check("backlog spread over 3 study days", n == 3 and sum(len(g) for _o, g in groups) == len(MV.backlog()))


@step()
def s26_errors_after_stage2():
    log = sl("core.errors").read_log()
    put("log.stage2", log)
    check("no errors logged by the schedule part", log.strip() == "", log[:400])
