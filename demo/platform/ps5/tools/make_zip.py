#!/usr/bin/env python3
"""Packs the finished app folder so that unpacking the zip onto a USB stick is all there is to do.

    make_zip.py <app folder> <INSTALL.md> <result.zip>

SPDX-License-Identifier: GPL-3.0-or-later"""
import sys, zipfile
from pathlib import Path

app, guide, result = (Path(a).resolve() for a in sys.argv[1:4]); part = result.with_name(result.name + ".part")
with zipfile.ZipFile(part, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as z:
    z.writestr("READ ME FIRST.txt", guide.read_text().replace("\n", "\r\n"))                       # a name that opens with a double click everywhere
    for f in sorted(app.rglob("*")):
        if not f.is_file(): continue
        info = zipfile.ZipInfo.from_file(f, f"homebrew/{app.name}/{f.relative_to(app)}"); info.external_attr = 0o100777 << 16; info.compress_type = zipfile.ZIP_DEFLATED
        z.writestr(info, f.read_bytes(), compresslevel=6)
with zipfile.ZipFile(part) as z:
    if broken := z.testzip(): sys.exit(f"{broken} came out damaged")
part.replace(result); print(f"{result} ({result.stat().st_size / 1e6:.0f} MB)")
