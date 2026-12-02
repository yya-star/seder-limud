"""Tests that don't need Anki: pure functions and the settings files.
usage: python3 -I unit.py <addon_dir>"""
import datetime as dt
import importlib.util
import json
import os
import re
import sys
import types

ADDON = os.path.abspath(sys.argv[1])
# load the add-on's subpackages without running its __init__ (that needs a running Anki)
pkg = types.ModuleType("seder_limud")
pkg.__path__ = [ADDON]
sys.modules["seder_limud"] = pkg

from seder_limud.core import config, day  # noqa: E402

FAILS = []


def check(name, cond):
    print(("ok   " if cond else "FAIL ") + name)
    if not cond:
        FAILS.append(name)


# ---- day: Anki day cutoff at 04:00 local
cut = int(dt.datetime(2026, 11, 27, 4, 0).timestamp())
check("today before cutoff", day.today_at(cut) == dt.date(2026, 11, 26))
s, e = day.bounds_at(cut, dt.date(2026, 11, 26))
check("bounds of today", (s, e) == ((cut - 86400) * 1000, cut * 1000))
s, e = day.bounds_at(cut, dt.date(2026, 11, 20), dt.date(2026, 11, 26))
check("bounds of a week", (e - s) == 7 * 86400 * 1000 and e == cut * 1000)
# DST: Israel moves the clock on 2026-10-25; the day must still be right
cut2 = int(dt.datetime(2026, 10, 26, 4, 0).timestamp())
check("today across DST", day.today_at(cut2) == dt.date(2026, 10, 25))

# ---- migrations
old = {"replace_home": True, "daily_goal": 40}
new = config.migrate_dict(old)
check("migration keeps old keys", new["daily_goal"] == 40 and new["replace_home"] is True)
check("migration sets version", new["config_version"] == config.CONFIG_VERSION)
check("migration is idempotent", config.migrate_dict(new) == new)
check("migration doesn't change its input", "config_version" not in old)

# ---- stage 2: the Hebrew calendar against pyluach, every day 1990–2060
sub = types.ModuleType("seder_limud.schedule")
sub.__path__ = [os.path.join(ADDON, "schedule")]
sys.modules["seder_limud.schedule"] = sub
from seder_limud.schedule import hebcal as H, offdays as OD, moves as MV  # noqa: E402

try:
    from pyluach import dates as PL
except ImportError:
    PL = None
if PL is None:
    print("skip pyluach (pip install pyluach)")
else:
    bad_date = bad_yt = 0
    d = dt.date(1990, 1, 1)
    while d <= dt.date(2060, 12, 31):
        h = PL.GregorianDate(d.year, d.month, d.day).to_heb()
        if H.from_date(d) != (h.year, h.month, h.day) or H.to_date(h.year, h.month, h.day) != d:
            bad_date += 1
        for israel in (True, False):
            want = h.festival(israel=israel, include_working_days=False) is not None
            if H.is_yom_tov(d, diaspora=not israel) != want:
                bad_yt += 1
        d += dt.timedelta(days=1)
    check(f"hebrew dates = pyluach ({bad_date} wrong)", bad_date == 0)
    check(f"yom tov = pyluach, Israel and diaspora ({bad_yt} wrong)", bad_yt == 0)
check("gematria", [H.gematria(n) for n in (1, 15, 16, 30, 5787)] == ["א׳", "ט״ו", "ט״ז", "ל׳", "תשפ״ז"])
check("hebrew text", H.hebrew_text(dt.date(2026, 11, 26), weekday=True) == "יום ה׳, ט״ז כסלו תשפ״ז")
check("leap year months", [n for _m, n in H.months_of_year(5787)][5:7] == ["אדר א׳", "אדר ב׳"])
check("yom tov names", H.yom_tov(dt.date(2027, 4, 22))[1] == "פסח" and
      H.yom_tov(dt.date(2026, 10, 3))[1] == "שמיני עצרת – שמחת תורה")

