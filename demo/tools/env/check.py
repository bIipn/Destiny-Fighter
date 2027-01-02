"""Counts what the lot costs and looks for things that are missing. Reads only the finished files:

    python3 check.py            (add "models" for the list of what is drawn most)
"""

import collections
import os
import struct
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ASSETS = os.path.join(HERE, "..", "..", "assets")
ENV = os.path.join(ASSETS, "env")
LIMITS = {"triangles": 1_200_000, "draws": 150, "megabytes": 35.5}  # draws: without the people, who take about 70 more
MARKS = """boone_start truck_start cooler tape bumper ofelia wyatt strother driver corner_boone corner_lonnie corner_truck
payoff_lonnie payoff_boone payoff_truck kid""".split()
BY_NAME = {"ice_bag", "phone", "pebble_1", "pebble_2", "pebble_3"}  # the game places these itself
BY_NAME |= {"cash_" + n for n in ("note_1", "note_2", "heap", "heap_big", "stack", "wad", "500", "folded")}
LATER = lambda i: i % 7 == 0  # the trucks still there an hour later, counted from 1


def head(name):
    """Bounding box, materials and triangles of a model, without reading its points."""
    with open(os.path.join(ENV, name), "rb") as f:
        d = f.read(56)
        parts = struct.unpack_from("<8I", d)[4]
        box = np.frombuffer(d, "<f4", 6, 32).reshape(2, 3)
        subs = [struct.unpack("<48s2I", f.read(56)) for _ in range(parts)]
    return box, [(m.split(b"\0")[0].decode(), n // 3) for m, _, n in subs]


def read_scene():
    models, things, marks, seats = {}, [], [], 0
    for text in open(os.path.join(ENV, "scene.txt")):
        w = text.split("#")[0].split()
        if not w:
            continue
        opt = dict(q.split("=", 1) for q in w if "=" in q)
        if w[0] == "mesh":
            models[w[1]] = head(w[2])
        elif w[0] in ("put", "truck"):
            place = [float(q) for q in w[2:6]]
            number = 1 + sum(t[4] == "truck" for t in things) if w[0] == "truck" else int(opt.get("on", 0))
            things.append((w[1], np.array(place[:3]), np.radians(place[3]), float(opt.get("scale", 1)), w[0], number))
        elif w[0] == "mark":
            marks.append(w[1])
        seats += w[0] == "seat"
    return models, things, marks, seats


def visible(models, things, eye, at, fov, aspect=16 / 9):
    """The same test as the renderer's: a ball around each thing against the sides of the picture. Returns {model: copies}."""
    eye, at = np.array(eye, float), np.array(at, float)
    unit = lambda v: v / np.linalg.norm(v)
    ahead = unit(at - eye)
    right = unit(np.cross(ahead, (0, 1, 0)))
    up = np.cross(right, ahead)
    k = np.tan(np.radians(fov) / 2) * aspect
    sides = unit(np.cross(ahead + right * k, up)), unit(np.cross(up, ahead - right * k))
    seen = collections.Counter()
    for name, p, yaw, scale, _, _ in things:
        box, _ = models[name]
        c, s = np.cos(yaw), np.sin(yaw)
        m = box.mean(0) * scale
        q = p + (m[0] * c + m[2] * s, m[1], -m[0] * s + m[2] * c) - eye
        r = np.linalg.norm(box[1] - box[0]) / 2 * scale
        if q @ ahead > -r and q @ sides[0] < r and q @ sides[1] < r:
            seen[name] += 1
    return seen


def main():
    models, things, marks, seats = read_scene()
    bad = ["no mark called " + m for m in MARKS if m not in marks]
    used = {t[0] for t in things}
    bad += ["%s is never placed" % m for m in models if m not in used | BY_NAME]
    materials = {}
    for text in open(os.path.join(ASSETS, "materials", "env.txt")):
        w = text.split("#")[0].split()
        if w:
            materials[w[0]] = {q.split("=", 1)[1] for q in w if q.startswith(("albedo=", "normal=", "orm=", "emissive="))}
    wanted = {m for _, parts in models.values() for m, _ in parts}
    bad += ["no material called " + m for m in sorted(wanted - set(materials))]
    bad += ["material %s is not used" % m for m in sorted(set(materials) - wanted)]
    pictures = {p for v in materials.values() for p in v}
    bad += ["no picture called " + p for p in sorted(pictures) if not os.path.exists(os.path.join(ASSETS, p))]
    known = {os.path.basename(p) for p in pictures} | {m + ".dfm" for m in models} | {"scene.txt"}
    bad += ["%s is not used" % f for f in sorted(os.listdir(ENV)) if f not in known]

    size = sum(os.path.getsize(os.path.join(ENV, f)) for f in os.listdir(ENV)) / 1e6
    faces = {m: sum(n for _, n in parts) for m, (_, parts) in models.items()}
    total = sum(faces[t[0]] for t in things)
    later = [t for t in things if not t[5] or LATER(t[5])]
    print("%d trucks and other things, %d seats, %d models, %.1f MB" % (len(things), seats, len(models), size))
    print("%d triangles with every copy, %d an hour later" % (total, sum(faces[t[0]] for t in later)))
    worst = 0, None
    for label, crowd in (("fight", things), ("later", later)):
        row = []
        for a in range(0, 360, 30):
            d = np.array([np.sin(np.radians(a)), 0, np.cos(np.radians(a))])
            seen = visible(models, crowd, -2.4 * d + (0, 1.35, 0), 2.0 * d + (0, 1.25, 0), 44)
            n = sum(len(models[m][1]) for m in seen)
            row.append("%d" % n)
            worst = max(worst, (n, a, seen), key=lambda q: q[0])
        print("draws, %s, looking every 30 degrees: %s" % (label, " ".join(row)))
    if "models" in sys.argv:
        print("at %d degrees:" % worst[1])
        for m in sorted(worst[2], key=lambda m: -len(models[m][1])):
            print("  %2d  %-18s x%-3d %s" % (len(models[m][1]), m, worst[2][m], " ".join(q for q, _ in models[m][1])))
    for what, value in (("triangles", total), ("draws", worst[0]), ("megabytes", size)):
        if value > LIMITS[what]:
            bad.append("too many %s: %.4g, the limit is %.4g" % (what, value, LIMITS[what]))
    print("\n".join("CHECK: " + b for b in bad) or "nothing missing")
    return len(bad)


if __name__ == "__main__":
    sys.exit(min(main(), 1))
