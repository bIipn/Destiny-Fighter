#!/usr/bin/env python3
"""Looks over the finished app folder before it goes to the console. Nobody here can run a PS5, so this checks everything
that can be checked without one: the program file, what it asks the console for, param.json, the pictures, the file list.

    check_app.py <app folder> <toolchain folder>

The rules for the program file come from tools/inspect.ps1 of ps5-native-app-boilerplate
(Copyright (C) 2026 BlackBearReloaded, GPL-3.0-or-later).
SPDX-License-Identifier: GPL-3.0-or-later"""
import base64, hashlib, json, os, re, struct, subprocess, sys, tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
LIBC_PRX = "e6ff45d1"                 # the start of the sha256 of the loader file made from the reference sources; setup_toolchain.sh checks all of it
bad = 0


def ok(text): print("  ok    " + text)
def note(text): print("  note  " + text)
def fail(text):
    global bad
    bad += 1
    print("  BAD   " + text)
def check(right, text, otherwise=""): ok(text) if right else fail(otherwise or text)


# ---------------------------------------------------------------- the program file
LOAD, DYNAMIC, NOTE, PROCPARAM, COMMENT = 1, 2, 4, 0x61000001, 0x6fffff00

class Elf:
    def __init__(self, data):
        self.data = data
        self.phoff, self.phnum, self.phentsize = self.u64(0x20), self.u16(0x38), self.u16(0x36)
        self.headers = [struct.unpack_from("<IIQQQQQQ", data, self.phoff + i * 56) for i in range(self.phnum)]
        # one header: type, flags, offset, address, physical address, size in the file, size in memory, alignment
    def u16(self, at): return struct.unpack_from("<H", self.data, at)[0]
    def u32(self, at): return struct.unpack_from("<I", self.data, at)[0]
    def u64(self, at): return struct.unpack_from("<Q", self.data, at)[0]
    def text(self, at): return self.data[at:self.data.index(b"\0", at)].decode()
    def offset(self, address):
        for kind, _, offset, start, _, size, _, _ in self.headers:
            if kind == LOAD and start <= address < start + size: return offset + address - start
        raise ValueError(f"nothing is loaded at {address:#x}")


def check_container(data):
    """The signed wrapper around the program (FSELF)."""
    entries, start = struct.unpack_from("<H", data, 0x18)[0], 0
    start = 0x20 + 0x20 * entries
    check(struct.unpack_from("<I", data)[0] == 0x1D3D154F and data[start:start + 4] == b"\x7fELF", "eboot.bin is a wrapped PS5 program")
    phoff, phnum = struct.unpack_from("<Q", data, start + 0x20)[0], struct.unpack_from("<H", data, start + 0x38)[0]
    marker = (start + phoff + 0x38 * phnum + 15 & ~15) + 8
    check(struct.unpack_from("<Q", data, marker)[0] == 1, "it carries the mark kstuff looks for")


def check_elf(elf):
    check(elf.data[7] == 9 and elf.data[8] == 2 and elf.u16(0x10) == 0xfe10 and elf.phentsize == 0x38, "its header is that of a PS5 program")
    linking = [h for h in elf.headers if h[0] == LOAD and h[1] == 0]; mapped = [h for h in elf.headers if h[0] == LOAD and h[1] != 0]
    check(len(linking) == 1, "one part for the linker")
    wrong = [h for h in mapped if h[7] != 0x4000 or h[6] < h[5] or h[1] not in (1, 4, 6) or h[2] % h[7] != h[3] % h[7]]
    check(mapped and not wrong, f"{len(mapped)} parts to load, all aligned: " + ", ".join(f"{'code' if h[1] == 1 else 'constants' if h[1] == 4 else 'data'} {h[6] / 1e6:.1f} MB" for h in mapped))
    end = 0
    for h in sorted(mapped, key=lambda h: h[3]):
        if h[3] < end: fail(f"two parts share the memory at {h[3]:#x}")
        end = h[3] + h[6]
    check(all(h[6] == 0 and h[7] == 0x10 for h in elf.headers if h[0] == COMMENT) and all(h[6] == 0 for h in elf.headers if h[0] == NOTE and h[3] == 0), "comment parts take no memory")
    code = [h for h in mapped if h[1] == 1]
    check(any(h[3] <= elf.u64(0x18) < h[3] + h[6] for h in code), "it starts inside its own code")
    param = next((h for h in elf.headers if h[0] == PROCPARAM), None)
    check(param is not None and elf.data[param[2] + 8:param[2] + 12] == b"ORBI", "it carries its process parameters")
    if param: ok(f"built for module version {elf.u32(param[2] + 0x14):#010x}, companion {elf.u32(param[2] + 0x10):#010x}")