# ---- days off
t = dt.date(2026, 11, 26)  # Thursday
vac = [{"start": "2027-04-01", "end": "2027-04-10", "yearly": False, "name": "בדיקה"},
       ["2026-12-01", "2026-12-02"],  # the old [start, end] form
       {"start": "2026-03-03", "end": "2026-03-03", "yearly": True, "name": "פורים"}]  # 14 Adar 5786
od = OD.OffDays([0, 1, 2, 3, 4, 6], True, False, vac, t)
check("shabbat is off", od.reason(dt.date(2026, 11, 28)) == "שבת")
check("friday is a study day", not od.is_off(dt.date(2026, 11, 27)))
check("vacation by name", od.reason(dt.date(2027, 4, 5)) == "בדיקה")
check("old-form vacation", od.reason(dt.date(2026, 12, 2)) == "חופשה")
check("yom tov wins over shabbat", od.reason(dt.date(2027, 4, 22)) == "פסח")
# a yearly vacation on 14 Adar (ordinary year) falls on 14 Adar II in a leap year (5787)
purim_5787 = H.to_date(5787, 13, 14)
check(f"yearly Adar → Adar II in a leap year ({purim_5787})", od.reason(purim_5787) == "פורים")
check("easy days (Monday first, shabbat 0)", od.easy_days() == [1, 1, 1, 1, 1, 0, 1])
check("study offsets skip shabbat", od.study_offsets(t, 0, 3) == [0, 1, 3])

# ---- planning
off = {2, 9}  # two Shabbatot
check("moves before", MV.plan_moves([2, 3, 9], lambda o: o in off, "before") == [(2, 1), (9, 8)])
check("moves after", MV.plan_moves([2, 9], lambda o: o in off, "after") == [(2, 3), (9, 10)])
check("moves before today go after", MV.plan_moves([0], lambda o: o in {0}, "before") == [(0, 1)])
rows = [(1, 90, 10), (2, 95, 2), (3, 99, 50), (4, 80, 100)]  # (id, due, ivl); today = 100
groups, target = MV.plan_spread(rows, 100, [0, 1], {0: 1, 1: 0})
check(f"spread: most at risk first, even ({groups}, {target})",
      groups == [(0, [2, 1]), (1, [4, 3])] and target == 3)
check("freeze", MV.plan_freeze([(1, 99), (2, 103)], 100, 2) == {1: [1], 5: [2]})

# ---- "התזמון שלי" (the real package now – its __init__ registers its settings)
del sys.modules["seder_limud.schedule"]
from seder_limud.schedule import mysched as MS  # noqa: E402

D = 1440.0
check("day steps", MS.day_steps([1 * D, 5 * D]) == (1, 5) and MS.day_steps([1.0, 10.0]) is None
      and MS.day_steps([5 * D, 1 * D]) is None and MS.day_steps([1 * D]) is None)
check("lapse days", MS.lapse_days([3 * D]) == 3 and MS.lapse_days([10.0]) == 0)
check("parse steps", MS.parse_steps("1m 10m 1d") == [1.0, 10.0, D] and MS.parse_steps("x") is None)
check("steps text round trip", MS.steps_text(MS.parse_steps("1m 10m 2d 1h")) == "1m 10m 2d 1h")
check("first answers (bor sod defaults)", MS.first_answers(1, 5, 8, False)
      == [("שוב", "מחר"), ("קשה", "3 ימים"), ("טוב", "5 ימים"), ("קל", "8 ימים")])
check("first answers with FSRS", MS.first_answers(1, 5, 8, True)[3] == ("קל", "לפי FSRS"))

