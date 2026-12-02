"""Run tests_v2/unit.py with the Anki packages from the venv on the path (and UTF-8 output)."""
import runpy
import site
import sys

site.addsitedir(sys.argv[1])
sys.stdout.reconfigure(encoding="utf-8")
sys.argv = [sys.argv[2], sys.argv[3]]
runpy.run_path(sys.argv[0], run_name="__main__")
