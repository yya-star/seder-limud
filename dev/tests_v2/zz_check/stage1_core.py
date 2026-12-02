"""The checks of stage 1: core. (2.0.54: one file per stage – the order of the files is the order of the steps,
see __init__.py.)"""

from .common import *  # noqa: F401,F403


# ---------------------------------------------------------------- stage 1: core


@step()
def s01_loaded():
    meta = mw.addonManager.addonMeta(MOD)
    check("add-on is enabled", meta.get("disabled") is not True)
    check("add-on module imported", MOD in sys.modules)
    errs = sl("core.errors")
    put("core.log_at_start", errs.read_log())
    check("no errors logged at start-up", errs.read_log().strip() == "", errs.read_log()[:300])
    check("no missing hooks", sl("core.hooks").missing == [], sl("core.hooks").missing)
    put("core.hooks_connected", sorted(sl("core.hooks").connected))


@step()
def s02_menu():
    labels = sl("core.menu").labels()
    put("core.menu", labels)
    check("menu exists with diagnostics", "אבחון: יומן תקלות…" in labels, labels)
    titles = [a.text() for a in mw.form.menubar.actions()]
    put("core.menubar", titles)
    check("menu is in the menu bar", sl("core.menu").TITLE in titles, titles)


@step()
def s03_config():
    config = sl("core.config")
    check("migration ran", config.cfg("config_version") == config.CONFIG_VERSION, config.cfg("config_version"))
    check("default read", config.cfg("rtl") is True)
    # the cache: a direct write through Anki is not seen until the cache is refreshed …
    conf = mw.addonManager.getConfig(MOD)
    conf["rtl"] = False
    mw.addonManager.writeConfig(MOD, conf)
    check("cache holds until refreshed", config.cfg("rtl") is True)
    config._changed()
    check("refresh reads the new value", config.cfg("rtl") is False)
    # … and set_cfg refreshes by itself, and tells listeners
    calls = []
    config.on_change(lambda: calls.append(1))
    config.set_cfg("rtl", True)
    check("set_cfg is seen at once", config.cfg("rtl") is True)
    check("listeners are told", calls == [1], calls)
    # lists come back as copies
    config.register({"zz_test_list": [1, 2]})
    lst = config.cfg("zz_test_list")
    lst.append(3)
    check("cfg returns a copy of lists", config.cfg("zz_test_list") == [1, 2])
    errs = sl("core.errors")
    before = errs.read_log()
    check("unknown key returns None", config.cfg("no_such_setting_zz") is None)
    check("unknown key is logged", "no_such_setting_zz" in errs.read_log() and "no_such_setting_zz" not in before)
    if FX.get("upgrade"):
        check("upgrade: old 1.x settings kept", config.cfg("daily_goal_from_1x") == 41,
              mw.addonManager.getConfig(MOD))


@step()
def s04_errors():
    errs = sl("core.errors")
    errs.clear_log()

    @errs.guard("zz guard test", default="fallback")
    def bad():
        return {}["x"]

    check("guard returns default", bad() == "fallback")
    bad()
    log = errs.read_log()
    check("guard logs once per session", log.count("zz guard test") == 1, log)
    with errs.guarded("zz block test"):
        raise ValueError("boom")
    check("guarded block logs", "zz block test  ValueError: boom" in errs.read_log())
    check("session count", errs.session_count() == 2, errs.session_count())
    errs.clear_log()


@step()
def s05_hooks():
    hooks = sl("core.hooks")
    errs = sl("core.errors")
    from aqt import gui_hooks as gh

    # a filter that crashes must pass its input through unchanged
    hooks.filter("card_will_show", lambda text, card, kind: 1 / 0, "zz filter test")
    hooks.on("zz_no_such_hook", lambda: None)
    out = gh.card_will_show("<b>hi</b>", None, "zzTest")
    check("crashing filter passes text through", out == "<b>hi</b>", out)
    check("crashing filter is logged", "zz filter test" in errs.read_log())
    check("missing hook is recorded", "zz_no_such_hook" in hooks.missing)
    gh.card_will_show._hooks.pop()  # remove the test filter
    hooks.missing.remove("zz_no_such_hook")
    errs.clear_log()


@step()
def s06_day():
    day = sl("core.day")
    col = mw.col
    t = day.today()
    check("offset of today is 0", day.offset_of(t) == 0)
    check("date_of(3) - today = 3", (day.date_of(3) - t).days == 3)
    # Anki's own idea of "today" as a date (sched.today counts days since collection creation)
    crt = dt.date.fromtimestamp(col.crt + 12 * 3600)
    check("today agrees with Anki's day number", (t - crt).days == col.sched.today,
          f"{t} {crt} {col.sched.today}")
    # answers per day: 3 today, 2 two days ago, plus a manual reschedule (ease 0) today
    cut = day.cutoff()
    nid = col.add_note(_note(col), col.decks.id("zz"))  # noqa
    cid = col.db.scalar("select id from cards order by id desc limit 1")
    rows = [(cut - 3600, 3), (cut - 7200, 1), (cut - 7300, 4), (cut - 2 * 86400 - 100, 3),
            (cut - 2 * 86400 - 200, 2), (cut - 3700, 0)]
    for i, (secs, ease) in enumerate(rows):
        col.db.execute("insert into revlog values (?,?,?,?,?,?,?,?,?)",
                       secs * 1000 + i, cid, -1, ease, 1, 0, 2500, 1000, 1)
    by = day.reviews_by_day(t - dt.timedelta(days=6), t)
    put("core.reviews_by_day", {k.isoformat(): v for k, v in sorted(by.items())})
    check("answers today (ease 0 not counted)", by.get(t) == 3, by)
    check("answers two days ago", by.get(t - dt.timedelta(days=2)) == 2, by)
    check("days without answers are absent", t - dt.timedelta(days=1) not in by, by)
    check("future range is empty", day.reviews_by_day(t + dt.timedelta(days=1), t + dt.timedelta(days=5)) == {})


@step(800)
def s07_diagnostics():
    diag = sl("core.diagnostics")
    rep = diag.report()
    put("core.report_head", rep.splitlines()[0].split(" · ")[0])
    check("report has version", "גרסה \u20662." in rep, rep[:100])
    check("report has Anki version", "אנקי \u206626" in rep, rep[:100])
    errs = sl("core.errors")
    with errs.guarded("zz shown in window"):
        raise KeyError("demo")
    d = diag.open_dialog()
    KEEP.append(d)
    FX["diag"] = d


@step()
def s08_diag_shot():
    d = FX["diag"]
    shot(d, "diagnostics")
    check("diagnostics window is right-to-left", d.layoutDirection() == Qt.LayoutDirection.RightToLeft)
    check("diagnostics shows the log", "zz shown in window" in d.findChildren(QPlainTextEdit)[0].toPlainText())
    d.close()
    sl("core.errors").clear_log()
