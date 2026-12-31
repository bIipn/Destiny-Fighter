#!/usr/bin/env python3
"""Makes the game's files small enough for a web page.

  python3 pack.py <assets folder> <out folder>

The page uses the phone renderer, which has small models of its own (assets/lite): the big ones stay at home. Big pictures are halved (nobody sees the crowd from close by, so theirs twice), everything is joined into a few gzip packs, and packs.json says what is where.
"""
import gzip, hashlib, io, json, os, sys
from concurrent.futures import ThreadPoolExecutor
from PIL import Image

PACK = 22_000_000                      # aim for packs of about this size once squeezed
KEEP = {".dfm", ".dfl", ".dfa", ".jpg", ".png", ".ogg", ".txt", ".vert", ".frag", ".glsl", ".ttf", ".rig"}


FRIENDS, BEASTS = ("everett", "nathan", "jonathan", "billy"), ("tizon", "thicket", "chupa", "sabine", "lechuza", "jack", "pumpjack", "marfa")


def turn(name, sounds):
    """0: needed for the menu and the story. The fighters of Versus come after that, while the game already runs: 1 the people and the sounds of Versus, 2 the creatures."""
    parts = name.split("/")
    if name in sounds:
        return 1
    if parts[0] == "anim" and len(parts) > 2:
        who = parts[1]
    elif parts[0] in ("characters", "lite"):
        who = parts[1].split(".")[0].split("_")[0]
    else:
        return 0
    return 1 if who in FRIENDS or who == "vs" else 2 if who in BEASTS else 0


def workshop(root):
    """Who is still being worked on (assets/workshop.txt): nothing with his name on it goes out."""
    path = os.path.join(root, "workshop.txt")
    away = {row.strip() for row in open(path, encoding="utf8") if row.strip() and row[0] != "#"} if os.path.exists(path) else set()
    return lambda name: any(word in away for part in name.split("/") for word in part.split(".")[0].split("_"))


def small(path):
    """The bytes to ship for one file."""
    ext = os.path.splitext(path)[1]
    if ext not in (".jpg", ".png"):
        return open(path, "rb").read()
    im = Image.open(path)
    most = 512 if os.path.basename(path).startswith("crowd") else 1024
    while max(im.size) > most:
        im = im.resize((im.width // 2, im.height // 2), Image.LANCZOS)
    out = io.BytesIO()
    if ext == ".jpg":
        im.convert("RGB").save(out, "JPEG", quality=84, optimize=True)
    else:
        im.save(out, "PNG", optimize=True)
    raw = open(path, "rb").read()
    return out.getvalue() if len(out.getvalue()) < len(raw) else raw


def main():
    root, out = sys.argv[1], sys.argv[2]
    os.makedirs(out, exist_ok=True)
    names = sorted(os.path.relpath(os.path.join(d, f), root) for d, _, fs in os.walk(root) for f in fs if os.path.splitext(f)[1] in KEEP
                   and os.path.relpath(d, root).split(os.sep)[0] != "private"      # names that are nobody else's business stay at home
                   and not (f.endswith(".dfm") and os.path.exists(os.path.join(root, "lite", f[:-1] + "l"))))
    away = workshop(root)
    names = [n for n in names if not away(n)]
    listed = os.path.join(root, "audio/versus_only.txt")          # the recordings nobody hears before Versus
    sounds = {row.strip() for row in open(listed, encoding="utf8") if row.strip() and row[0] != "#"} if os.path.exists(listed) else set()
    names.sort(key=lambda n: (turn(n, sounds), n))
    with ThreadPoolExecutor(2) as pool:
        data = list(pool.map(lambda n: small(os.path.join(root, n)), names))
    packs, files, buf, squeezed, now = [], [], bytearray(), 0, 0

    def close():
        nonlocal buf, squeezed
        if not buf:
            return
        z = gzip.compress(bytes(buf), 6, mtime=0)
        name = f"pack{len(packs)}-{hashlib.sha1(z).hexdigest()[:8]}.bin"      # new content, new name: a page that is open while a new version goes up never mixes the two
        open(os.path.join(out, name), "wb").write(z)
        packs.append({"name": name, "bytes": len(z), "full": len(buf), "turn": now})
        buf, squeezed = bytearray(), 0

    for n, d in zip(names, data):
        guess = len(d) if n.endswith((".jpg", ".png", ".ogg")) else int(len(d) * 0.62)
        if squeezed + guess > PACK or turn(n, sounds) != now:
            close()
            now = turn(n, sounds)
        files.append([n, len(packs), len(buf), len(d)])
        buf += d
        squeezed += guess
    close()
    json.dump({"packs": packs, "files": files}, open(os.path.join(out, "packs.json"), "w"), separators=(",", ":"))
    print(len(files), "files,", ", ".join(f"{p['name']} {p['bytes'] / 1e6:.1f} MB" for p in packs))


main()