# ---- settings files agree with the code
# ---- the study screen: finding fields on the card, Anki's interval text
fields = importlib.import_module("seder_limud.review.fields")
info = importlib.import_module("seder_limud.review.info")
card = '<style>.card{}</style><div class="x">שנים אוחזין</div><hr id=answer>יחלוקו<img src="שנים.png">'
w = fields.wrap(card, ["שנים אוחזין", "יחלוקו", "שנים"])
check("fields: question and answer wrapped", 'data-f="0">שנים אוחזין<' in w and 'data-f="1">יחלוקו<' in w)
check("fields: never inside a tag or inside another field", 'data-f="2"' not in w)
w2 = fields.wrap("<div>אב</div><div>אבג</div>", ["אבג", "אב"])
check("fields: longer field first, short one finds its own place", 'data-f="0">אבג' in w2 and 'data-f="1">אב<' in w2)
check("fields: block content gets a div", fields.wrap("<p>א</p><div>ב</div>x", ["<div>ב</div>x"]).count('<div class="slr-f"') == 1)
check("fields: sound fields left alone", "slr-f" not in fields.wrap("[sound:a.mp3]", ["[sound:a.mp3]"]))
check("interval text: space added", info.fix_spacing("\u20683\u2069ימים") == "\u20683\u2069 ימים")
check("interval text: 1 day", info.fix_spacing("\u20681\u2069 ימים") == "יום אחד" and info.fix_spacing("11 ימים") == "11 ימים")

# ---- exams: the session (pure)
S = importlib.import_module("seder_limud.exams.session")
ex = S.Session(cids=[1, 2, 3], title="t", mode="exam")
ex.show_answer(); ex.grade(1.0); ex.next(); ex.show_answer(); ex.grade(0.5); ex.next(); ex.grade(0.0); ex.next()
sm = ex.summary()
check("exam: each question once, then done", ex.state == "done" and sm["total"] == 3)
check("exam: score 50% (1 + ½ + 0)", sm["score"] == 50.0 and sm["knew"] == 1 and sm["half"] == 1 and sm["bad"] == 1)
check("exam: missed = the half and the wrong", sm["missed"] == [2, 3])
pr = S.Session(cids=[1, 2, 3, 4, 5], title="t", mode="practice")
order = []
for _ in range(30):
    if pr.state == "done":
        break
    cid = pr.current; order.append(cid)
    pr.show_answer(); pr.grade(0.0 if cid == 1 and order.count(1) == 1 else 1.0); pr.next()
check("practice: a missed question comes back 3 later", order[:5] == [1, 2, 3, 4, 1] and pr.state == "done")
sp = pr.summary()
check("practice: summary", sp["first"] == 4 and sp["again"] == 1 and sp["all_known"] and sp["missed"] == [1])
check("practice: progress counts known", pr.progress() == (5, 5))
empty = S.Session(cids=[], title="t")
check("an empty session is done at once", empty.state == "done" and empty.summary()["total"] == 0)
check("grade labels", S.grade_label(96) == "מצוין!" and S.grade_label(40) == "צריך עוד חזרה")

# ---- stage 8: data (backup, "קל לזכור", export, settings from בור סוד)
import tempfile, zipfile, datetime as _dt
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "zz_check"))
import kl_fixture
KL = importlib.import_module("seder_limud.data.kl")
tmpd = tempfile.mkdtemp()
dbp = kl_fixture.make(os.path.join(tmpd, "מסד_לא_אשכח.sqlite"))
qs = KL.read(dbp)
q1 = next(q for q in qs if q["id"] == 1)
check("kl: three questions read, with history", len(qs) == 3 and len(q1["reviews"]) == 3)
check("kl: the place path from the tree", q1["path"] == ["שולחן ערוך", "יורה דעה", "סימן פז", "סעיף א'"])
check("kl: rich text → html", KL.xaml_to_html(q1["q"]) == "<b>כמה</b> אבות מלאכות?")
check("kl: place text", KL.place_text(q1["path"]) == "שולחן ערוך יורה דעה פז א'")
pl = KL.plan(qs, _dt.date(2025, 2, 10))
check("kl: a failed last review → 1 day", pl[1]["ivl"] == 1 and pl[1]["lapses"] == 1)
check("kl: never reviewed → new", pl[2]["due"] is None)
check("kl: a late question is spread from today", pl[1]["due"] >= _dt.date(2025, 2, 10) and pl[1].get("late"))
check("kl: same key for the same database", KL.db_key(dbp) == KL.db_key(dbp) == "250102162151")
BS = importlib.import_module("seder_limud.data.borsod")
ours, ex, lines = BS.plan({"avoid_weekdays": [5], "avoid_yom_tov": True, "yom_tov_diaspora": True, "review_badge": False,
                           "exams": [{"id": 1, "book": "b", "from": "1", "to": "2", "date": "2027-01-01", "label": "x"}, {"x": 1}]})
