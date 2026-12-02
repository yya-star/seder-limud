"""A small made-up "קל לזכור" database (the same tables and columns), for the checks."""

import sqlite3

RICH = ('<FlowDocument xmlns="http://schemas.microsoft.com/winfx/2006/xaml/presentation">'
        '<Paragraph><Run FontWeight="Bold">כמה</Run> אבות מלאכות?</Paragraph></FlowDocument>')


def make(path):
    con = sqlite3.connect(path)
    con.executescript("""
    create table עץ (Id integer, שם text, ענף_אב_Id integer);
    create table שאלות_ותשובות (Id integer, תאריך_יצירה text, שאלה text, תשובה text, רמז text, הערות text,
        ענף_Id integer, לא_פעיל integer, קושי_לזכור integer, סדר integer);
    create table שאלות_חזרה (שאלה_Id integer, תאריך_החזרה text, ציון integer, זמן_מחשבה integer);
    """)
    con.executemany("insert into עץ values (?, ?, ?)", [
        (1, "ענף_ראשי", None), (2, "שולחן ערוך", 1), (3, "יורה דעה", 2), (4, "סימן פז", 3), (5, "סעיף א'", 4),
        (6, "כללי", 1)])
    con.executemany("insert into שאלות_ותשובות values (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)", [
        (1, "2025-01-02 16:21:51.8768091", RICH, "ל״ט", "שבת", "", 5, 0, 2, 1),
        (2, "2025-02-01 10:00:00", "שאלה בלי חזרות", "תשובה", "", "הערה שלי", 4, 0, 2, 2),
        (3, "2025-03-01 10:00:00", "שאלה לא פעילה", "תשובה", "", "", 6, 1, 2, 3),
    ])
    con.executemany("insert into שאלות_חזרה values (?, ?, ?, ?)", [
        (1, "2025-01-03 10:00:00", 5, 4000), (1, "2025-01-12 10:00:00", 5, 3000), (1, "2025-02-03 10:00:00", 2, 9000),
        (3, "2025-03-02 10:00:00", 5, 1000)])
    con.commit()
    con.close()
    return path
