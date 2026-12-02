# בדיקות ל"סדר לימוד" 2

- `unit.py` – בדיקות בלי אנקי: חישובי "היום", העברת הגדרות, לוח עברי מול pyluach (כל יום 1990–2060, כולל ימים טובים בארץ ובחו"ל), ימי חופש, תכנון הזזות, ושההגדרות בקוד, ב-config.json וב-config.md זהות.
- `places_equiv.py` – קריאת מקום מטקסט מול "בור סוד" 3.6.1, קלט אחרי קלט (כ-155,000 קלטים מכל הספרים, טקסט חופשי, הצעות לפי שם חפיסה וספרים אישיים). צריך את תיקיית בור סוד: `python3 -I tests_v2/places_equiv.py seder_limud <bor_sod_dir>`.
- `run_check.sh` – אנקי אמיתי (בלי חלון) עם תוסף הבדיקה `zz_check`. כל צעד רושם בדיקות (חייבות לעבור) ותמונות.
  עם `SL_BASELINE=<snapshot.json של 1.11.1>` הוא גם משווה תוצאות לגרסה 1.11.1 על אותו אוסף (חייב לרוץ באותו יום כמו הבסיס).
  עם הפרמטר `upgrade` הוא מתחיל מהגדרות של 1.x ובודק שהן נשמרות; עם `noplaces` – שכיבוי המקומות לא פוגע בשאר.

```
pip install aqt==26.9.4 pyflakes pillow pyluach
python3 -I tests_v2/unit.py seder_limud
SL_BASELINE=snap/base/snapshot.json tests_v2/run_check.sh seder_limud snap/now
tests_v2/run_check.sh seder_limud snap/up upgrade
python3 -m pyflakes seder_limud
```


הבסיס של 1.11.1 תלוי ביום (אנקי מחליף יום ב-4:00): ליצור מחדש באותו יום עם
`tests/run_regress.sh <סדר לימוד 1.11.1> snap/base_today`.