check("borsod: Saturday off → study days without 5", ours["study_days"] == [0, 1, 2, 3, 4, 6])
check("borsod: yom tov, diaspora, badge, look", ours["skip_yomtov"] and ours["diaspora"] and ours["review_badge"] is False
      and ours["home_look"] == "borsod")
check("borsod: only real range exams", len(ex) == 1 and any("שבת" in x for x in lines))
EX = importlib.import_module("seder_limud.data.export")
check("export: html to lines", EX.html_to_paras("<b>א</b><br>ב<br><div>ג&nbsp;ד</div><img src=x>") == ["א", "ב", "ג ד", "[תמונה]"])
BK = importlib.import_module("seder_limud.data.backup")
src = os.path.join(tmpd, "a.colpkg")
with zipfile.ZipFile(src, "w") as z:
    z.writestr("collection.anki21b", "x" * 1000)
fold = os.path.join(tmpd, "copies")
for day in ("2026-11-01", "2026-11-02", "2026-11-03"):
    BK.copy_job(src, fold, day, 2)
left = sorted(os.listdir(fold))
check("backup: daily copy checked and only the last ones kept", left == ["העתק יומי סדר לימוד 2026-11-02.colpkg",
                                                                       "העתק יומי סדר לימוד 2026-11-03.colpkg"])
check("backup: a broken copy fails the check", not BK.verify(src, dbp))
check("backup: exam history merged without doubles",
      len(BK.merge_history([{"date": "1", "deck": "a"}, {"date": "2", "deck": "a"}], [{"date": "1", "deck": "a"}])) == 2)
FI = importlib.import_module("seder_limud.data.folderimport")
os.makedirs(os.path.join(tmpd, "decks", "inner"))
for f in ("decks/a.apkg", "decks/inner/b.APKG", "decks/c.txt"):
    open(os.path.join(tmpd, f), "w").close()
check("folder import: finds .apkg files, also inside", len(FI.find_packages(os.path.join(tmpd, "decks"), True)) == 2
      and len(FI.find_packages(os.path.join(tmpd, "decks"), False)) == 1)

# ---- reading Mishnah the usual ways (pure variants)
LIBM = importlib.import_module("seder_limud.places.library")
check("mishnah variants", "משנה ברכות 1 2".replace("1", "א").replace("2", "ב") in LIBM.loose_variants("משניות ברכות פרק א משנה ב")
      and "משנה פאה א א" in LIBM.loose_variants("פאה א א") and "משנה ברכות א ב" in LIBM.loose_variants("משנה ברכות א:ב"))

# ---- Chromium's "unknown error" line on Windows is not shown as an error
DG = importlib.import_module("seder_limud.core.diagnostics")
check("chromium noise: the line alone is ignored", DG.is_chromium_noise("שגיאה לא מוכרת\n") and DG.is_chromium_noise("שגיאה לא מוכרת\nשגיאה לא מוכרת"))
check("chromium noise: a real error is still shown", not DG.is_chromium_noise("Traceback...\nשגיאה לא מוכרת") and not DG.is_chromium_noise(""))

