"""The checks of stage 8: backup, import, export. (2.0.54: one file per stage – the order of the files is the order of the steps,
see __init__.py.)"""

from .common import *  # noqa: F401,F403


# ---------------------------------------------------------------- stage 8: backup, import, export, בור סוד

@step(500)
def b01_kl_import():
    sys.path.insert(0, os.path.dirname(__file__))
    import kl_fixture

    D = sl("data.dialogs")
    path = kl_fixture.make(os.path.join(OUT, "מסד_לא_אשכח.sqlite"))
    FX["kl_path"] = path
    st = D.import_kl(path, deck="קל לזכור", ask=False)
    put("kl.stats", st)
    check("קל לזכור: 3 questions, 4 reviews", st and st["added"] == 3 and st["reviews"] == 4, st)
    check("קל לזכור: placed in the tree", st and st["placed"] >= 1, st)
    check("קל לזכור: not active → suspended, never asked → new", st and st["suspended"] == 1 and st["new"] == 1, st)
    col = mw.col
    nids = col.find_notes('"tag:קל_לזכור"')
    tags_all = " ".join(" ".join(col.get_note(n).tags) for n in nids)
    check("קל לזכור: place tag in יורה דעה פ״ז", "מקום::shulchan_arukh_yoreh_de_ah::87" in tags_all, tags_all[:200])
    n1 = [col.get_note(n) for n in nids if "כמה" in col.get_note(n).fields[0]]
    check("קל לזכור: rich text and the hint in הערה", n1 and n1[0].fields[0] == "<b>כמה</b> אבות מלאכות?"
          and "רמז" in n1[0].fields[2], n1 and n1[0].fields)
    c = n1[0].cards()[0] if n1 else None
    check("קל לזכור: the card got its history and next review", c is not None and c.type == 2 and c.queue == 2
          and col.db.scalar("select count() from revlog where cid = ?", c.id) == 3, c and (c.type, c.queue))
    again = D.import_kl(path, deck="קל לזכור", ask=False)
    check("קל לזכור: importing again doubles nothing", again and again["added"] == 0 and again["skipped"] == 3, again)
    notes, revs = D.undo_kl(ask=False)
    check("קל לזכור: undo removes the questions and their reviews", notes == 3 and revs == 4
          and not col.find_notes('"tag:קל_לזכור"'), (notes, revs))


@step(800)
def b02_export():
    D = sl("data.dialogs")
    dlg = D.ExportDialog(mw, FX["d1"])
    FX["export_dlg"] = dlg
    dlg.d.show()
    path = os.path.join(OUT, "ייצוא.docx")
    n = dlg.write(path)
    with zipfile.ZipFile(path) as z:
        xml = z.read("word/document.xml").decode("utf-8")
    check("export Word: the deck's questions with answers", n >= 16 and "שאלה 1" in xml and "יחלוקו 1" in xml, n)
    dlg.fmt.setCurrentIndex(1)
    pdf = os.path.join(OUT, "ייצוא.pdf")
    n2 = dlg.write(pdf)
    with open(pdf, "rb") as f:
        head = f.read(5)
    check("export PDF: a real PDF", head == b"%PDF-" and os.path.getsize(pdf) > 3000 and n2 == n, (head, n2))
    dlg.fmt.setCurrentIndex(0)
    dlg.by_place.setChecked(True)
    path2 = os.path.join(OUT, "ייצוא_לפי_מקום.docx")
    dlg.write(path2)
    with zipfile.ZipFile(path2) as z:
        xml2 = z.read("word/document.xml").decode("utf-8")
    check("export by places: book and siman headings", "יורה דעה" in xml2 and "פ״ז" in xml2, xml2[:0])
    dlg.by_deck.setChecked(True)
    shot(dlg.d, "export_dialog")


@step(500)
def b03_folder_import():
    FX["export_dlg"].d.reject()
    from anki.collection import DeckIdLimit, ExportAnkiPackageOptions

    col = mw.col
    folder = os.path.join(OUT, "חפיסות")
    os.makedirs(folder, exist_ok=True)
    made = []
    for name in ("מקור א", "מקור ב"):
        did = col.decks.id(f"לייבוא::{name}")
        for i in range(2):
            n = col.new_note(_model(col))
            n.fields[0] = f"{name} שאלה {i}"
            n.fields[1] = "תשובה"
            col.add_note(n, did)
        p = os.path.join(folder, f"{name}.apkg")
        col.export_anki_package(out_path=p, options=ExportAnkiPackageOptions(with_scheduling=False, with_deck_configs=False,
                                with_media=False, legacy=False), limit=DeckIdLimit(did))
        made.append(p)
    col.decks.remove([col.decks.id_for_name("לייבוא")])
    FI = sl("data.folderimport")
    check("folder import: the files found", len(FI.find_packages(folder, True)) == 2)
    r1 = FI.import_files(col, made[:1], False, False, "מבחנים בלבד")
    r2 = FI.import_files(col, made[1:], True, False, "מבחנים בלבד")
    check("folder import: into study", r1["files"][0][1] == 2 and col.decks.id_for_name("לייבוא::מקור א"), r1)
    check("folder import: into exams only", r2["moved"] == 2 and col.decks.id_for_name("מבחנים בלבד::לייבוא::מקור ב")
          and not col.decks.id_for_name("לייבוא::מקור ב"), r2)
    dlg = sl("data.dialogs").FolderImportDialog(mw)
    dlg.folder.setText(folder)
    check("folder import window counts the files", "2" in dlg.found.text(), dlg.found.text())
    shot(dlg.d, "folder_import")
    dlg.d.reject()


