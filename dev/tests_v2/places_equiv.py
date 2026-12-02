"""The place reader against "בור סוד" 3.6.1, input by input.
usage: python3 -I places_equiv.py <addon_dir> <bor_sod_dir>
Builds a corpus from every book (full labels, short forms with numerals, Talmud amudim,
Rambam/Mishnah פ״ב ה״א, ranges, topic names, abbreviations, free text) and compares
resolve / describe / expand / find_in_text / find_book of both."""
import importlib.util
import json
import os
import random
import sys
import types

ADDON, BS = (os.path.abspath(a) for a in sys.argv[1:3])
pkg = types.ModuleType("seder_limud")
pkg.__path__ = [ADDON]
sys.modules["seder_limud"] = pkg
sub = types.ModuleType("seder_limud.places")
sub.__path__ = [os.path.join(ADDON, "places")]
sys.modules["seder_limud.places"] = sub
from seder_limud.places import library as NEW  # noqa: E402

spec = importlib.util.spec_from_file_location("bs_assign", os.path.join(BS, "assign.py"))
OLD = importlib.util.module_from_spec(spec)
spec.loader.exec_module(OLD)

new = NEW.Library(os.path.join(ADDON, "web", "trees"))
old = OLD.Library(os.path.join(BS, "web", "trees"))
random.seed(7)
GEM = {1: "א", 2: "ב", 3: "ג", 5: "ה", 10: "י", 15: "טו", 16: "טז", 20: "כ", 41: "מא", 92: "צב", 169: "קסט", 308: "שח"}

corpus = []
for b in new.index:
    names = [b["full"], b["he"]] + b.get("alias", [])
    keys = []

    def walk(nodes, depth, trail):
        for x in nodes:
            keys.append((x, depth, trail + [x]))
            walk(x.get("c", []), depth + 1, trail + [x])
    walk(new.tree(b["id"]), 0, [])
    sample = keys if len(keys) < 60 else random.sample(keys, 60)
    for x, depth, trail in sample:
        corpus.append(new.label(b, trail))
        nums = [t["s"] for t in trail if t.get("s")]
        for nm in random.sample(names, min(2, len(names))):
            if nums:
                corpus.append(nm + " " + " ".join(nums))
                corpus.append(nm + " " + " ".join(n.replace("״", "").replace("׳", "") for n in nums))
                corpus.append(nm + " סימן " + nums[0] + (" סעיף " + nums[1] if len(nums) > 1 else ""))
                corpus.append(nm + " פ״" + nums[0].replace("״", "").replace("׳", "")[-1] + " ה״א")
                corpus.append(nm + " " + nums[0] + "-" + "ג")
                corpus.append(nm + " " + " ".join(nums[:-1] + [nums[-1] + "-ה"]))
                corpus.append("ר״ס " + nm + " " + nums[0])
                corpus.append(nm + " ר״ס " + nums[0])
            if not x.get("s"):
                corpus.append(nm + " " + x["f"])
    for n in (1, 2, 3, 10, 41, 92, 169, 308):
        g = GEM.get(n, str(n))
        for nm in names[:2]:
            corpus += [f"{nm} {g}", f"{nm} {g} ע״א", f"{nm} {g}:", f"{nm} {g}.", f"{nm} דף {g} עמוד ב",
                       f"{nm} {g} א", f"{nm} {g} ב-ד", f"{nm} {g}-{GEM.get(n + 1, n + 1)}"]
corpus += ["יו״ד צב א", "יד צב א", "יוד צב א", "או״ח שח ג", "חומ ה ב", "שבת י ע״א", "קידושין מא ע״ב",
           "בראשית א ג", "רמב״ם שבת ב א", "או״ח הלכות שבת", "יו״ד פז א-ב", "שבת קלג-קלד", "שבת קלג. - קלד:",
           "משנה ברכות א א", "ירושלמי ברכות א א", "ברכות ב", "", "סתם טקסט", "מסילת ישרים פרק א"]
texts = ["כמבואר ביו״ד סי׳ צב ס״ג", "עיין שבת דף י ע״א ובקידושין מא:", "ראה <b>או״ח</b> שח ג ובמ״ב שם",
         "בראשית א ג ושמות ב ה", "הל שבת", "ברמב״ם הלכות שבת פ״ב ה״א", "בשו״ע חו״מ סימן ה סעיף ב"]
