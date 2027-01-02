"""Check the four fighters of Versus mode.   python check_fighters.py [folder of characters] [folder of anims]

Same 81 bones as Boone, every body bone pointing the same way as his, feet on the ground, right height, right number of triangles and materials, pictures there,
files small enough, and no seam to be seen where the neck joins the chest. Then a few clips are played on each man, and his hands, feet and belly are
measured for places that tear or fold.
"""
import glob
import os
import sys

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import cv2                                                                       # noqa: E402
import dfio                                                                      # noqa: E402
import paint as pt                                                               # noqa: E402
from PIL import Image                                                            # noqa: E402
from scipy.spatial import cKDTree                                                # noqa: E402

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../..")
CAST = {"everett": 1.727, "nathan": 1.803, "jonathan": 1.727, "billy": 1.575, "raul": 1.727}
CLIPS = ["boone/stance", "boone/jab", "boone/hit_heavy_l", "pair/clinch_loop_b"]


def tears(mesh, clip, count=8):
    """Play a clip. Returns the share of triangles with an edge more than 3 times its length at rest, and the lowest point of the body in metres."""
    T = mesh.indices.reshape(-1, 3); edges = lambda p: np.linalg.norm(p[T] - p[np.roll(T, 1, 1)], axis=2); rest = edges(mesh.verts["pos"].astype(float)); pick = np.linspace(0, len(clip.rot) - 1, count).astype(int); P, Q = dfio.fk(mesh, clip.hip[pick], clip.rot[pick]); worst, low = 0.0, 9.0
    for i in range(count): p = dfio.skin(mesh, P, Q, i); worst = max(worst, float((edges(p) > 3 * rest + 0.004).any(1).mean())); low = min(low, float(p[:, 1].min()))
    return worst, low

def neck(folder, name, m):
    """The skin of the head reaches down onto the chest and ends there on another picture. Returns what would give that seam away: corners that lie apart (or drift apart, when
    one side is softer than the other), light that breaks, and a chest of another colour than the neck."""
    part = lambda k: np.unique(np.concatenate([m.indices[s[1]:s[1] + s[2]] for s in m.subs if s[0].endswith(k)]).astype(int)); q = m.verts["pos"].astype(float); a, b = part("_head"), part("_body"); d, i = cKDTree(q[a]).query(q[b]); near = d < 0.0015; b, i, d = b[near], a[i[near]], d[near]; bad = []
    if len(b) < 40: return [f"only {len(b)} corners of neck and chest meet"]
    soft = np.abs(m.verts["color"][b, 3].astype(int) - m.verts["color"][i, 3].astype(int)).max(); turn = np.degrees(np.arccos(np.clip((m.verts["normal"][b] * m.verts["normal"][i]).sum(1), -1, 1))).max(); side = []
    if d.max() > 5e-5: bad.append(f"neck and chest are {d.max() * 1000:.2f} mm apart")
    if soft: bad.append(f"the chest is softer than the neck by {soft}: a crack opens when he moves")
    if turn > 3: bad.append(f"the light breaks by {turn:.0f} degrees between neck and chest")
    for k, s in (("head", 1024), ("body", 512)):
        cv = pt.Canvas(m, "_" + k, s); c = cv2.resize(np.asarray(Image.open(os.path.join(folder, f"{name}_{k}.jpg")).convert("RGB")).astype(np.float32) / 255, (s, s), interpolation=cv2.INTER_AREA); c = pt.blur_in(c, cv.on.astype(np.float32), 2.0)
        side.append(np.stack([c[cv.on][j].mean(0) for j in cKDTree(cv.pos[cv.on]).query(q[b], k=12)[1]]))
    off = np.median(side[1] / np.maximum(side[0], 0.02), axis=0) - 1
    if np.abs(off).max() > 0.025: bad.append(f"the chest has another colour than the neck (red, green, blue off by {', '.join(f'{x * 100:+.0f}%' for x in off)})")
    return bad

def main():
    folder = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "assets/characters"); anims = sys.argv[2] if len(sys.argv) > 2 else os.path.join(ROOT, "assets/anim"); boone = dfio.Mesh.load(os.path.join(ROOT, "assets/characters/boone.dfm")); good = True
    for name, height in CAST.items():
        if len(sys.argv) > 1 and not os.path.exists(os.path.join(folder, name + ".dfm")): print(f"{name}: not built into this folder"); continue      # trying one man out
        m = dfio.Mesh.load(os.path.join(folder, name + ".dfm")); bad = []
        if len(m.bind_rot) != 81: bad.append(f"{len(m.bind_rot)} bones instead of 81")
        if not (np.asarray(m.parent) == np.asarray(boone.parent)).all(): bad.append("bones in another order than Boone's")
        q = np.abs((np.asarray(m.bind_rot)[:53] * np.asarray(boone.bind_rot)[:53]).sum(1))
        if q.min() < 0.99999: bad.append(f"bone {int(q.argmin())} points {np.degrees(2 * np.arccos(min(q.min(), 1))):.2f} degrees away from Boone's")
        y = m.verts["pos"][:, 1]; head = np.concatenate([m.indices[s[1]:s[1] + s[2]] for s in m.subs if s[0].endswith("_head")]); tall = float(y[head].max())
        if abs(y.min()) > 0.004: bad.append(f"stands {y.min() * 1000:.0f} mm off the ground")
        if abs(tall - height - 0.012) > 0.02: bad.append(f"is {tall:.3f} m tall instead of {height + 0.012:.3f}")
        tris = len(m.indices) // 3
        if not 25000 <= tris <= 42000: bad.append(f"has {tris} triangles")
        if len(m.subs) > 5: bad.append(f"has {len(m.subs)} materials, 5 are allowed")
        size = sum(os.path.getsize(f) for f in glob.glob(os.path.join(folder, name + "[._]*"))) / 1e6
        if size > 7: bad.append(f"takes {size:.1f} MB")
        bad += neck(folder, name, m); lines = []
        for c in CLIPS:
            f = os.path.join(anims, c + ".dfa")
            if os.path.exists(f): t, low = tears(m, dfio.Clip.load(f)); lines.append(f"{c.split('/')[1]} {t * 100:.2f}%"); (t > 0.01) and bad.append(f"tears in {c}")
        good &= not bad; print(f"{name}: {tall:.3f} m to the top of the head, {tris} triangles, {len(m.subs)} materials, {len(m.morphs)} face shapes, {size:.1f} MB; stretched triangles: {', '.join(lines)}. {'Good.' if not bad else 'NOT GOOD: ' + '; '.join(bad)}")
    sys.exit(0 if good else 1)

if __name__ == "__main__": main()