@step(4500)
def b04_daily_copy():
    B = sl("data.backup")
    conf = sl("core.config")
    conf.set_cfg("daily_copy_folder", os.path.join(OUT, "העתקים"))
    mw.create_backup_now()
    QTimer.singleShot(3000, lambda: FX.__setitem__("daily", B.daily_copy(force=True)))


@step(6000)
def b05_full_backup():
    d = FX.get("daily")
    check("daily copy outside Anki's folder, checked", d and os.path.exists(d) and "העתק יומי סדר לימוד" in d, d)
    B = sl("data.backup")
    os.makedirs(os.path.join(OUT, "גיבוי"), exist_ok=True)
    sl("core.config").set_cfg("backup_folder", os.path.join(OUT, "גיבוי"))
    B.backup_now(mw, on_done=lambda p: FX.__setitem__("full", p))


@step(6000)
def b06_full_check():
    p = FX.get("full")
    check("full backup: one file with everything, collection back", p and os.path.exists(p) and mw.col is not None, p)
    # (2.0.28) each backup has its own side files: <backup>.exam_history.json
    check("full backup: the exam history next to it (its own file)", bool(p) and os.path.exists(p + ".exam_history.json"), p)
    if p:
        sl("data.backup").merge(p, mw, on_done=lambda out: FX.__setitem__("merged", out))


@step(5000)
def b07_merge_check():
    out = FX.get("merged")
    log = out.log if out is not None else None
    check("restore by merging: nothing doubled", log is not None and len(log.new) == 0, log and len(log.new))
    dlg = sl("data.dialogs").RestoreDialog(mw)
    FX["restore"] = dlg
    check("restore window lists the backups", dlg.list.count() >= 2 and dlg.path() is not None, dlg.list.count())
    shot(dlg.d, "restore_dialog")
    dlg.d.reject()
    d = sl("core.settings").open_settings("גיבוי")
    check("settings: the backup tab", d.tabs.tabText(d.tabs.currentIndex()) == "גיבוי")
    shot(d, "settings_backup")
    d.reject()


@step(800)
def b08_borsod():
    BS = sl("data.borsod")
    conf = sl("core.config")
    keep = {k: conf.cfg(k) for k in ("study_days", "skip_yomtov", "diaspora", "home_look", "theme_preset", "review_badge")}
    lines = BS.apply({"avoid_weekdays": [4, 5], "avoid_yom_tov": True, "yom_tov_diaspora": True, "review_badge": True,
                      "exams": [{"id": 77, "book": "shulchan_arukh_yoreh_de_ah", "from": "87", "to": "92",
                                 "date": "2099-01-01", "label": "יו״ד פ״ז–צ״ב"}]})
    check("בור סוד settings: study days and yom tov", conf.cfg("study_days") == [0, 1, 2, 3, 6] and conf.cfg("diaspora") is True,
          conf.cfg("study_days"))
    check("בור סוד settings: his range exams", any(e.get("id") == 77 for e in mw.col.get_config("sederLimudPlaceExams", [])))
    check("בור סוד settings: the look", conf.cfg("home_look") == "borsod" and any("בור סוד" in x for x in lines))
    conf.set_many(keep)
    mw.col.set_config("sederLimudPlaceExams", [e for e in mw.col.get_config("sederLimudPlaceExams", []) if e.get("id") != 77])
    labels = sl("core.menu").labels()
    for item in ("גיבוי מלא עכשיו", "שחזור מגיבוי", "ייבוא מ\"קל לזכור\"", "ייצוא ל-Word / PDF", "העברת ההגדרות מבור סוד"):
        check(f"menu: {item}", any(item in x for x in labels), labels[-12:])
    log = sl("core.errors").read_log()
    check("no errors logged by backup / import / export", log.strip() == "", log[:500])
