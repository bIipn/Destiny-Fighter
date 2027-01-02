#!/usr/bin/env python3
"""Makes the game's files small enough for a web page.

  python3 pack.py <assets folder> <out folder>

The page uses the phone renderer, which has small models of its own (assets/lite): the big ones stay at home. No picture is larger than that renderer uses it, everything is joined into a few gzip packs, and packs.json says what is where.
The first packs hold the menu and the story. The rest comes while the game already runs: the people of Versus, the creatures, and every place but the lot as a pack of its own, which the page also fetches out of turn when somebody wants to go there.
"""
import gzip, hashlib, io, json, os, sys
from concurrent.futures import ThreadPoolExecutor
from PIL import Image

PACK = 22_000_000                      # aim for packs of about this size once squeezed
KEEP = {".dfm", ".dfl", ".dfa", ".jpg", ".png", ".ogg", ".txt", ".vert", ".frag", ".glsl", ".ttf", ".rig"}
FRIENDS, BEASTS = ("everett", "nathan", "jonathan", "billy", "raul"), ("tizon", "thicket", "chupa", "sabine", "lechuza", "jack", "pumpjack", "marfa")
FIGHTERS = FRIENDS + BEASTS + ("boone", "truck")
PARTY = ("ruby", "della", "party")                              # who and what comes only when a friend celebrates
LOT = {f"crowd{i:02d}" for i in range(1, 15)}                  # the people of the lot, who may also turn up elsewhere
WIDE = ("caliche", "tracks", "worn", "props", "signs", "truck_paint", "truck_parts")      # the lot's pictures that cover the most of the screen
EVERYTHING, PEOPLE, CREATURES, PLACES = range(4)               # the turns


def rows(path):
    """The words of every line of a text file, without the remarks."""
    if os.path.exists(path):
        for line in open(path, encoding="utf8"):
            if w := line.split("#")[0].split():
                yield w


def turn(name, late):
    parts = name.split("/")
    if name in late or name.startswith(("ui/places/", "props/party/")):
        return PEOPLE
    if parts[0] == "anim" and len(parts) > 2:
        who = parts[1]
    elif parts[0] in ("characters", "lite"):
        who = parts[1].split(".")[0].split("_")[0]
    else:
        return EVERYTHING
    return PEOPLE if who in FRIENDS + PARTY or who == "vs" else CREATURES if who in BEASTS else EVERYTHING


def workshop(root):
    """Who is still being worked on (assets/workshop.txt): nothing with his name on it goes out."""
    away = {w[0] for w in rows(os.path.join(root, "workshop.txt"))}
    return lambda name: any(word in away for part in name.split("/") for word in part.split(".")[0].split("_"))


def places(root, names):
    """For every place but the lot: the files that only places need. Its models and pictures, and the people and recordings its scene.txt asks for. What two places share lies in both packs, so that each is complete."""
    heard = {w[0]: [f"audio/{f}" for f in w[1:] if f.endswith(".ogg")] for w in rows(os.path.join(root, "audio/sounds.txt"))}
    out = {}
    for id in sorted({n.split("/")[1] for n in names if n.startswith("env/") and n.endswith("/scene.txt")}):
        people, sounds = set(), {n for n in heard if n.startswith(f"shout_{id}")}
        for w in rows(os.path.join(root, "env", id, "scene.txt")):
            if w[0] == "people":
                people |= set(w[1:]) - LOT
            elif w[0] == "under":
                sounds |= {n for n in heard if n.endswith("_" + w[1])}
            elif w[0] == "source":
                sounds.add(w[1])
            sounds |= {n for x in w if x.startswith(("bed=", "far=", "sound=")) for n in x.split("=")[1].split(",")}
        files = {f for n in sounds for f in heard.get(n, ()) if f.startswith("audio/places/")}
        out[id] = [n for n in names if n.startswith((f"env/{id}/", f"lite/{id}/")) or n in files or (n.startswith(("characters/", "lite/")) and n.count("/") == 1 and n.split("/")[1].split(".")[0].split("_")[0] in people)]
    return out


def large(root):
    """The pictures of places that the phone renderer uses at their full 1024 dots: grounds, and what their materials.txt calls large."""
    out = set()
    for d, _, fs in os.walk(os.path.join(root, "env")):
        if "materials.txt" in fs:
            for w in rows(os.path.join(d, "materials.txt")):
                flags = {f for x in w if x.startswith("flags=") for f in x[6:].split(",")}
                if flags & {"ground", "floor", "large"}:
                    out |= {os.path.normpath(os.path.join(root if "/" in p else d, p)) for x in w if x.startswith(("albedo=", "normal=", "orm=", "emissive=")) for p in [x.split("=")[1]]}
    return out


