"""Windows version of tests_v2/run_check.sh: a fresh Anki base with the add-on and zz_check,
Anki offscreen, then the summary of checks.json.
usage: python run_check.py <site-packages> <addon_dir> <tests_v2 dir> <out_dir> <base_dir>"""
import json
import os
import shutil
import site
import subprocess
import sys

sp, addon, tests, out, base = sys.argv[1:6]
site.addsitedir(sp)
shutil.rmtree(out, ignore_errors=True)
shutil.rmtree(base, ignore_errors=True)
os.makedirs(out)
os.makedirs(os.path.join(base, "addons21"))
dst = os.path.join(base, "addons21", "seder_limud")
shutil.copytree(addon, dst, ignore=shutil.ignore_patterns("__pycache__", "errors.log", "meta.json"))
# a fresh install: none of the user's own state (an add-on folder copied from Anki has it in user_files)
uf = os.path.join(dst, "user_files")
for name in (os.listdir(uf) if os.path.isdir(uf) else []):
    if name != "README.txt":
        p_ = os.path.join(uf, name)
        shutil.rmtree(p_) if os.path.isdir(p_) else os.remove(p_)
if not os.environ.get("NO_ZZ"):  # (a debug run with only DEBUG_ADDON)
    shutil.copytree(os.path.join(tests, "zz_check"), os.path.join(base, "addons21", "zz_check"))
if os.environ.get("DEBUG_ADDON"):  # an extra add-on for debugging (e.g. logging every eval)
    shutil.copytree(os.environ["DEBUG_ADDON"], os.path.join(base, "addons21", os.path.basename(os.environ["DEBUG_ADDON"])))

from aqt.profiles import ProfileManager  # noqa: E402

pm = ProfileManager(ProfileManager.get_created_base_folder(base))
pm.setupMeta()
pm.create("User 1")
pm.setLang("he_IL")

env = dict(os.environ, SL_OUT=out, SL_STEP_TIMES="1", QT_QPA_PLATFORM="offscreen", QTWEBENGINE_CHROMIUM_FLAGS="--no-sandbox --disable-gpu --disable-gpu-compositing",
           PYTHONUNBUFFERED="1", PYTHONIOENCODING="utf-8",
           # a key of its own: the test Anki never hands over to (or waits for) the user's open Anki
           ANKI_SINGLE_INSTANCE_KEY=f"sl-test-{os.getpid()}")
boot = ("import site,sys; site.addsitedir(sys.argv[1]); sys.argv=['anki']+sys.argv[2:]; "
        "from aqt import run; sys.exit(run())")
with open(os.path.join(out, "anki_stdout.txt"), "w", encoding="utf-8") as fh:
    try:
        rc = subprocess.run([sys.executable, "-c", boot, sp, "-b", base, "-p", "User 1"], stdout=fh, stderr=subprocess.STDOUT,
                            env=env, timeout=900).returncode
    except subprocess.TimeoutExpired:
        rc = "timeout"
print("anki exit", rc)
log = os.path.join(dst, "user_files", "errors.log")
if os.path.exists(log):
    shutil.copy(log, os.path.join(out, "errors.log"))
p = os.path.join(out, "checks.json")
if not os.path.exists(p):
    print("NO RESULTS – see anki_stdout.txt")
    sys.exit(1)
c = json.load(open(p, encoding="utf-8"))
bad = [x for x in c if not x["ok"]]
for x in bad:
    print("FAIL", x["name"], "|", str(x["detail"])[:300])
s = json.load(open(os.path.join(out, "snapshot.json"), encoding="utf-8"))
print(f"{len(c) - len(bad)}/{len(c)} checks passed; uncaught/step errors: {len(s.get('~errors', []))}")
for e in s.get("~errors", []):
    print("  ", str(e)[:400])
