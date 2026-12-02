"""Import every module of the add-on (without running Anki) to catch import / name errors.
usage: python import_all.py <site-packages> <addon_dir>"""
import importlib
import os
import site
import sys
import traceback
import types

site.addsitedir(sys.argv[1])
addon = os.path.abspath(sys.argv[2])
pkg = types.ModuleType("seder_limud")
pkg.__path__ = [addon]
sys.modules["seder_limud"] = pkg
bad = 0
n = 0
for root, dirs, files in os.walk(addon):
    dirs[:] = [d for d in dirs if d not in ("__pycache__", "web", "user_files")]
    for f in files:
        if not f.endswith(".py"):
            continue
        rel = os.path.relpath(os.path.join(root, f), addon)[:-3].replace(os.sep, ".")
        if rel == "__init__":
            continue
        name = "seder_limud." + rel.removesuffix(".__init__")
        n += 1
        try:
            importlib.import_module(name)
        except Exception:
            bad += 1
            print("FAIL", name, traceback.format_exc().strip().splitlines()[-1])
print(f"{n - bad}/{n} modules import")