def largest(path, full):
    """The size at which the phone renderer uses a picture (src/gfx/lite_people.cpp and lite_world.cpp). A larger file would only take longer to come and to open."""
    stem, folder = os.path.basename(path).split(".")[0], os.path.normpath(os.path.dirname(path)).split(os.sep)
    who, part = (stem.split("_") + [""])[:2]
    if folder[-1] == "env":
        return 1024 if stem.startswith(WIDE) else 512
    if folder[-2] == "env":
        return 1024 if os.path.normpath(path) in full else 512
    if stem.endswith("_glow"):
        return 512
    if who.startswith("crowd"):
        return (512 if part in ("head", "body") else 256) // (2 if stem.endswith("_n") else 1)
    return 1024 if who in FIGHTERS and part in ("head", "body") else 512


def small(path, full):
    """The bytes to ship for one file."""
    ext = os.path.splitext(path)[1]
    raw = open(path, "rb").read()
    if ext not in (".jpg", ".png"):
        return raw
    im, out = Image.open(path), io.BytesIO()
    if "/ui/places/" in path:                                   # the postcard of a place fills the whole screen
        im.convert("RGB").resize((960, 540), Image.LANCZOS).save(out, "JPEG", quality=82, optimize=True)
        return out.getvalue()
    most = largest(path, full)
    while max(im.size) > most:
        half = (im.width // 2, im.height // 2)
        im = Image.merge("RGBA", [c.resize(half, Image.LANCZOS) for c in im.split()]) if im.mode == "RGBA" else im.resize(half, Image.LANCZOS)      # hair: the colour under the clear parts must stay, or it gets a dark rim
    if ext == ".jpg":
        im.convert("RGB").save(out, "JPEG", quality=84 if most > 512 else 88, optimize=True)
    else:
        im.save(out, "PNG", optimize=True)
    return out.getvalue() if len(out.getvalue()) < len(raw) else raw


def twin(root, name):
    """The small copy of a big model."""
    return os.path.join(root, "lite", *name.split("/")[1:])[:-1] + "l"


def main():
    root, out = sys.argv[1], sys.argv[2]
    os.makedirs(out, exist_ok=True)
    names = sorted(os.path.relpath(os.path.join(d, f), root) for d, _, fs in os.walk(root) for f in fs if os.path.splitext(f)[1] in KEEP
                   and os.path.relpath(d, root).split(os.sep)[0] != "private")      # names that are nobody else's business stay at home
    away = workshop(root)
    names = [n for n in names if not away(n) and not (n.endswith(".dfm") and os.path.exists(twin(root, n)))]
    late = {w[0] for w in rows(os.path.join(root, "audio/versus_only.txt"))}          # the recordings nobody hears before Versus
    there, full = places(root, names), large(root)
    only = {n for n in names if n.startswith("audio/places/") or (n.startswith("env/") and n.count("/") > 1) or (n.startswith("lite/") and n.count("/") > 1 and not n.startswith("lite/party/")) or (n.startswith(("characters/crowd", "lite/crowd")) and n.split("/")[1][:7] not in LOT)}
    if lost := only - {n for fs in there.values() for n in fs}:
        print(f"left at home, no place asks for them: {len(lost)} files, for example {min(lost)}")
    plan = [(turn(n, late), "", n) for n in names if n not in only] + [(PLACES, id, n) for id, fs in there.items() for n in fs]
    plan.sort()
    wanted = sorted({n for _, _, n in plan})
    with ThreadPoolExecutor(2) as pool:
        data = dict(zip(wanted, pool.map(lambda n: small(os.path.join(root, n), full), wanted)))
    packs, files, buf, squeezed, now = [], [], bytearray(), 0, (0, "")

    def close():
        nonlocal buf, squeezed
        if not buf:
            return
        z = gzip.compress(bytes(buf), 6, mtime=0)
        name = f"pack{len(packs)}-{hashlib.sha1(z).hexdigest()[:8]}.bin"      # new content, new name: a page that is open while a new version goes up never mixes the two
        open(os.path.join(out, name), "wb").write(z)
        packs.append({"name": name, "bytes": len(z), "full": len(buf), "turn": now[0]} | ({"place": now[1]} if now[1] else {}))
        buf, squeezed = bytearray(), 0

    for t, place, n in plan:
        d = data[n]
        guess = len(d) if n.endswith((".jpg", ".png", ".ogg")) else int(len(d) * 0.62)
        if (squeezed + guess > PACK and not place) or (t, place) != now:      # a place is always one pack: it is there or it is not
            close()
            now = (t, place)
        files.append([n, len(packs), len(buf), len(d)])
        buf += d
        squeezed += guess
    close()
    json.dump({"packs": packs, "files": files}, open(os.path.join(out, "packs.json"), "w"), separators=(",", ":"))
    print(len(files), "files,", ", ".join(f"{p['name']} {p['bytes'] / 1e6:.1f} MB (turn {p['turn']}{' ' + p['place'] if 'place' in p else ''})" for p in packs))


main()
