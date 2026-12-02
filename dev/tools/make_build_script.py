"""Write a standalone build script: it turns the previous .ankiaddon into the new one (for someone who can't
download a big file but can run Python). The script checks the previous file's SHA-256, carries the changed and new
files inside it (zlib + base64) and the list of removed ones, and checks every output file's SHA-256.

usage: python make_build_script.py <previous.ankiaddon> <new add-on folder> <out build_….py>"""
import base64
import hashlib
import os
import sys
import zipfile
import zlib

SKIP_DIRS = {"__pycache__", ".git"}


def folder_files(root):
    out = {}
    for r, ds, fs in os.walk(root):
        ds[:] = [d for d in ds if d not in SKIP_DIRS]
        for f in fs:
            p = os.path.join(r, f)
            rel = os.path.relpath(p, root).replace("\\", "/")
            if rel == "meta.json" or (rel.startswith("user_files/") and rel != "user_files/README.txt"):
                continue
            out[rel] = open(p, "rb").read()
    return out


def main():
    prev, new_dir, out = sys.argv[1:4]
    raw = open(prev, "rb").read()
    prev_sha = hashlib.sha256(raw).hexdigest()
    z = zipfile.ZipFile(prev)
    old = {n: z.read(n) for n in z.namelist() if not n.endswith("/")}
    new = folder_files(new_dir)
    changed = {n: b for n, b in new.items() if old.get(n) != b}
    removed = sorted(n for n in old if n not in new)
    shas = {n: hashlib.sha256(b).hexdigest() for n, b in new.items()}
    import json
    ver = json.loads(new["manifest.json"]).get("human_version", "new")
    pver = json.loads(old.get("manifest.json", b"{}") or b"{}").get("human_version", "previous")
    blob = base64.b64encode(zlib.compress(json.dumps(
        {n: base64.b64encode(b).decode() for n, b in changed.items()}).encode(), 9)).decode()
    lines = [blob[i:i + 100] for i in range(0, len(blob), 100)]
    script = f'''"""Builds סדר לימוד {ver} from {pver} (seder_limud_v{pver}.ankiaddon), without downloading the new file.

usage: python {os.path.basename(out)} <seder_limud_v{pver}.ankiaddon> [output folder]
It checks that the input is exactly {pver} (SHA-256), adds / replaces {len(changed)} files, removes {len(removed)}, and checks
every file of the result. Writes seder_limud_v{ver}.ankiaddon next to the input (or in the output folder)."""
import base64
import hashlib
import json
import os
import sys
import zipfile
import zlib

PREVIOUS_SHA256 = "{prev_sha}"
REMOVED = {removed!r}
RESULT_SHA256 = {json.dumps(shas, indent=0, ensure_ascii=False)}
DATA = (
''' + "\n".join(f'    "{x}"' for x in lines) + f'''
)


def main():
    src = sys.argv[1]
    raw = open(src, "rb").read()
    if hashlib.sha256(raw).hexdigest() != PREVIOUS_SHA256:
        sys.exit("The input is not seder_limud_v{pver}.ankiaddon as published (its SHA-256 differs) – nothing written.")
    z = zipfile.ZipFile(src)
    files = {{n: z.read(n) for n in z.namelist() if not n.endswith("/")}}
    for n in REMOVED:
        files.pop(n, None)
    changed = json.loads(zlib.decompress(base64.b64decode("".join(DATA))))
    for n, b in changed.items():
        files[n] = base64.b64decode(b)
    bad = [n for n, h in RESULT_SHA256.items() if hashlib.sha256(files.get(n, b"")).hexdigest() != h]
    extra = [n for n in files if n not in RESULT_SHA256]
    if bad or extra:
        sys.exit(f"Check failed – nothing written. Different: {{bad[:5]}} Unexpected: {{extra[:5]}}")
    folder = sys.argv[2] if len(sys.argv) > 2 else os.path.dirname(os.path.abspath(src))
    dst = os.path.join(folder, "seder_limud_v{ver}.ankiaddon")
    with zipfile.ZipFile(dst, "w", zipfile.ZIP_DEFLATED) as out:
        for n in sorted(files):
            out.writestr(n, files[n])
    print(f"Written: {{dst}} ({{len(files)}} files, every one checked)")


if __name__ == "__main__":
    main()
'''
    with open(out, "w", encoding="utf-8", newline="\n") as f:
        f.write(script)
    print(f"{out}: {len(changed)} changed / new, {len(removed)} removed, {len(script) // 1024} KB")


if __name__ == "__main__":
    main()
