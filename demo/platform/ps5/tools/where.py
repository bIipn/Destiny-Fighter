#!/usr/bin/env python3
"""Turns the numbers of a crash report in headlights.log into function names and lines.

    where.py <headlights.log> [folder with the symbols, default demo/dist/ps5/symbols]

Every build of build.sh leaves its symbols there under the build's name, which is also in the first line of the log.
SPDX-License-Identifier: GPL-3.0-or-later"""
import gzip, json, re, shutil, subprocess, sys, tempfile
from pathlib import Path

if len(sys.argv) not in (2, 3): sys.exit(__doc__)
log = Path(sys.argv[1]).read_text(errors="replace")
folder = Path(sys.argv[2]) if len(sys.argv) == 3 else Path(__file__).resolve().parents[3] / "dist/ps5/symbols"

build = None                                           # a log can hold several starts, each with its own build
with tempfile.TemporaryDirectory() as temp:
    ready = {}

    def symbols(name):
        if name not in ready:
            ready[name] = None; packed = [p for p in (folder / f"{name}.elf.gz", folder / "given" / f"{name}.elf.gz") if p.exists()]      # given: builds that somebody got as a zip
            if packed:
                ready[name] = Path(temp) / f"{name}.elf"
                with gzip.open(packed[0]) as src, open(ready[name], "wb") as dst: shutil.copyfileobj(src, dst)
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
        told = subprocess.run(["llvm-symbolizer-18", "--obj", str(file), "--output-style=JSON", *asked], capture_output=True, text=True).stdout
        for n, found in zip(numbers, json.loads(told)):
            frames = [(f["FunctionName"] or "?", "/".join(f["FileName"].split("/")[-2:]) + f":{f['Line']}") for f in found.get("Symbol", [])]
            if not frames: print(f"        {n:8x}  ?"); continue
            function, place = frames[-1]                # the real function; the others were built into it
            print(f"        {n:8x}  {function[:110]}, {place}" + (f", in {frames[0][0][:60]} ({frames[0][1]})" if len(frames) > 1 else ""))