# ---- quick add: a place column, already-there questions
QA = importlib.import_module("seder_limud.questions.quickadd")
fake = lambda t: ("b", "87:1", "label") if t == "יוד פז א" else None
items = QA.analyze(QA.parse("ש1 | ת1 | יוד פז א\nש2 | נ | ש | ש\nשאלה  קיימת – ת", "auto"), {QA.normal("שאלה קיימת")}, fake)
check("quick add: last part a place → the row's place", items[0]["place"] == ("b", "87:1", "label") and not items[0]["mc"])
check("quick add: three parts and more → multiple choice", items[1]["mc"] and items[1]["wrong"] == ["ש", "ש"])
check("quick add: an already-there question", items[2]["dup"] and not items[0]["dup"])

_txt = "@ יורה דעה פז\nכמה אבות מלאכות? – ל״ט\n1. מי סידר? | רבי #משנה\nכמה ימים? | ששה | שבעה | חמשה\nמה הראשונה?\nא. ברכות *\nב. שבת\n\nש: מי אומר?\nת: משנה\nט: ברכות\nמשפט עם [[מילה]]\nשורה בלי מפריד\nכמה אבות מלאכות? – ל״ט\n"
_it, _sk = QA.read(_txt, "auto", set(), lambda t: ("b", "87:1", "l") if t.strip() == "יורה דעה פז" else None)
check("quick add: 7 questions and 1 unread line", len(_it) == 7 and len(_sk) == 1)
check("quick add: header place goes to every line", all(i["place"] and i["place_from"] == "header" for i in _it[:5]))
check("quick add: tags and list marks", _it[1]["q"] == "מי סידר?" and _it[1]["tags"] == ["משנה"])
check("quick add: options on lines", _it[3]["a"] == "ברכות" and _it[3]["wrong"] == ["שבת"] and _it[3]["line"] == (4, 6))
check("quick add: labelled lines", _it[4]["a"] == "משנה" and _it[4]["wrong"] == ["ברכות"] and _it[4]["mc"])
check("quick add: cloze", _it[5]["cloze"] and QA.cloze_text("א [[ב]] ג [[ד]]") == "א {{c1::ב}} ג {{c2::ד}}")
check("quick add: a repeat inside the list", _it[6]["dup"] and _it[6]["dup_kind"] == "list")
_e = QA.edit(_txt, "auto", 1, "a", "שלוש").split("\n")
check("quick add: edit a cell rewrites its line", _e[2] == "מי סידר? | שלוש #משנה")
check("quick add: delete a row", "מי סידר" not in QA.edit(_txt, "auto", 1, "del", ""))
_w = QA.without(_txt, _it[:4])
check("quick add: text without the added lines", _w.startswith("@ יורה דעה פז\n\nש: מי אומר?") or "ברכות *" not in _w)
check("quick add: csv file", QA.from_file("a.csv", "שאלה,תשובה\nש,ת\n".encode()) == "שאלה | תשובה\nש | ת")

# ---- 2.0.7: the multiple-choice rating, Hebrew fields, the backup settings from 1.x
MCM = importlib.import_module("seder_limud.review.mc")
check("mc: right → טוב, wrong → שוב, nothing chosen → the user decides",
      MCM.ease_for("1") == 3 and MCM.ease_for("0") == 1 and MCM.ease_for("none") is None and MCM.ease_for("") is None)
RT = importlib.import_module("seder_limud.theme.rtl")
rows = ["hello\x1fworld", "abc\x1fשלום"]
check("rtl: a field with Hebrew in any sample note is wanted, one without is not",
      RT.wants_rtl(rows, 1) and not RT.wants_rtl(rows, 0) and not RT.wants_rtl(rows, 5) and not RT.wants_rtl([], 0))
