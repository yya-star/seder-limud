"""(2.0.51) One place for a look's colours. A look written here gets, from this description alone:
the home page's variables (#sl2.<look>, home.css's names), the welcome page's small preview, the study screen's
card (#slr.<look>), Anki's own bars (html[data-sl-look]), the colours of the add-on's windows (theme.PRESETS), and
its base colours for "מראה › צבעים". The CSS is made here and put into each page's <head> – no file to keep in step.

The eight older looks keep their hand-written CSS (home.css, review.css, chrome.css, theme.py): nothing of them changes.
A new look is one entry in LOOKS below – nothing else to edit.
"""

from __future__ import annotations

from functools import lru_cache

SANS = '"Assistant", "Segoe UI", "Arial", sans-serif'
SERIF = '"Frank Ruhl Libre", "David", serif'

# name, what it is, and its colours. bg: the screen; panel: bars and cards; side: the sidebar; paper: the question;
# line: frames and lines; text / muted: the text; accent / accent_ink: the main action and its text; soft: selection
# and hover; gold: a second colour (stars, marks). dark: the windows' colours when Anki is in night mode.
LOOKS: dict[str, dict] = {
    # (2.0.53) like Anki itself: its light grey canvas, white surfaces and its blue
    "anki": dict(name="אנקי", desc="בהשראת אנקי – אפור בהיר, לבן וכחול", font=SANS,
                 bg="#f5f5f5", panel="#ffffff", side="#fafafa", paper="#ffffff", line="#d4d4d4", text="#1d1d1d",
                 muted="#6b6b6b", accent="#2563eb", accent_ink="#ffffff", soft="#e8eefc", gold="#a16207",
                 dark=dict(accent="#79a7ff", accent_soft="#22304a", gold="#e0b450")),
    "porcelain": dict(name="פורצלן", desc="אפור נקי, בלי זהב", font=SANS,
                      bg="#f4f4f3", panel="#ffffff", side="#f9f9f8", paper="#ffffff", line="#e2e2e0", text="#222222",
                      muted="#6b6b6b", accent="#4a5058", accent_ink="#ffffff", soft="#ececea", gold="#7a7f87",
                      dark=dict(accent="#c3c8cf", accent_soft="#2d3036", gold="#a4a9b0")),
    "mint": dict(name="מנטה", desc="ירוק-טורקיז רענן", font=SANS,
                 bg="#eaf5f1", panel="#fcfffd", side="#f3faf7", paper="#ffffff", line="#cfe5dd", text="#193c35",
                 muted="#557369", accent="#08776b", accent_ink="#ffffff", soft="#dcefe8", gold="#3f8f7f",
                 dark=dict(accent="#6fd0c0", accent_soft="#1d3a35", gold="#7fc7b6")),
    "lavender": dict(name="לבנדר", desc="סגול מעושן ושקט", font=SANS,
                     bg="#f1eff8", panel="#ffffff", side="#f8f7fc", paper="#ffffff", line="#e0dcef", text="#312b46",
                     muted="#6e6889", accent="#6653a6", accent_ink="#ffffff", soft="#e8e4f5", gold="#8c7bc4",
                     dark=dict(accent="#b8a9ec", accent_soft="#2e2944", gold="#c3b6ee")),
    "terracotta": dict(name="טרה קוטה", desc="חרס חם, בלי זהב", font=SERIF,
                       bg="#faf0e9", panel="#fffcf9", side="#fdf6f1", paper="#fffdfb", line="#edd9cc", text="#432f29",
                       muted="#80655b", accent="#a34d32", accent_ink="#ffffff", soft="#f4e2d7", gold="#b9774f",
                       dark=dict(accent="#eaa284", accent_soft="#3b2a24", gold="#e0a983")),
    "contrast": dict(name="ניגודיות", desc="לבן, שחור וכחול חד – קריא במיוחד", font=SANS,
                     bg="#ffffff", panel="#f4f4f4", side="#fafafa", paper="#ffffff", line="#bdbdbd", text="#161616",
                     muted="#4a4a4a", accent="#0045b8", accent_ink="#ffffff", soft="#e6eefb", gold="#0045b8",
                     dark=dict(accent="#8fb8ff", accent_soft="#1e2a3d", gold="#8fb8ff")),
}


