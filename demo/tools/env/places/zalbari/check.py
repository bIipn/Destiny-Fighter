"""Counts what the high yard costs in each of its hours, and looks for what is missing, nameless or in the way. Reads only the finished files.

    check.py            (add "models" for the list of what costs most)"""

import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", ".."))
import dfio  # noqa: E402

ASSETS = os.path.normpath(os.path.join(HERE, *[".."] * 4, "assets"))
YARD, LITE = os.path.join(ASSETS, "env", "zalbari"), os.path.join(ASSETS, "lite", "zalbari")
LIMITS = {"triangles": 900_000, "draws": 120, "lights": 20, "glows": 15, "megabytes": 28, "phone megabytes": 5}  # without the people
CLEAR, LOW = 6.1, 0.25  # nothing solid higher than this stands nearer to the middle than that


def size(folder):
    return sum(os.path.getsize(os.path.join(folder, f)) for f in os.listdir(folder)) / 1e6 if os.path.isdir(folder) else 0.0


def main():
    lines = [t.split("#")[0].split() for t in open(os.path.join(YARD, "scene.txt"))]
    lines = [(w, dict(q.split("=", 1) for q in w if "=" in q)) for w in lines if w]
    files = {w[1]: w[2] for w, _ in lines if w[0] == "mesh"}
    meshes = {k: dfio.Mesh.load(os.path.join(YARD, f)) for k, f in files.items()}
    puts = [(w[1], [float(q) for q in w[2:6]], float(o.get("scale", 1)), o.get("hours", "nsd")) for w, o in lines if w[0] == "put"]
    bad = ["%s is never placed" % k for k in files if all(p[0] != k for p in puts)]

    materials, pictures = {}, set()
    for text in open(os.path.join(YARD, "materials.txt")):
        w = text.split("#")[0].split()
        if w:
            materials[w[0]] = dict(q.split("=", 1) for q in w[1:] if "=" in q)
            pictures |= {v for k, v in materials[w[0]].items() if k in ("albedo", "normal", "orm")}
            bad += [] if w[0].startswith("zb_") else ["material %s should begin with zb_" % w[0]]
    used = {s[0] for m in meshes.values() for s in m.subs}
    bad += ["no material called " + m for m in sorted(used - set(materials))] + ["material %s is not used" % m for m in sorted(set(materials) - used)]
    bad += ["picture %s is missing" % q for q in sorted(pictures) if not os.path.exists(os.path.join(YARD, q))]
    bad += ["%s belongs to nobody" % f for f in sorted(os.listdir(YARD)) if f not in pictures | set(files.values()) | {"scene.txt", "materials.txt"}]

    for name, (x, y, z, yaw), k, _ in puts:
        if name in ("floor", "mats", "tape", "ring", "carpets"):
            continue
        p, a = meshes[name].verts["pos"] * k, np.radians(yaw)
        r, h = np.hypot(p[:, 0] * np.cos(a) + p[:, 2] * np.sin(a) + x, p[:, 2] * np.cos(a) - p[:, 0] * np.sin(a) + z), p[:, 1] + y
        if (near := (r < CLEAR) & (h > LOW) & (h < 2.8)).any():
            bad.append("%s stands in the way: %.2f m high, %.2f m from the middle" % (name, h[near].max(), r[near].min()))

    for hour, word in (("n", "night"), ("s", "sunset"), ("d", "day")):
        here = [p for p in puts if hour in p[3]]
        count = {"triangles": sum(len(meshes[p[0]].indices) // 3 for p in here), "draws": sum(len(meshes[k].subs) for k in {p[0] for p in here})}
        count.update({kind + "s": sum(w[0] == kind and hour in o.get("hours", "nsd") for w, o in lines) for kind in ("light", "glow")})
        print("%-7s %s" % (word, ", ".join("%d %s" % (v, k) for k, v in count.items())))
        bad += ["too many %s at %s: %d of %d" % (k, word, v, LIMITS[k]) for k, v in count.items() if v > LIMITS[k]]
    for k, v in (("megabytes", size(YARD)), ("phone megabytes", size(LITE))):
        print("%.1f %s" % (v, k))
        bad += ["too many %s" % k] if v > LIMITS[k] else []
    if "models" in sys.argv:
        for k in sorted(files, key=lambda k: -len(meshes[k].indices) * sum(p[0] == k for p in puts)):
            n, t = sum(p[0] == k for p in puts), len(meshes[k].indices) // 3
            print("  %-13s %7d triangles  %2d x %6d  %2d draws  %s" % (k, n * t, n, t, len(meshes[k].subs), " ".join(s[0][3:] for s in meshes[k].subs)))
    print("\n".join("!! " + b for b in bad) or "nothing is missing")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
