#!/bin/bash
# usage: run_check.sh <addon_dir> <out_dir> [upgrade]
#   upgrade: start with settings left by 1.x (meta.json), to check they survive
set -e
HERE="$(cd "$(dirname "$0")" && pwd)"
ADDON="$1"; OUT="$2"; BASE=$(mktemp -d /tmp/slv2.XXXX)
rm -rf "$OUT"; mkdir -p "$OUT" "$BASE/addons21"
cp -r "$ADDON" "$BASE/addons21/seder_limud"
find "$BASE/addons21/seder_limud" -name __pycache__ -prune -exec rm -rf {} +
rm -f "$BASE/addons21/seder_limud/user_files/errors.log"
cp -r $HERE/zz_check "$BASE/addons21/"
if [ "$3" = "noplaces" ]; then
  echo '{"config": {"places_enabled": false}}' > "$BASE/addons21/seder_limud/meta.json"
  export SL_NOPLACES=1
fi
if [ "$3" = "upgrade" ]; then
  echo '{"config": {"replace_home": true, "daily_goal": 30, "daily_goal_from_1x": 41, "rtl": true}}' \
    > "$BASE/addons21/seder_limud/meta.json"
  export SL_UPGRADE=1
fi
${PYTHON:-python3} -I - "$BASE" <<'PY'
import sys
from aqt.profiles import ProfileManager
pm = ProfileManager(ProfileManager.get_created_base_folder(sys.argv[1]))
pm.setupMeta(); pm.create("User 1"); pm.setLang("he_IL")
PY
SL_OUT="$OUT" QT_QPA_PLATFORM=offscreen QTWEBENGINE_CHROMIUM_FLAGS="--no-sandbox" PYTHONUNBUFFERED=1 \
  timeout 600 ${PYTHON:-python3} -I $HERE/run.py -b "$BASE" -p "User 1" > "$OUT/anki_stdout.txt" 2>&1 || echo "anki exit $?"
cp "$BASE/addons21/seder_limud/user_files/errors.log" "$OUT/errors.log" 2>/dev/null || true
rm -rf "$BASE"
${PYTHON:-python3} -I - "$OUT" <<'PY'
import json, sys, os
p = os.path.join(sys.argv[1], "checks.json")
if not os.path.exists(p):
    print("NO RESULTS – see anki_stdout.txt"); sys.exit(1)
c = json.load(open(p, encoding="utf-8"))
bad = [x for x in c if not x["ok"]]
for x in bad:
    print("FAIL", x["name"], "|", x["detail"])
s = json.load(open(os.path.join(sys.argv[1], "snapshot.json"), encoding="utf-8"))
print(f"{len(c) - len(bad)}/{len(c)} checks passed; uncaught/step errors: {len(s.get('~errors', []))}")
for e in s.get("~errors", []):
    print("  ", e)
sys.exit(1 if bad or s.get("~errors") else 0)
PY
