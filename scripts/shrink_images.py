#!/usr/bin/env python3
"""Shrink post images in place: max 1400px wide, JPEG q82, optimised PNG
(palette-quantised when it has <=256 colours). GIFs are left alone.
Keeps a file only if the result is smaller.

Usage: python3 scripts/shrink_images.py content/blog
Requires: pillow
"""
import sys, io
from pathlib import Path
from PIL import Image

MAXW = 1400
root = Path(sys.argv[1])
before = after = 0
for f in sorted(root.rglob("*")):
    ext = f.suffix.lower()
    if ext not in (".jpg", ".jpeg", ".png"):
        continue
    orig = f.read_bytes()
    before += len(orig)
    im = Image.open(io.BytesIO(orig))
    if im.width > MAXW:
        im = im.resize((MAXW, round(im.height * MAXW / im.width)), Image.LANCZOS)
    buf = io.BytesIO()
    if ext == ".png":
        if im.mode not in ("RGB", "RGBA", "L", "LA", "P"):
            im = im.convert("RGBA")
        # Screenshots/diagrams rarely need >256 colours; quantize only if it stays visually lossless-ish.
        colors = im.convert("RGBA").getcolors(maxcolors=256)
        if colors is not None:
            im = im.convert("RGBA").quantize(colors=len(colors))
        im.save(buf, "PNG", optimize=True)
    else:
        im.convert("RGB").save(buf, "JPEG", quality=82, optimize=True, progressive=True)
    new = buf.getvalue()
    if len(new) < len(orig):
        f.write_bytes(new)
        after += len(new)
    else:
        after += len(orig)
print(f"{before/1e6:.1f} MB -> {after/1e6:.1f} MB")
