"""Pack the add-on folder into an .ankiaddon (like build.py): no meta.json, __pycache__, errors.log or
other user files (user_files/README.txt stays, so the folder exists).
usage: python pack.py <addon_dir> <out.ankiaddon>"""
import os
import sys
import zipfile

src, out = sys.argv[1], sys.argv[2]
n = 0
with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
    for root, dirs, files in os.walk(src):
        dirs[:] = [d for d in dirs if d != "__pycache__"]
        rel_root = os.path.relpath(root, src)
        if rel_root == ".":  # (the GitHub repository: the add-on is its root; dev/ and git files are not packed)
            dirs[:] = [d for d in dirs if d not in ("dev", ".git", ".github")]
        for f in files:
            rel = os.path.normpath(os.path.join(rel_root, f)).replace("\\", "/")
            if rel in ("meta.json", "README.md", ".gitignore") or f.endswith(".pyc"):
                continue
            if rel.startswith("user_files/") and rel != "user_files/README.txt":
                continue
            z.write(os.path.join(root, f), rel)
            n += 1
print(n, "files ->", out, os.path.getsize(out), "bytes")