CFGM = importlib.import_module("seder_limud.core.config")
m = CFGM.migrate_dict({"backup_auto_weekly": True, "daily_goal": 30})
check("migration: backup_auto_weekly (1.x) → backup_auto weekly", m.get("backup_auto") == "weekly" and "backup_auto_weekly" not in m
      and m["daily_goal"] == 30)
check("migration: switched off in 1.x stays off; a choice already made is kept",
      "backup_auto" not in CFGM.migrate_dict({"backup_auto_weekly": False})
      and CFGM.migrate_dict({"backup_auto_weekly": True, "backup_auto": "daily"})["backup_auto"] == "daily")
check("migration: the config is at the newest version", CFGM.migrate_dict({})["config_version"] == CFGM.CONFIG_VERSION >= 2)
m = CFGM.migrate_dict({"config_version": 3, "anki_tabs": list(CFGM.OLD_ANKI_TABS), "topbar_buttons": list(CFGM.OLD_TOPBAR)})
check("migration 2.0.10: the old four Anki tabs → the whole Anki menu; the old top bar → with רב ברירה",
      "anki_tabs" not in m and "topbar_buttons" not in m)
m = CFGM.migrate_dict({"config_version": 3, "anki_tabs": ["sync"], "topbar_buttons": ["add", "menu"]})
check("migration 2.0.10: a choice the user made is kept", m["anki_tabs"] == ["sync"] and m["topbar_buttons"] == ["add", "menu"])
m = CFGM.migrate_dict({"config_version": 5, "home_style": "library"})
check("migration 2.0.34: style library → the library start screen", m["start_view"] == "library")
m = CFGM.migrate_dict({"config_version": 5, "home_style": "focus", "start_view": "daily"})
check("migration 2.0.34: a start screen chosen apart is kept", m["start_view"] == "daily")
m = CFGM.migrate_dict({"config_version": 5, "home_style": "dashboard"})
check("migration 2.0.34: style dashboard keeps its side rail", m["home_layout"] == "rail")
check("migration 2.0.34: the default stays the default", "start_view" not in CFGM.migrate_dict({"config_version": 5}))

# ---- 2.0.10: the plan by a target date, the exam clock
PL = importlib.import_module("seder_limud.schedule.plan")
check("plan: new a day rounds up, nothing left = 0, no days left = all of them",
      PL.needed_per_day(100, 30) == 4 and PL.needed_per_day(90, 30) == 3 and PL.needed_per_day(0, 10) == 0
      and PL.needed_per_day(12, 0) == 12)
OD2 = importlib.import_module("seder_limud.schedule.offdays")
sunday = dt.date(2026, 11, 29)
od_fri_sat = OD2.OffDays([0, 1, 2, 3, 6], False, False, [], sunday)  # no Friday, no Shabbat
check("plan: study days count only the study days (Sunday to Shabbat without Friday and Shabbat = 5)",
      PL.study_days_until(sunday + dt.timedelta(days=6), sunday, od_fri_sat) == 5
      and PL.study_days_until(sunday - dt.timedelta(days=1), sunday, od_fri_sat) == 0)
try:
    EXP = importlib.import_module("seder_limud.home.pages.exam")
    check("exam clock: m:ss, and h:mm:ss after an hour",
          EXP._clock(5) == "0:05" and EXP._clock(125) == "2:05" and EXP._clock(3725) == "1:02:05" and EXP._clock(-3) == "0:00")
except ImportError as e:  # needs aqt
    print("skip exam clock (" + str(e) + ")")

# ---- 2.0.12: a source read from a field – extra words, other separators
LIBM = importlib.import_module("seder_limud.places.library")
lib2 = LIBM.Library(os.path.join(ADDON, "web", "trees"))
for text, want in [("יו\"ד,צב,ג", ("shulchan_arukh_yoreh_de_ah", "92:3")),
                   ("שו\"ע-או\"ח-א-ב", ("shulchan_arukh_orach_chayim", "1:2")),
                   ("ברכות/ב.", ("berakhot", "2a")),
                   ("מקור: משנה ברכות א:ב (וראה עוד)", ("mishnah_berakhot", "1:2")),
                   ("<b>מקור</b>: קידושין מא ע\"ב; ועיין תוס'", ("kiddushin", "41b"))]:
    h = lib2.find_source(text)
    check(f"source field: {text!r} → {want} (got {h and h[:2]})", h is not None and (h[0], h[1]) == want)
