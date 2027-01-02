#!/usr/bin/env python3
"""Every model needs its phone copy in assets/lite, or phones and the PS5's light picture go without it and nobody is told. Both builds ask this first.
    tools/phone/missing.py [assets folder]"""
import os, sys

root = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../assets")
lost = []
for where, _, files in os.walk(root):
    folder = os.path.relpath(where, root).split(os.sep)
    if folder[0] == "lite":
        continue
    for f in files:
        if f.endswith(".dfm"):
            name = f[:-4] + ".dfl"
            if not any(os.path.exists(os.path.join(root, "lite", *d, name)) for d in ([], folder[1:])):
                lost.append("/".join(folder + [f]))
if lost:
    sys.exit(f"{len(lost)} models have no phone copy, run tools/phone/build.sh: " + ", ".join(sorted(lost)[:12]))