corpus = list(dict.fromkeys(corpus))

bad = []
for t in corpus:
    a, b_ = new.resolve(t), old.resolve(t)
    if a != b_:
        bad.append(("resolve", t, a, b_))
    if a and a[1]:
        ne, oe = new.expand(a[0], a[1]), old.expand(a[0], a[1])
        # 2.0.2: a range whose ends sit under different parents is filled in (בור סוד gave only the two
        # ends) – allowed when it keeps both ends and everything the old one had
        if ne != oe and not (ne[:1] == oe[:1] and ne[-1:] == oe[-1:] and set(oe) <= set(ne)):
            bad.append(("expand", t, a[1], None))
        if new.describe(a[0], a[1]) != old.describe(a[0], a[1]):
            bad.append(("describe", t, a[1], None))
    if (new.find_book(t)[0] or {}).get("id") != (old.find_book(t)[0] or {}).get("id") or new.last_fuzzy != old.last_fuzzy:
        bad.append(("find_book", t, None, None))
for t in texts + corpus[::7]:
    if new.find_in_text(t) != old.find_in_text(t):
        bad.append(("find_in_text", t, new.find_in_text(t), old.find_in_text(t)))
# suggestions from deck names
decks = ["לימוד::יורה דעה::צב", "לימוד::יו״ד::פז::א", "שבת", "נדה::קצה", "חושן משפט", "קידושין::מא", "סתם חפיסה",
         "לימוד::שבת::שח", "אבן העזר::טו", "בבא מציעא", "ברכות::ב"] + [b["he"] for b in new.index[::5]]
for dname in decks:
    for parent in ("", "לימוד"):
        if NEW.suggest(new, dname, parent) != OLD.suggest(old, dname, parent):
            bad.append(("suggest", dname, NEW.suggest(new, dname, parent), OLD.suggest(old, dname, parent)))
# personal books: the outline, and reading places in them
spec2 = importlib.util.spec_from_file_location("bs_custom", os.path.join(BS, "custom.py"))
OLDC = importlib.util.module_from_spec(spec2)
spec2.loader.exec_module(OLDC)
from seder_limud.places import custom as NEWC  # noqa: E402
outline = "פרק א\n  הלכה א\n  הלכה ב\nפרק ב\n\thלכה א\nהלכות שמיטה\n  פרק ג\n- פרק ד\n  • הלכה טו"
outline = outline.replace("\\n", "\n").replace("\\t", "\t").replace("hלכה", "הלכה")
t_new, t_old = NEWC.parse_outline(outline), OLDC.parse_outline(outline)
if t_new != t_old:
    bad.append(("parse_outline", outline, t_new, t_old))
if NEWC.parse_outline(outline + "\nפרק ה", t_new) != OLDC.parse_outline(outline + "\nפרק ה", t_old):
    bad.append(("parse_outline keeps keys", "", None, None))
book = {"id": "c1", "he": "ספר בדיקה", "sec": "custom", "tree": t_new}
new.add_custom([(NEWC.index_entry(book), t_new)])
old.add_custom([(OLDC.index_entry(book), t_old)])
for t in ["ספר בדיקה פרק ב הלכה א", "ספר בדיקה ג", "ספר בדיקה א ב", "ספר בדיקה הלכות שמיטה", "ספר בדיקה ד טו",
          "ספר בדיקה ט"]:
    if new.resolve(t) != old.resolve(t):
        bad.append(("custom resolve", t, new.resolve(t), old.resolve(t)))
for tok in ["קפג", "יד", "טו", "קטז", "אב", "12", "ש״ח", "פרק"]:
    if NEWC.is_numeral(tok) != OLDC._is_numeral(tok):
        bad.append(("is_numeral", tok, None, None))
hits = sum(1 for t in corpus if new.resolve(t))
print(f"{len(corpus)} inputs ({hits} found a place), {len(texts) + len(corpus[::7])} free texts; differences: {len(bad)}")
for x in bad[:15]:
    print("  ", x)
sys.exit(1 if bad else 0)