check("source field: no place, or only a book – nothing", lib2.find_source("סתם מילים") is None
      and lib2.find_source("שו\"ע או\"ח") is None)

# ---- 2.0.15: one undo step that never fails the action
UNDO = importlib.import_module("seder_limud.core.undo")


class _LostStepCol:
    def merge_undo_entries(self, pos):
        raise Exception("target undo op not found")


class _BrokenCol:
    def merge_undo_entries(self, pos):
        raise ValueError("something else")


check("undo: a lost step is noted, the action goes on (the fallback comes back)",
      UNDO.finish(_LostStepCol(), 5, fallback="changes") == "changes")
try:
    UNDO.finish(_BrokenCol(), 5)
    check("undo: other errors still show", False)
except ValueError:
    check("undo: other errors still show", True)

# ---- 2.0.18: a card's HTML inside the add-on's pages
HS = importlib.import_module("seder_limud.core.htmlsafe")
bad = ('<b>טוב</b><script>x()</script><img src="a.png" onerror="pycmd(1)"><a href="javascript:x()">ל</a>'
       '<button data-act="multi">לחץ</button><style>.top{display:none}</style><iframe src="x"></iframe>')
out = HS.clean(bad)
check("htmlsafe: scripts, handlers, javascript links, page buttons, styles and frames removed; the text stays",
      all(x not in out for x in ("script", "onerror", "javascript", "data-act", "<style", "iframe", "<button", "x()"))
      and "<b>טוב</b>" in out and 'src="a.png"' in out and "לחץ" in out and HS.unsafe(bad))
for ok in ('שלום<br><div style="color:red">א &amp; ב &lt;3</div>', '<ul><li>[sound:a.mp3]</li></ul>', '1 < 2'):
    check(f"htmlsafe: ordinary text is editable ({ok[:20]})", not HS.unsafe(ok))
check("htmlsafe: an exam's box keeps the style, not the script",
      "<style" in HS.clean(bad, keep_style=True) and "script" not in HS.clean(bad, keep_style=True))

# register every part's settings by importing the parts (their module level only registers)
init_src = open(os.path.join(ADDON, "__init__.py"), encoding="utf-8").read()
parts = json.loads(re.search(r"PARTS: list\[str\] = (\[.*?\])", init_src, re.S).group(1).replace("'", '"'))
importlib.import_module("seder_limud.core.shortcuts")  # registers the shortcut keys
for p in parts:
    mod = importlib.import_module(f"seder_limud.{p}")
    if mod.FEATURE.setting:
        config.register({mod.FEATURE.setting: getattr(mod.FEATURE, "on_by_default", True)})
cj = json.load(open(os.path.join(ADDON, "config.json"), encoding="utf-8"))
md = open(os.path.join(ADDON, "config.md"), encoding="utf-8").read()
check("config.json has every default: " + ",".join(sorted(set(config.DEFAULTS) - set(cj))) ,
      set(config.DEFAULTS) <= set(cj))
check("config.json has no unknown keys: " + ",".join(sorted(set(cj) - set(config.DEFAULTS))),
      set(cj) <= set(config.DEFAULTS))
check("config.json values = defaults", all(cj[k] == config.DEFAULTS[k] for k in cj if k in config.DEFAULTS))
undocumented = [k for k in cj if f"`{k}`" not in md]
check("config.md documents every key: " + ",".join(undocumented), not undocumented)

print(f"\n{len(FAILS)} failed")
sys.exit(1 if FAILS else 0)
