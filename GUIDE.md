# סדר לימוד 2 – איפה נמצא מה

מדריך קצר למי שרוצה לשנות משהו בתוסף (או לבקש שינוי ולדעת מה לבקש).

## כשרוצים לשנות…

| מה | איפה |
|---|---|
| איך דף הבית נראה: צבעים, גופנים, גדלים, ריווח, ארבעת המראות (שקט / בור סוד / קלף / כהה) | `home/web/home.css` – כל מראה הוא קבוצת צבעים בראש הקובץ |
| ערכה חדשה – במקום אחד: הצבעים, ומהם ה-CSS של דף הבית / מסך הלימוד / הסרגלים של אנקי וצבעי החלונות (2.0.51) | `theme/palettes.py` (`LOOKS`, `css`, `qt_presets`); נכנס דרך `home._on_content`, `review._on_content`, `theme/webchrome.py`, `home/bar.py` |
| צבעים אישיים (עשרה) ואזהרת ניגודיות | `theme/palette.py` (`SLOTS`, `style_vars`, `contrast`); במסך הלימוד – `review._own_colours` |
| הלשוניות של המראה (2.0.48): "מראה › כללי" (theme), "מראה › צבעים" (theme/palette.py), "מראה › עיצוב" (home/design_center.py), "מראה › מסך הלימוד" ו"לימוד" (`build_look` / `build` ב-`review/settings_tab.py`); שמות ישנים של לשוניות – `open_settings` | `core/settings.py`, `review/__init__.py` |
| **הסרגל האחד** (2.0.47): רשימת הפעולות האחת (`ACTIONS`), ציור הסרגל (`buttons_html`), "עוד" וקבוצות, הצגה בתוך הסרגל העליון של אנקי בכל המסכים (`on_toolbar_content`, `toolbar_host`), המספר של לימוד יומי (`refresh_count`) | `home/bar.py`; `home/web/bar.js` (בסרגל של אנקי); סוף `home/web/home.css` |
| תפריטי אנקי בכפתור בסרגל (`bar_anki_menus`): שורת התפריטים מתכווצת (לא מוסתרת), הכפתור פותח את התפריטים המקוריים | `home/anki_menus.py` (`sync`, `build_menu`, `restore`) |
| עורך הסרגל (לשונית "כפתורים ותפריטים"), עם תצוגה מקדימה אמיתית | `home/bar_editor.py` |
| המסגרת של דף הבית (הסרגל נלקח מ-`home/bar.py`) | `home/pages/frame.py` |
| עץ החפיסות ועץ הספרים בסרגל הצד | `home/pages/sidebar.py` |
| דף הסקירה: יעד, רצף, לוח עברי, מפת חום, ממתינות, מבחנים | `home/pages/dashboard.py` |
| דף חפיסה | `home/pages/deck.py` |
| דף שאלה (תצוגה ועריכה) | `home/pages/card.py` |
| דף מקום בספר | `home/pages/place.py` |
| הוספת שאלה (הכרטיס) | `home/pages/add.py` |
| חיפוש, "מה למדתי" | `home/pages/lists.py` |
| מאיפה באים המספרים בדף הבית | `home/data.py` |
| מה קורה כשלוחצים על כפתור בדף הבית | `home/cmds/` – קובץ לכל נושא: `navigate` (מעבר בין דפים), `sidebar`, `study`, `decks`, `cards`. כל פקודה היא פונקציה קטנה עם `@command("שם")` |
| הפעולות עצמן (לימוד יומי, חפיסה חדשה, הוספה, שמירת שדה, חפיסה לפי מקום) | `home/actions.py` |
| ההתנהגות בדפדפן של הדף | `home/web/home.js` – הבסיס (לחיצות, עצים, חיפוש, עריכת שאלה, גרירה); לפי נושא: `add.js` (הוספה, הוספה מהירה), `exam.js` (מבחן / תרגול / לימוד מותאם), `guide.js` (סיור, הסברים בריחוף). נושא מוסיף פעולות ל-`SL2.handlers` ו-hook ל-`SL2.onMain` |
| איזה דף מוצג כשאנקי מצייר מחדש (הדף שהיית בו, ברוכים הבאים) | `home/views.py` |
| מה דף הבית זוכר בין פתיחות | `home/state.py` (נשמר ב-`user_files/home_state.json`) |
| איך הכרטיס נראה בזמן לימוד (המראות, הגופן, שורת המידע, סרגל העריכה, חלונית "למה") | `review/web/review.css` |
| כפתורי התשובה (צבעים, גודל, המקש על הכפתור) | `review/web/bottom.css`; התיקון של "3ימים" / "יום אחד": `review/web/bottom.js` |
| המקש להוספת שאלה (Ctrl/Shift+Enter / Enter) | ההגדרה `add_save_key` (לשונית "קיצורים"); הטיפול במקש: `home/web/add.js` |
| עריכה על הכרטיס, החיצים (↑ תשובה, ← ↓ → דירוג) | `review/web/review.js` (בדפדפן), `review/__init__.py` (שמירה, כיבוי המקשים של אנקי בזמן הקלדה) |
| איך מוצאים את השדות בתוך הכרטיס | `review/fields.py` |
| שורת המידע מעל הכרטיס, "למה השאלה כאן?" | `review/info.py` |
| הלשונית "מסך הלימוד" בהגדרות | `review/settings_tab.py` |
| המראה המשותף לכל התוסף (4 המראות, ומה כל אחד קובע לחלונות) | `theme/looks.py` (`apply_look`, `QT`) |
| הסרגלים של אנקי עצמו (העליון והתחתון) במראה | `theme/web/chrome.css`, `theme/webchrome.py` |
| הסמלים (דף הבית והתפריט) | `core/icons.py` – `PATHS`; איזה סמל לאיזה פריט בתפריט: `MENU` |
| דף "ברוכים הבאים" (בחירת מראה בהתקנה ראשונה) | `home/pages/welcome.py` |
| הסיור בדף הבית, וההסברים בריחוף | `home/web/guide.js` – `TOUR` (השלבים והטקסטים); ההסברים = ה-`title` של כל כפתור |
| עמודת "מקום" בדפדפן | `places/column.py` |
| מבחן ותרגול: איך הדפים נראים (בחירה, השאלה, הסיכום, מרכז המבחנים) | `home/pages/exam.py`; העיצוב: סוף `home/web/home.css` |
| מה קורה בלחיצה במבחן (התחלה, תשובה, ציון, רב ברירה, חזרה על טעויות, תגית) | `home/cmds/exams.py` |
| חוקי המבחן והתרגול (ציון, מתי שאלה חוזרת בתרגול) | `exams/session.py` |
| אילו שאלות נכנסות למבחן (חפיסה, תגית, מקום, טעויות) | `exams/pick.py` |
| חפיסות למבחנים בלבד (העברה, החזרה, 0 ביום) | `exams/center.py` |
| היסטוריית המבחנים | `exams/history.py` (`user_files/exam_history.json`) |
| איך שאלה מוצגת במבחן (בלי הסקריפטים של הכרטיס; רב ברירה משלנו) | `exams/content.py` |
| סוגי השאלות של התוסף, ואילו שדות פתוחים בטופס ההוספה לכל סוג | `core/notetypes.py` (`OPEN_FIELDS`; 2.0.54 – הועבר מ-questions, הכתובת הישנה עובדת) |
| הוספה מהירה מרשימה (קריאת הפורמטים: שורה, אפשרויות בשורות, ש:/ת:/ט:, [[השלמה]], `@` מקום, #תגיות; שורות שלא הובנו; תיקון תא בטבלה וכתיבה חזרה לטקסט; קובץ; בניית השאלות) | `questions/quickadd.py` (טהור, נבדק ב-unit); הדף והטבלה: `home/pages/quick.py`; הפקודות quick-preview / quick-edit / quick-file / quick-add: `home/cmds/cards.py`; התיקון בתאים: `add.js` |
| העורך של אנקי בתוך דף הבית (במקום דף ההוספה) | `questions/addwindow.py` (`open_embedded`, `AddPanel` משותף עם החלון); הפקודה `add-editor`: `home/cmds/navigate.py`; המסגרת: `pages.embed_page`; ההגדרה `add_open_with` |
| התפריט "אנקי" ליד ⌂ דף הבית (הכפתורים של הסרגל העליון והתחתון של אנקי) | `home/anki_tabs.py`; ההגדרה `anki_tabs` |
| סגירת רמה בעץ (הקו הימני, `.lvl`), ⊟ סגירת כל העץ, רוחב הסרגל (`side_width` ב-state) | `LEVEL` ב-`home/pages/sidebar.py`, `side_width` / `.side-head` / `.side-resize` ב-`home/pages/frame.py`; `collapse-level`, `collapse-all`, הגרירה של הרוחב – home.js; הפקודות `deck-open`, `collapse-decks`, `side-width` – `home/cmds/sidebar.py` |
| גרירת שאלה לחפיסה בעץ | `.row.dropdeck` (sidebar.py), `DROP` ב-home.js, הפקודה `move-deck` ב-`home/cmds/cards.py` |
| עץ הספרים עד סימן / דף / פרק | `_unit_or_above` ו-`book_children_html` ב-`home/pages/sidebar.py` |
| השולחן ערוך עד הסעיפים (נטענים כשפותחים סימן; `books_tree_seifim`) | `seif_book`, `part_children_html` ב-sidebar.py; הפקודה `open-part`; `open-part` ב-home.js |
| עץ גדול (מעל 80 חפיסות) סגור בהתחלה; שאלות רק לחפיסה שעל המסך | `MANY_DECKS`, `shown` ב-`deck_tree_html`; `open_decks` / `closed_decks` ב-state; `loadShownCards` ב-home.js |
| מיון השאלות בסרגל (⇅) | `SORTS` ב-frame.py, `deck_cards(sort=…)` ב-data.py, הפקודה `side-sort` |
| חיפוש, ＋ חפיסה, ＋ שאלה מעל החפיסות | `.deckhead` ב-frame.py |
| שאלה נפתחת ישר לעריכה (`card_edit_direct`) | `default_mode` ב-`home/pages/card.py` |
| סגנונות דף הבית: רגיל / כמו בגרסה 1 / נקי / שולחן עבודה / לוח בקרה / ספרייה / מיקוד (`home_style`) | `HOME_STYLES` ב-`theme/__init__.py`; `style-…` על `#sl2` (frame.py); סוף home.css; `home/pages/designs.py`, `home/web/designs.css` |
| זיהוי מקום מתוך שדה, חיפוש גמיש | `Library.find_source` ב-`places/library.py` (טהור, נבדק ב-unit); החלון: `AssignDialog` ב-`places/dialogs.py` (`source_field`); העברה לחפיסה לפי המקום: האירועים `ensure_place_decks` / `move_to_place_decks` ב-`home/actions.py` |
| פיצול תפריט סדר לימוד לכמה תפריטים | `core/menu.py` (`MENUS`); ההגדרה `menu_layout` (split / single) |
| דף החפיסה (אריחים) | `home/pages/deck.py`; הסגנון: `home.css` |
| ימי לימוד, שבת, ימים טובים, חופשות | `schedule/offdays.py`, החלון: `schedule/vacations.py` |
| הזזת חזרות מימי חופש, פיזור, "כאילו לא היה" | `schedule/moves.py` |
| מבחן בתאריך (לחפיסה) | `schedule/examdate.py` |
| מטרת זכירה (FSRS) והמחיר שלה | `schedule/memory.py` |
| חלון "התזמון שלי" | `schedule/mysched.py` |
| שינוי הגדרות של אנקי (קבוצות הגדרות) | `schedule/presets.py` |
| הלוח העברי וימים טובים; בורר התאריך העברי | `core/hebcal.py`, `core/dates_ui.py` (2.0.54 – הועברו מ-schedule) |
| זיהוי מקום מטקסט, תיאור מקום, עץ הספרים | `places/library.py` (נתוני הספרים: `web/trees/`) |
| תגיות המקום (`מקום::…`) | `places/tags.py` |
| שיוך שאלות למקום, הסרה, סדר בתוך מקום | `places/store.py` |
| חלונות המקומות (מקם בעץ, שיוך, ספר אישי, מבחן על טווח, השהיה) | `places/dialogs.py` |
| מבחן על טווח בספר / השהיית ספר | `places/exams.py` / `places/pause.py` |
| גיבוי מלא, העתק יומי, שחזור (מיזוג / החלפה) | `data/backup.py`; החלון: `data/dialogs.py` (`RestoreDialog`), הלשונית "גיבוי": `settings_tab` |
| ייבוא תיקייה של חפיסות | `data/folderimport.py`; החלון: `FolderImportDialog` |
| ייבוא מ"קל לזכור" (קריאת המסד, המקום, ההיסטוריה) | `data/kl.py`; ההודעות: `import_kl` / `undo_kl` ב-`data/dialogs.py` |
| ייצוא ל-Word / PDF (מה נכנס, איך נראה הקובץ) | `data/export.py`; החלון: `ExportDialog` |
| העברת ההגדרות מבור סוד | `data/borsod.py` (`plan` – איזו הגדרה הופכת למה) |
| שם התפריט (ניסיון / סופי) | `core/menu.py` – לפי `package` ב-`manifest.json` |
| התפריט "סדר לימוד" בשורת התפריטים | כל חלק מוסיף פריטים בעצמו (`menu.add(...)` ב-`__init__.py` שלו); המנגנון: `core/menu.py` |
| חלון ההגדרות (לשונית לכל חלק) והמתגים של החלקים | `core/settings.py`; לשונית מרשימת שדות: `core/settings_form.py` (`Field`, `Action`; סוגי שדה: bool / int / choice / text / days / order – רשימה מסומנת שמסדרים) – כל חלק מצהיר על השדות שלו ב-`_setup` (`settings.add_fields(...)`) |
| הסרגל העליון של אנקי: כרגיל / ריק / הסרגל שלנו במקומו / שניהם (`hide_anki_toolbar`, `bar_where`); דף "אנקי" עם הכפתורים של שני הסרגלים | `home/toolbar.py` → `home/bar.py`; `home/pages/anki.py`; הפקודות בסוף `home/cmds/decks.py` |
| לימוד מותאם אישית (נספר בחזרות) – דף משלו | הפקודה `study` ו-`_custom_study` ב-`home/cmds/exams.py`; מה ללמוד: `STUDY_WHAT` ב-`home/pages/exam.py` |
| טופס המבחן / הלימוד המותאם ("על מה?" ושדה אחד; "עוד אפשרויות") | `setup_page` ב-`home/pages/exam.py`; ברירת המחדל לפי מה שנבחר בעץ: `_defaults` ב-`home/cmds/exams.py` (state "focus") |
| שם החפיסה לפי המקום (עם ההלכות / בלי), וסידור השאלות לפיו | `place_deck_name` / `reorganize_place_decks` ב-`home/actions.py`; ההגדרה `place_decks_detail` |
| ממשק נקי בזמן לימוד (`clean_review`, קיצור `clean_mode_shortcut`) | `review/clean.py` + CSS (`html.slr-clean`) ב-review.css / bottom.css |
| רב ברירה בלימוד: סימון הכפתור המתאים ודירוג אוטומטי | `review/mc.py` (המקשים 1–5 – `review/web/review.js`) |
| תרגול מהיר של חפיסה (`quick-practice`) | `home/cmds/exams.py` (הכפתור ב-`home/pages/deck.py`, התפריט ב-`home/cmds/decks.py`, הגודל `practice_default_count` ב-`exams/__init__.py`) |
| שדות העורך מימין לשמאל (פעם אחת + כפתור) | `theme/rtl.py` |
| גיבוי מלא אוטומטי יומי / שבועי (`backup_auto`) | `data/backup.py` (`auto_backup`, `backup_due`); הבחירה בלשונית "גיבוי" ב-`data/dialogs.py` |
| הוספה עם העורך של אנקי – בחלון (`AddWindow`) או משובץ בדף הבית (`open_embedded`); `AddPanel` משותף | `questions/addwindow.py` |
| המראות (8) – שם, צבעי Qt, ו-CSS בכל קובץ (`#sl2.X`, `#slr.X`, `html[data-sl-look=X]`, `.lookmini.X`) | `theme/looks.py` + home.css / review.css / chrome.css |
| סגנון דף ההוספה (`add_layout`, `add_show_type`, `add_show_toolbar`) | `home/pages/add.py` + home.css (`.layout-…`) |
| חלונות שמותאמים למסך (גלילה, הכפתורים תמיד גלויים) | `core/ui.py` – `fit_to_screen` / `make_scrollable` (כל חלון שעובר דרך `style_dialog`) |
| עץ הספרים: כל הספרים, חיפוש מקום / טווח | `books_html` / `book_children_html` ב-`home/pages/sidebar.py`; החיפוש: `place-find` ב-`home/cmds/sidebar.py` |
| דרכים נוספות לכתוב מקום (משניות, "א:ב", "פרק… משנה…") | `places/library.py` – `loose_variants` / `resolve_loose` (ה-`resolve` עצמו זהה לבור סוד) |
| HTML של שדות בתוך דפי התוסף (בלי קוד / כפתורים של הדף) | `core/htmlsafe.py` (`clean`, `unsafe`) – כל תוכן של כרטיס שמוצג בדף הבית עובר דרכו |
| "כל השאלות כאן" (עיון במקום) | `home/pages/reader.py`; הפקודה `place-read`; החלק "readcard" ב-home.js |
| ★ המקומות והספרים שלי | `favorites_html`, `star` ב-`home/pages/sidebar.py`; הפקודה `fav` |
| "שאלה מזה" | `question_from` ב-`home/actions.py`; הכפתור: home.js / review.js; `answer` ב-`questions/addwindow.py` |
| הוספה מהירה – חלון קטן מימין לשמאל (`QuickAddWindow`), הדגשה (`rich_html`), חפיסה לפי המקום, "כמה שאלות", מקש, קיצור דרך בשולחן העבודה | `questions/quickwin.py` (הקובץ `.slqadd` שהקיצור מעביר לאנקי, `install` עוטף את `onAppMsg`) |
| דף חפיסה: לימוד החפיסה (`study-deck`), מבחן ותרגול, בלי מקום בהוספה | `home/pages/deck.py`, `_blank_place` ב-`home/cmds/navigate.py` |
| חלונות בלי מסגרת (שורת כותרת משלנו, שינוי גודל) | `theme/frameless.py` (`make_frameless`; חלון ההוספה של התוסף דרך האירוע `window_will_show`) |
| API לתוספים אחרים (מקורות מאוצריא): מקום מטקסט, כמה שאלות במקום, דף מקום, שאלה במקום, המקום שבחלון ההוספה, `📜 מקור` | `api.py` (`API_NAME` / `API_VERSION`; `register_source_opener`) |
| גרירת שאלות בסרגל הצד (אנקי מקבל השלכה רק כש-`allow_drops`) | `home/web/home.js` (dragstart / drop / dragend) ו-`drag` ב-`home/cmds/cards.py` |
| מראה › צבעים: ערכה עם תצוגה מקדימה וצבעים אישיים לכל ערכה (29-Astra) | `theme/palette.py` (`valid` / `attributes` / `build`); `data-palette` על `#sl2` (frame.py) |
| מרכז לימוד (`start_view = studio`, 29-Astra) | `home/pages/studio.py`; הנתונים ב-`data.done_today_by_deck` |
| החץ לסגירת סרגל הצד ופתיחתו (29-Astra) | `.side-toggle` בתוך `.side-resize` (frame.py), `sidebar-switch` ב-home.js |
| חלון ההוספה של אנקי על החפיסה שנבחרה | `open_anki_add` ב-`home/actions.py` (`full-add`, וסרגל הפעולות) |
| שינוי מראה מגיע לסרגל שבסרגל של אנקי בלי תלות בין החלקים | האירוע `look_changed` (`theme/looks.redraw` → `home.bar.redraw_if_shown`); שינוי הגדרות – `home.bar.on_config_change` |
| ארבע שכבות הממשק ו"סגנונות ממשק" (מקורי / שולחן עבודה / לוח בקרה / ספרייה / מיקוד) | `home/interface.py` (`PRESETS`, `preset_of` – הסגנון נקרא מהשכבות, אין לו הגדרה משלו) |
| מרכז העיצוב: סגנון, שכבות, תצוגה מקדימה אמיתית | `home/design_center.py`; `config.preview` – `cfg` רואה בחירות שעוד לא נשמרו בזמן ציור התצוגה |
| פתיחת ענף בעץ גדול – רק הענף מחושב | `data.deck_branch` (`deck_due_tree(did)`), `deck_tree_html(branch)` |
| ספרייה: חיפוש בכל הרמות, המשך ללמוד, מועדפים (★), מדפים לפי רמות, מדף ספרים | `library` / `library_results` / `_books` ב-`home/pages/layouts.py`; הפקודות `library-search`, `lib-pin` |
| שולחן עבודה: טבלת חפיסות (מיון, סינון, קיפול) וחיפוש בשאלות בדף חפיסה | `deck_table` ו-`deck_workspace(…, text)` ב-layouts.py; `home/web/layouts.js` |
| Ctrl+K – קפיצה לחפיסה או לפעולה (`command_palette`) | הפקודה `palette` (navigate.py), `SL2.palette` ב-layouts.js |
| "נלמדה לאחרונה" – נשמר עד חזרה חדשה | `data.last_review_by_deck` (מפתח: ה-revlog וה-mod האחרונים) |
| לוח בקרה: כרטיסי נתונים, גרפים (SVG), יעד, תחזית | `dashboard_home` / `_bars` / `_kpi` ב-`home/pages/designs.py`; `forecast_days` / `answers_by_day` / `retention` / `seconds_per_answer` ב-data.py |
| מיקוד: כפתור אחד, זמן משוער, שורה עליונה שקטה ("⋯ כל הפעולות") | `focus_home` ב-designs.py; `focus-more` ב-frame.py ו-layouts.js |
| המצב השמור (home_state.json) – משותף לחלקים | `core/state.py` (`home/state.py` מפנה אליו) |
| שמירת שאלה ומקום→חפיסה | `questions/saving.py` (`home/actions.py` מפנה אליו) |
| חיי הפרופיל: "דור" הפרופיל, ניקוי לכל חלק בסגירה, פעולה מושהית רק באותו פרופיל | `generation` / `profile_closing` / `Feature.on_close` ב-`core/features.py`; `later` ב-`core/qt.py` |
| התפריטים של התוסף – מעוגלים, בצבעי המראה (`menus_style`) | `core/ui.menu`; `theme.theme.menu_qss` |
| הסגנונות על המסכים הפנימיים (דף חפיסה, הוספה, שאלה, מקום, מבחנים) | סוף `home/web/designs.css` |
| הדפדפן וחלונות ההוספה והעריכה של אנקי בעיצוב התוסף (`anki_windows_style`) | `theme/ankiwindows.py` – גיליון סגנון לכל חלון לבד, בין סימונים; `keep_on_screen` |
| סגירת סרגל הצד ופתיחתו: פינה / כפתור בשורה העליונה / פס בקצה (`side_toggle`) | `side_toggle_style` ו-`data-sidetoggle` ב-frame.py; סוף home.css |
| ההוספה המהירה בכל גובה המסך, רק הרוחב משתנה (`quick_add_full_height`) | `full_height` ב-`questions/quickwin.py` |
| התאמה לחלון צר (`fit_narrow_ui`) ותפריטים צפופים (`compact_menus`) | `adapt_controls` ב-`core/settings_form.py`, `_fit_page` ב-`core/settings.py`; `data-fit-width` / `data-compact-menus` ב-frame.py וסוף home.css / designs.css; `menu_spacing_qss` ב-`theme/theme.py` |
| יומן התקלות וחלון האבחון | `core/errors.py`, `core/diagnostics.py` |
| הבא / הקודם בלי לענות (`review_nav`, Alt+→ / Alt+←) | `review/nav.py`; החיצים על הדף: `SLR.nav` ב-`review/web/review.js` |
| גודל הכפתורים, המקש עליהם, הסתרת המרווחים, שורת ההסבר מתחת לכפתורים | `review/extras.py` (`bar_js`, `ease_hint_left`) + `review/web/bottom.js` (`SLRB.setup`) + bottom.css |
| F2 – כל השדות לעריכה; Ctrl+L – חלונית החפיסות בלימוד | `review/extras.py` (`fields_html`, `decks_html`), `toggle_fields` / `toggle_decks` ב-`review/__init__.py`; `SLR.panel` ב-review.js |
| Ctrl+גלגלת = רוחב הכרטיס (`fixed_text_zoom`, `card_width`) | `review/extras.py` (`zoom_js`, `start_zoom_watch`) + `SLR.zoom` ב-review.js |
| "מגילה", יישור, גודל הכתב בכרטיס (`card_style`, `card_align`, `reviewer_font_size`) | `_on_card` ב-`review/__init__.py` + סוף review.css (`#slr.scroll`, `.al-…`, `--slr-fs`) |
| מחר / השבוע, מפת חום קדימה | `forecast`, `heatmap` ב-`home/data.py`; `home/pages/dashboard.py`, `deck.py` |
| שורת הנתונים של חפיסה, שאלות שנשכחות שוב ושוב | `deck_stats`, `stats_line`, `leeches` ב-`home/data.py`; הדף: `leeches_page` ב-`home/pages/lists.py`; הפקודות `leeches`, `leech-suspend` ב-`home/cmds/decks.py` |
| תוכנית לפי יעד | `schedule/plan.py` (`sederLimudPlans` באוסף, `daily` בפתיחה) |
| שיתוף חפיסה כקובץ | `data/share.py` (מתפריט ⋯ של חפיסה) |
| חדשות לפני / אחרי החזרות (`new_review_order`) | `apply_new_order` ב-`schedule/__init__.py` |
| שעון במבחן, "דף מבחן", מבחן מהדפדפן | `run_page` ב-`home/pages/exam.py` + exam.js; `_browser_menu` ב-`exams/__init__.py`, הפקודה `exam-cids` ב-`home/cmds/exams.py` |
| הסטטיסטיקה, בועות ההסבר, סרגל הצד בדפדפן, קיצור דרך בשולחן העבודה | `theme/ankiwide.py` |
| "לימוד יומי": חדשות לפי המכסה של כל חפיסה | `new_by_deck` ב-`home/actions.py` |
| שאלות שיושבות בחפיסה מסוננת – נספרות בחפיסה שלהן ובתאריך שלהן | `HOME_DID` / `REAL_DUE` ב-`home/data.py` |

## מתכונים – איך עושים שינוי נפוץ (2.0.54)

### הגדרה חדשה
שלושה מקומות, ובדיקה אוטומטית (`unit.py`) מוודאת שלא שכחו אחד:
1. בקוד, ליד מי שמשתמש בה: `config.register({"שם": ברירת_מחדל})` ב-`__init__.py` של החלק.
2. `config.json` – אותו שם ואותה ברירת מחדל.
3. `config.md` – שורת הסבר (מה כל ערך, ברירת המחדל, באיזו גרסה נוספה).
4. מקום לערוך אותה: `Field(...)` ב-`add_fields(...)` של הלשונית, או ווידג'ט בלשונית מותאמת (שה-`save()` שלה כותב רק מה שהשתנה).
- שינוי מראה או התנהגות → מתג, דלוק כברירת מחדל; מסוכן → כבוי. המראה הקודם נשאר זמין.
- הגדרה שהוחלפה: לא מוחקים מהקובץ של המשתמש. מוציאים מ-`register` ומ-`config.json`, מעבירים ל"מפתחות ישנים" ב-`config.md`,
  ואת ההמרה כותבים ב-`MIGRATIONS` של `core/config.py` (פונקציה טהורה על dict, עם בדיקה). ערך ישן נקרא ב-`config.stored(...)`.

### כפתור / פעולה חדשה בסרגל
- שורה אחת ב-`ACTIONS` ב-`home/bar.py`: `Act(שם בעורך, כיתוב על הכפתור, סמל, הסבר, הפקודה, small=, part=, anki=)`.
  הפקודה היא פקודה של דף הבית (`@command` ב-`home/cmds/`), או `{"a": "bar-run", "id": …}` עם טיפול ב-`run()`.
- מעצמה היא מופיעה: בעורך הסרגל, ב"עוד", בחיפוש Ctrl+K. פקודה שמציגה דף של דף הבית – גם ב-`PAGE_CMDS` (ממסך אחר הולכים הביתה).
- כפתור של אנקי עצמו: `anki=True` ובמקום ב-`ANKI_KEYS` – ואז גם בתפריט "אנקי" ובדף "אנקי".

### ערכת צבעים חדשה
- רשומה אחת ב-`LOOKS` ב-`theme/palettes.py` (רקע, משטחים, סרגל צד, אזור השאלה, מסגרות, טקסט, טקסט משני, הדגשה, טקסט על
  ההדגשה, בחירה וריחוף, צבע משני, וצבעי מצב לילה של החלונות). ממנה נבנים לבד: דף הבית, מסך הלימוד, הסרגלים של אנקי,
  החלונות, "מראה › צבעים" והרשימות. לבדוק ניגודיות (טקסט 4.5:1, טקסט משני 3:1) – הלשונית מזהירה.
- בבדיקות: מספר הערכות (`x51_a_looks`, `stage7`/`v2000` – "the looks, each with a name").

### לשונית חדשה בחלון ההגדרות
- `settings.add_tab("שם", build, order=…)`. `build(parent)` מחזיר דף עם `save()`; דף ארוך – `core.ui.scrolled(parent, page)`.
- רק שדות: `add_fields("שם", [Field(...), …], order=…, on_save=…)`.
- מעבר ללשונית אחרת מתוך דף: `core.ui.show_tab(widget, "שם")`. שם ישן של לשונית – במילון בתחילת `open_settings`.

### כלי שמשמש כמה חלקים
- ב-`core/` (כמו `core/hebcal.py`, `core/dates_ui.py`, `core/notetypes.py`). כשמעבירים כלי ל-core, בכתובת הישנה נשאר כינוי
  (`sys.modules[__name__] = …`) – אותו מודול, כך ששום דבר לא נשבר.
- כתובת של קובץ של התוסף לדף (CSS / JS): `core.qt.addon_url("…")`. דף "תמונה" (תצוגה מקדימה): `home.pages.common.picture(...)`.

### קריאה מהאוסף (SQL)
- רק בשכבת הנתונים של החלק: ב-home – `home/data.py` (לא בדפים, בפקודות או בפעולות); בשאר החלקים – ה-`store`/`data` שלהם.

## חלק חדש בתוסף

תיקייה עם `__init__.py` שמסתיים ב-`FEATURE = Feature(key=..., title=..., setting="..._enabled", setup=..., description=...)`,
והוספת שם התיקייה ל-`PARTS` ב-`__init__.py` הראשי. המתג שלו יופיע לבד בחלון ההגדרות.

## כללים שכדאי לשמור

- חלק לא מייבא חלק אחר ישירות כשאפשר אחרת; הודעות בין חלקים עוברות ב-`core/events.py` (`emit` / `listen`).
  יוצא מן הכלל מכוון: `home/` הוא שכבת המסכים, והוא קורא ישירות מהחלקים שהוא מציג (מקומות, מבחנים, תזמון).
  הדפים והכפתורים שמובילים לחלק מוצגים רק כשהחלק דלוק (`features.is_active(...)`); ספריות טהורות כמו הלוח העברי
  (`core/hebcal.py`) משמשות בחופשיות – כלי משותף ל-`core/`.
  לפתוח דף של דף הבית מחלק אחר: `events.emit("home_open", {"a": "exams", ...})`.
- חיבור לאנקי רק דרך `core/hooks.py` (`hooks.on` / `hooks.filter`) – שגיאה שם נרשמת ביומן ולא מפילה את אנקי.
- לא להסתיר את הסרגלים של אנקי (זה הזיז את החלון); משנים את התוכן שלהם.
- לא לייבא שמות נוחות מ-`anki.decks`; לקחת מה-protobuf (ב-Windows חסרים שם שמות).
- כל פעולה שמשנה הרבה כרטיסים = צעד ביטול אחד: `undo.start(col, …)` / `undo.finish(col, pos)` מ-`core/undo.py` (לא `merge_undo_entries` ישירות: אם משהו – גם תוסף אחר – ניקה את היסטוריית הביטול באמצע, הפעולה ממשיכה ונרשמת הערה ביומן, במקום להיכשל).
- מזיזים רק מועדים, עם `set_due_date` בלי "!" – לא נוגעים במרווח ולא עוקפים את המתזמן.

## אריזה

`python3 build.py 2.0.1` (בתיקייה שמעל התוסף) – הגרסה הסופית (package `seder_limud`, מחליפה את 1.x).
`python3 build.py 2.0.1-a1 --alpha` – גרסת ניסיון שמותקנת לצד הסופית. בלי meta.json, ‏__pycache__ ו-user_files.

## בדיקות

`tests_v2/` (מחוץ לתוסף): `unit.py` (בלי אנקי), `places_equiv.py` (מול בור סוד), `run_check.sh` (אנקי אמיתי, עם צילומי מסך).
(2.0.54) הבדיקות באנקי מחולקות לקבצים לפי שלב ב-`zz_check/`: `common.py` – העזרים (`check`, `put`, `step`, `sl`, `_js`,
`_when_ready`…) והרץ; קובץ לכל שלב, שנטענים ב-`__init__.py` לפי הסדר (צעד רץ לפי הסדר שבו נכתב). בדיקה חדשה – בסוף הקובץ
של השלב שלה (או קובץ חדש בסוף הרשימה ב-`__init__.py`). `@step(ms)` – ההמתנה אחרי הצעד; `SL_ONLY=x47,x53` – רק צעדים שמתחילים כך
(צעד שצריך משהו מצעד קודם, כמו `FX["d1"]`, ייכשל בהרצה חלקית – זה צפוי).