ALPHABET = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+-"
def short_name(function):             # how the console writes the name of a function
    digest = hashlib.sha1(function.encode() + bytes.fromhex("518D64A635DED8C1E6B039B1C3E55230")).digest()[:8][::-1]
    return base64.b64encode(digest).decode()[:11].replace("/", "-")


def imports(elf, stubs):
    """Everything the program asks the console for: a set of (module, function)."""
    known = {}
    for library in sorted(stubs.glob("*.so")):
        for name in subprocess.run(["llvm-nm-18", "-D", "--defined-only", "--format=just-symbols", str(library)], capture_output=True, text=True).stdout.split(): known.setdefault(short_name(name), name)
    dynamic = next(h for h in elf.headers if h[0] == DYNAMIC)
    tags = [struct.unpack_from("<QQ", elf.data, dynamic[2] + i * 16) for i in range(dynamic[5] // 16)]
    first = lambda tag: next(v for k, v in tags if k == tag)
    strings, symbols, size = elf.offset(first(5)), elf.offset(first(6)), first(0x6100003f)
    modules = {v >> 48: elf.text(strings + (v & 0xffffffff)) for k, v in tags if k == 0x61000045}
    found = set()
    for i in range(1, size // 24):
        name = elf.text(strings + elf.u32(symbols + i * 24))
        if name.count("#") != 2: continue
        code, _, module = name.split("#"); number = 0
        for c in module: number = number * 64 + ALPHABET.index(c)
        found.add((modules.get(number, module), known.get(code, "unknown " + code)))
    return found


def check_imports(ours):
    proven, extra = set(), {}
    for line in (HERE / "reference_imports.txt").read_text().splitlines():
        if not line or line[0] == "#": continue
        module, function, *why = line.split(" ", 2); proven.add((module, function))
        if why: extra[(module, function)] = why[0]
    modules = sorted({m for m, _ in ours}); ok(f"asks for {len(ours)} functions from {len(modules)} system modules: " + ", ".join(modules))
    for module, function in sorted(ours):
        if function.startswith("unknown"): fail(f"{module}: a function without a known name ({function[8:]})")
        elif (module, function) not in proven: fail(f"{module} {function}: no program we know to run uses this one. Do without it, or write it into ps5_shims.c")
        elif (module, function) in extra: note(f"{module} {function}: {extra[(module, function)]}")
    if ours <= proven: ok("every one of them is also used by a program that runs on real consoles")


# ---------------------------------------------------------------- the files around it
def check_param(path):
    p = json.loads(path.read_text()); title = p.get("titleId", "")
    check(re.fullmatch(r"PPSA\d{5}", title) and path.parent.parent.name == title, f"title id {title}, the same as the folder's name")
    check(re.fullmatch(r"\d{5}", p.get("conceptId", "")), "concept id")
    check(re.fullmatch(r"[A-Z]{2}\d{4}-" + title + r"_00-[A-Z0-9]{16}", p.get("contentId", "")), f"content id {p.get('contentId')}")
    check(re.fullmatch(r"[1-9]\d?\.\d{3}\.\d{3}", p.get("contentVersion", "")) and re.fullmatch(r"\d{2}\.\d{2}", p.get("masterVersion", "")), f"version {p.get('contentVersion')}")
    check(isinstance(p.get("downloadDataSize"), int) and p["downloadDataSize"] > 0, f"{p.get('downloadDataSize')} MB of storage of its own, for the log")
    intents = [i.get("intentType") for i in p.get("gameIntent", {}).get("permittedIntents", [])]
    check((p.get("applicationCategoryType"), p.get("contentBadgeType")) == (0, 1) and "launchActivity" in intents, "listed as a game")
    words = p.get("localizedParameters", {}); check(bool(words.get(words.get("defaultLanguage"), {}).get("titleName")), f"name \"{words.get(words.get('defaultLanguage'), {}).get('titleName')}\"")


def check_pictures(folder):
    icon = folder / "icon0.png"
    if not icon.exists(): fail("sce_sys/icon0.png is missing")
    else:
        d = icon.read_bytes(); w, h, depth, colour, _, _, interlace = struct.unpack_from(">IIBBBBB", d, 16)
        check(d[:8] == b"\x89PNG\r\n\x1a\n" and (w, h, depth, interlace) == (512, 512, 8, 0) and colour in (2, 6), f"icon0.png {w} x {h}, {len(d) // 1024} KB")
    have = [(folder / n).exists() for n in ("pic0.dds", "pic1.dds")]
    if have == [False, False]: note("no background pictures")
    elif have != [True, True]: fail("pic0.dds and pic1.dds only work together")
    else:
        for n in ("pic0.dds", "pic1.dds"):
            d = (folder / n).read_bytes(); h, w = struct.unpack_from("<II", d, 12); kind, dimension, _, count = struct.unpack_from("<IIII", d, 128)
            check(d[:4] == b"DDS " and d[84:88] == b"DX10" and (w, h, kind, dimension, count, len(d)) == (3840, 2160, 98, 3, 1, 148 + 3840 * 2160), f"{n} {w} x {h}, BC7")


def check_files(app):
    listed = {}
    for line in (app / "assets/files.list").read_text().splitlines(): size, name = line.split(" ", 1); listed[name] = int(size)
    here = {str(f.relative_to(app)): f.stat().st_size for f in (app / "assets").rglob("*") if f.is_file() and f.name != "files.list"}
    check(listed == here and here, f"{len(here)} game files, {sum(here.values()) / 1e6:.0f} MB, all in the list the app checks")
    everything = [f for f in app.rglob("*")]; names = [str(f.relative_to(app)) for f in everything]
    check(len({n.lower() for n in names}) == len(names), "no two names differ only in capitals")
    odd = [n for n in names if not re.fullmatch(r"[A-Za-z0-9_./-]+", n)]; check(not odd, "plain file names", f"names that may not survive copying: {odd[:5]}")
    closed = [str(f) for f in everything + [app] if (os.stat(f).st_mode & 0o777) != 0o777]; check(not closed, "everyone may open every file", f"not open to everyone (the console answers CE-107750-0): {closed[:3]}")
    check(hashlib.sha256((app / "sce_module/libc.prx").read_bytes()).hexdigest().startswith(LIBC_PRX), "sce_module/libc.prx is the reference one")


def main():
    if len(sys.argv) != 3: sys.exit(__doc__)
    app, toolchain = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve(); print(f"Checking {app}")
    data = (app / "eboot.bin").read_bytes(); check_container(data)
    with tempfile.TemporaryDirectory() as folder:
        plain = Path(folder) / "eboot.elf"
        done = subprocess.run([str(toolchain / "host/ps5-native-tool"), "self", "--extract", "--file", str(app / "eboot.bin"), "--out", str(plain)], capture_output=True, text=True)
        check(done.returncode == 0, "it can be unwrapped again"); elf = Elf(plain.read_bytes())
    check_elf(elf); check_imports(imports(elf, toolchain / "sdk/target/lib"))
    named = [str(f) for f in (toolchain, HERE.parents[2]) if str(f).encode() in elf.data]; check(not named, "no folder names of this computer inside", f"it gives away folder names of this computer: {named}")
    check_param(app / "sce_sys/param.json"); check_pictures(app / "sce_sys"); check_files(app)
    print("All good." if not bad else f"{bad} BAD"); sys.exit(bad != 0)


main()
