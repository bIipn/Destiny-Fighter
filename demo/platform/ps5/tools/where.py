#!/usr/bin/env python3
"""Turns the numbers of a crash report in headlights.log into function names and lines.

    where.py <headlights.log> [folder with the symbols, default demo/dist/ps5/symbols]

Every build of build.sh leaves its symbols there under the build's name, which is also in the first line of the log.
SPDX-License-Identifier: GPL-3.0-or-later"""
import gzip, re, shutil, subprocess, sys, tempfile
from pathlib import Path

if len(sys.argv) not in (2, 3): sys.exit(__doc__)
log = Path(sys.argv[1]).read_text(errors="replace")
folder = Path(sys.argv[2]) if len(sys.argv) == 3 else Path(__file__).resolve().parents[3] / "dist/ps5/symbols"

build = None                                           # a log can hold several starts, each with its own build
with tempfile.TemporaryDirectory() as temp:
    ready = {}

    def symbols(name):
        if name not in ready:
            packed = folder / f"{name}.elf.gz"; ready[name] = None
            if packed.exists():
                ready[name] = Path(temp) / name
                with gzip.open(packed) as src, open(ready[name], "wb") as dst: shutil.copyfileobj(src, dst)
        return ready[name]

    for line in log.splitlines():
        print(line)
        if m := re.search(r"Headlights for PS5, build (\S+),", line): build = m[1]
        m = re.search(r"(registers|stack) code:((?: [0-9a-f]+)+)", line)
        if not m: continue
        file = symbols(build)
        if not file: print(f"        (no symbols for build {build} in {folder})"); continue
        numbers = [int(n, 16) for n in m[2].split()]
        # What lies on the stack is where a call will come back to; the call itself is just before.
        asked = [f"{max(n - (m[1] == 'stack'), 0):#x}" for n in numbers]
        told = subprocess.run(["llvm-symbolizer-18", "--obj", str(file), "--output-style=GNU", "--functions", "--demangle", "--no-inlines", *asked], capture_output=True, text=True).stdout.splitlines()
        for n, function, place in zip(numbers, told[0::2], told[1::2]):
            print(f"        {n:8x}  {function[:110]}  {'/'.join(place.split('/')[-2:])}")