def _mix(a: str, b: str, t: float) -> str:
    """a blended toward b by t (0…1), for #rrggbb colours."""
    x = [int(a[i:i + 2], 16) for i in (1, 3, 5)]
    y = [int(b[i:i + 2], 16) for i in (1, 3, 5)]
    return "#" + "".join(f"{round(p + (q - p) * t):02x}" for p, q in zip(x, y))


def home_vars(k: str) -> dict[str, str]:
    """The home page's variables (home.css's names) for this look."""
    p = LOOKS[k]
    return {"bg": p["bg"], "panel": p["panel"], "side": p["side"], "line": p["line"], "text": p["text"],
            "muted": p["muted"], "accent": p["accent"], "accent-ink": p["accent_ink"], "gold": p["gold"],
            "green": "#2f7a52", "blue": "#2f5ea8", "orange": "#b4651c", "soft": p["soft"], "paper": p["paper"],
            "chip": _mix(p["side"], p["panel"], .5), "done": _mix(p["gold"], p["bg"], .5), "done2": p["gold"],
            "plan": _mix(p["accent"], p["bg"], .88), "off": _mix(p["bg"], p["muted"], .06)}


@lru_cache(maxsize=None)
def css(where: str) -> str:
    """The CSS of the looks written here, for one kind of page: home / review / chrome."""
    out = []
    for k, p in LOOKS.items():
        if where == "home":
            v = home_vars(k)
            out.append(f"#sl2.{k} {{ " + "; ".join(f"--{n}:{c}" for n, c in v.items())
                       + f"; --font: {p['font']}; --serif: {SERIF}; }}")
            out.append(f"#sl2 .lookmini.{k} {{ background: {p['bg']}; }} #sl2 .lookmini.{k} .m-top {{ background: {p['panel']}; }} "
                       f"#sl2 .lookmini.{k} .m-top i {{ background: {p['accent']}; }} "
                       f"#sl2 .lookmini.{k} .m-side {{ background: {p['side']}; }} #sl2 .lookmini.{k} .m-side i {{ background: {p['line']}; }} "
                       f"#sl2 .lookmini.{k} .m-paper {{ background: {p['paper']}; border: 1px solid {p['line']}; }} "
                       f"#sl2 .lookmini.{k} .m-paper i {{ background: {p['text']}; }}")
        elif where == "review":
            out.append(f"#slr.{k} {{ --bg:{p['bg']}; --paper:{p['paper']}; --line:{p['line']}; --text:{p['text']}; "
                       f"--muted:{p['muted']}; --gold:{p['gold']}; --accent:{p['accent']}; }}")
            out.append(f"body:has(#slr.{k}) {{ background: {p['bg']} !important; }}")
        elif where == "chrome":
            out.append(f'html[data-sl-look="{k}"] body {{ background: {p["bg"]} !important; }}')
            out.append(f'html[data-sl-look="{k}"] .hitem {{ color: {p["accent"]} !important; }}')
            out.append(f'html[data-sl-look="{k}"] body.fancy:not(.flat) .hitem {{ background: transparent !important; }}')
    return "\n".join(out)


def style(where: str) -> str:
    return f'<style id="sl2-looks-{where}">\n{css(where)}\n</style>'


def qt_presets() -> dict[str, dict]:
    """The add-on's windows (theme.PRESETS) for these looks."""
    out = {}
    for k, p in LOOKS.items():
        out[k] = dict(name=p["name"],
                      light=dict(bg=p["bg"], surface=p["panel"], surface2=p["side"], hover=p["soft"], border=p["line"],
                                 accent=p["accent"], accent_soft=_mix(p["accent"], p["panel"], .88), gold=p["gold"],
                                 text=p["text"], muted=p["muted"], accent_text=p["accent_ink"]),
                      dark=dict(p["dark"]))
    return out


def base(k: str) -> dict[str, str]:
    """The base colours of "מראה › צבעים" for this look."""
    return home_vars(k)
