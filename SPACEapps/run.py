#!/usr/bin/env python3
"""Rewrite root-absolute asset paths so a built site works from a subfolder.

Run from inside SPACEapps/:
    python3 fix_paths.py          # dry run: only lists what it would change
    python3 fix_paths.py --write  # apply changes (originals saved as .bak)
"""
import re
import sys
from pathlib import Path

WRITE = "--write" in sys.argv
ASSET_DIR = Path("assets")

EXT = r"(?:jpg|jpeg|png|gif|webp|svg|glb|gltf|stl|obj|mp3|m4a|mp4|weba|wav|ogg|json|css|js|woff2?|ttf|hdr|bin)"
DIRS = r"(?:models|audio|images|assets|static|textures)"

# "/Mars.jpg"  "/models/saturn.glb"  '/audio/howto.mp3'  `/images/x.jpg`
# A single leading slash only (so "//cdn.com" and "https://..." are untouched).
JS_FILE = re.compile(r"""(["'`])/(?!/)([A-Za-z0-9_\-./ ]*\.""" + EXT + r""")(?=\1)""")
# directory prefixes built up with concatenation: "/models/" + name
JS_DIR = re.compile(r"""(["'`])/(""" + DIRS + r"""/)""")
# CSS url(/Mars.jpg), url("/Mars.jpg"); CSS resolves relative to the CSS file,
# which lives in assets/, so go up one level.
CSS_URL = re.compile(r"""url\(\s*(["']?)/(?!/)([^)"']+)\1\s*\)""")


def fix_js(text):
    hits = []

    def file_sub(m):
        hits.append(m.group(0))
        return f"{m.group(1)}./{m.group(2)}"

    def dir_sub(m):
        hits.append(m.group(0))
        return f"{m.group(1)}./{m.group(2)}"

    text = JS_FILE.sub(file_sub, text)
    text = JS_DIR.sub(dir_sub, text)
    return text, hits


def fix_css(text):
    hits = []

    def sub(m):
        hits.append(m.group(0))
        return f"url({m.group(1)}../{m.group(2)}{m.group(1)})"

    return CSS_URL.sub(sub, text), hits


def main():
    if not ASSET_DIR.is_dir():
        sys.exit("Run this from inside SPACEapps/ (no assets/ folder found here).")

    total = 0
    for path in sorted(ASSET_DIR.iterdir()):
        if path.suffix not in (".js", ".css"):
            continue
        original = path.read_text(encoding="utf-8")
        fixed, hits = (fix_js if path.suffix == ".js" else fix_css)(original)
        if not hits:
            print(f"{path}: nothing to change")
            continue
        total += len(hits)
        print(f"{path}: {len(hits)} change(s)")
        for h in sorted(set(hits)):
            print(f"    {h}")
        if WRITE:
            path.with_suffix(path.suffix + ".bak").write_text(original, encoding="utf-8")
            path.write_text(fixed, encoding="utf-8")

    print(f"\n{total} change(s) total." + ("" if WRITE else " Dry run only; re-run with --write to apply."))


if __name__ == "__main__":
    main()