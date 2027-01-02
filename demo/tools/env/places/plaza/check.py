"""Counts what the plaza costs and looks for things that are missing or in the way. Reads only the finished files:

    python3 check.py            (add "models" for the list of what costs most)
"""

import collections
import os
import struct
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ASSETS = os.path.normpath(os.path.join(HERE, *[".."] * 4, "assets"))
PLAZA, LITE = os.path.join(ASSETS, "env", "plaza"), os.path.join(ASSETS, "lite", "plaza")
LIMITS = {"triangles": 900_000, "draws": 120, "megabytes": 28, "phone megabytes": 5, "lights": 20, "glows": 15}  # draws: without the people
FLAT, CLEAR = 6.5, 6.1  # the ground is flat out to here; and nothing solid higher than 25 cm stands nearer than this
POINT = np.dtype([("p", "<f4", 3), ("rest", "u1", 24)])


def load(name):
    """Materials with their triangles, and the corners of a model."""
    with open(os.path.join(PLAZA, name), "rb") as f:
        d = f.read()
    _, _, points, indices, parts = struct.unpack_from("<5I", d)[:5]
    subs = [struct.unpack_from("<48s2I", d, 56 + 56 * i) for i in range(parts)]
    return [(m.split(b"\0")[0].decode(), n // 3) for m, _, n in subs], d, points, indices, parts


def read_scene():
    lines = [t.split("#")[0].split() for t in open(os.path.join(PLAZA, "scene.txt"))]
    return [(w, dict(q.split("=", 1) for q in w if "=" in q and not q.startswith('"'))) for w in lines if w]


def nearest(p, t):
    """Distance from every point to the nearest of these triangles."""
    a, e, f = t[:, 0], t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]
    d = p[:, None] - a
    ee, ef, ff = (e * e).sum(-1), (e * f).sum(-1), (f * f).sum(-1)
    de, df = (d * e).sum(-1), (d * f).sum(-1)
    k = np.maximum(ee * ff - ef * ef, 1e-12)
    u, v = (ff * de - ef * df) / k, (ee * df - ef * de) / k
    inside = (u >= 0) & (v >= 0) & (u + v <= 1)
    best = np.where(inside, np.linalg.norm(d - u[..., None] * e - v[..., None] * f, axis=-1), 1e9)
    for o, w in ((a, e), (a, f), (t[:, 1], t[:, 2] - t[:, 1])):
        q = p[:, None] - o
        best = np.minimum(best, np.linalg.norm(q - np.clip((q * w).sum(-1) / np.maximum((w * w).sum(-1), 1e-12), 0, 1)[..., None] * w, axis=-1))
    return best.min(1)


def main():
    sys.path.insert(0, os.path.join(HERE, "..", "..", ".."))
    import dfio

    scene, bad = read_scene(), []
    files = {w[1]: w[2] for w, _ in scene if w[0] == "mesh"}
    meshes = {k: dfio.Mesh.load(os.path.join(PLAZA, f)) for k, f in files.items()}
    puts = [(w[1], np.array([float(q) for q in w[2:5]]), np.radians(float(w[5])), float(o.get("scale", 1)), o.get("hours", "nsd")) for w, o in scene if w[0] == "put"]
    for k in files:
        if not any(p[0] == k for p in puts):
            bad.append("%s is never placed" % k)

    materials, pictures = {}, set()
    for text in open(os.path.join(PLAZA, "materials.txt")):
        w = text.split("#")[0].split()
        if w:
            materials[w[0]] = dict(q.split("=", 1) for q in w[1:] if "=" in q)
            pictures |= {v for k, v in materials[w[0]].items() if k in ("albedo", "normal", "orm", "emissive")}
            if not w[0].startswith("pl_"):
                bad.append("material %s should begin with pl_" % w[0])
    used = {s[0] for m in meshes.values() for s in m.subs}
    bad += ["no material called " + m for m in sorted(used - set(materials))] + ["material %s is not used" % m for m in sorted(set(materials) - used)]
    bad += ["picture %s is missing" % q for q in sorted(pictures) if not os.path.exists(os.path.join(PLAZA, q))]
    expected = pictures | set(files.values()) | {"scene.txt", "materials.txt"}
    bad += ["%s belongs to nobody" % f for f in sorted(os.listdir(PLAZA)) if f not in expected]

    print("%-16s %10s %6s %7s %7s" % ("", "triangles", "draws", "lights", "glows"))
    worst = collections.Counter()
    for h, name in zip("nsd", ("night", "sunset", "day")):
        here = [p for p in puts if h in p[4]]
        tris = sum(len(meshes[p[0]].indices) // 3 for p in here)
        draws = len({(p[0], s[0]) for p in here for s in meshes[p[0]].subs})
        count = {kind: sum(w[0] == kind and h in o.get("hours", "nsd") for w, o in scene) for kind in ("light", "glow")}
        print("%-16s %10d %6d %7d %7d" % (name, tris, draws, count["light"], count["glow"]))
        for k, v in (("triangles", tris), ("draws", draws), ("lights", count["light"]), ("glows", count["glow"])):
            worst[k] = max(worst[k], v)
    worst["megabytes"] = sum(os.path.getsize(os.path.join(PLAZA, f)) for f in os.listdir(PLAZA)) / 1e6
    worst["phone megabytes"] = sum(os.path.getsize(os.path.join(LITE, f)) for f in os.listdir(LITE)) / 1e6 if os.path.isdir(LITE) else 0
    for k, limit in LIMITS.items():
        print("%-16s %10.5g of %g" % (k, worst[k], limit))
        if worst[k] > limit:
            bad.append("too many %s" % k)

    for name, p, yaw, scale, _ in puts:  # what stands in the circle, and is the ground flat?
        v = meshes[name].verts["pos"].astype(float) * scale
        c, s = np.cos(yaw), np.sin(yaw)
        x, y, z = v[:, 0] * c + v[:, 2] * s + p[0], v[:, 1] + p[1], -v[:, 0] * s + v[:, 2] * c + p[2]
        r = np.hypot(x, z)
        near = (r < CLEAR) & (y < 3.2) & (y > (0.25 if name != "floor" else 1e9))
        if near.any():
            bad.append("%s stands in the circle: %.2f m from the middle, %.2f m high" % (name, r[near].min(), y[near].max()))
        low = (r < FLAT) & (abs(y) > 0.06) & (name == "floor")
        if low.any():
            bad.append("the ground is not flat at %.2f m" % r[low].min())
    def stands(name, p, yaw, scale):
        c, s = np.cos(yaw), np.sin(yaw)
        v = meshes[name].verts["pos"].astype(float) * scale
        return np.stack([v[:, 0] * c + v[:, 2] * s + p[0], v[:, 1] + p[1], -v[:, 0] * s + v[:, 2] * c + p[2]], -1)

    solid = [(k[0], stands(*k[:4])[np.asarray(meshes[k[0]].indices, int).reshape(-1, 3)]) for k in puts if "n" in k[4] and not k[0].startswith(("guests", "papel", "confetti", "litter", "hills", "kilns", "bulbs", "floor"))]
    rng = np.random.default_rng(1)
    who = [("the seat at %.1f %.1f" % (q[0], q[2]), np.array([(q[0] + 0.19 * np.sin(a), q[1] + h, q[2] + 0.19 * np.cos(a)) for h in (0.45, 0.9, 1.35) for a in np.arange(0, 6.2, 0.9)]), 0.05) for q in (np.array([float(x) for x in w[2:5]]) for w, _ in scene if w[0] == "seat" and w[1] == "stand")]
    for k in puts:
        if k[0].startswith("guests"):
            v = stands(*k[:4])
            v = v[v[:, 1] > k[1][1] + (0.35 if k[0][-1] not in "ef" else 0.12)]
            who.append(("%s at %.1f %.1f" % (k[0], k[1][0], k[1][2]), v[rng.integers(0, len(v), 160)], 0.03))
    for name, p, room in who:
        for other, t in solid:
            t = t[((t.min(1) < p.max(0) + room) & (t.max(1) > p.min(0) - room)).all(1)]
            if len(t) and (hit := (nearest(p, t) < room)).sum() > (1 if name[:8] not in ("guests_e", "guests_f") else 12):  # who sits touches what he sits on
                bad.append("%s stands in %s (%d of %d points)" % (name, other, hit.sum(), len(p)))
    seats = np.array([[float(q) for q in w[2:5]] for w, _ in scene if w[0] == "seat"])
    r = np.hypot(seats[:, 0], seats[:, 2])
    front = int(((r > 5.55) & (r < 5.96)).sum())
    print("%-16s %10d, %d of them in the front row" % ("seats", len(seats), front))
    if not 40 <= len(seats) <= 64 or r.min() < 5.55:
        bad.append("40 to 64 seats, none nearer than 5.6 m, please: %d, %.2f m" % (len(seats), r.min()))
    if "models" in sys.argv[1:]:
        for name, n in collections.Counter(p[0] for p in puts).most_common():
            m = meshes[name]
            print("  %-22s %3d x %7d triangles, %5.0f KB  %s" % (name, n, len(m.indices) // 3, os.path.getsize(os.path.join(PLAZA, files[name])) / 1e3, " ".join("%s:%d" % (s[0], s[2] // 3) for s in m.subs)))
    print("\n".join("LOOK: " + b for b in bad) or "all good")
    return bool(bad)


if __name__ == "__main__":
    sys.exit(main())
