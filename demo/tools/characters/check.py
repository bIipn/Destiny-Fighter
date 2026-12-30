"""Check the finished people: frozen skeletons, face shapes, teeth, eyelids, weights, textures, folder size.  Run:  python check.py [folder with characters/ and materials/]"""
import os
import sys

import numpy as np
from PIL import Image

import faces
import mesh as mx

HERE = os.path.dirname(os.path.abspath(__file__)); NAMED = ["boone", "truck", "lonnie", "strother", "wyatt", "ofelia"]; CAST = NAMED + [f"crowd{n:02d}" for n in range(1, 15)]; bad = []


def test(ok, what):
    if not ok: bad.append(what); print("  FAIL", what)

def frozen(name, m):
    """Boone and Truck: other people build grappling on these exact bones, so nothing may move by a millimetre."""
    ref = mx.Mesh.load(os.path.join(HERE, name + ".skeleton")); far = np.abs(m.bind_pos - ref.bind_pos).max() * 1000; turn = min(1, np.abs((m.bind_rot * ref.bind_rot).sum(1)).min()); inv = np.abs(m.inv_bind - ref.inv_bind).max() * 1000
    test(list(m.parent) == list(ref.parent), f"{name}: bone parents changed"); test(far < 1, f"{name}: a bone moved {far:.2f} mm"); test(2 * np.degrees(np.arccos(turn)) < 0.1, f"{name}: a bone turned"); test(inv < 1, f"{name}: inverse bind matrices differ by {inv:.2f} mm"); return f"skeleton within {far:.4f} mm"

def person(name, root, mats):
    m = mx.Mesh.load(f"{root}/characters/{name}.dfm"); v = m.verts; tri = len(m.indices) // 3; notes = [f"{len(v)} points, {tri} triangles, {v['pos'][:, 1].max() - v['pos'][:, 1].min():.2f} m"]
    test(np.isfinite(v["pos"]).all() and np.isfinite(v["normal"]).all(), f"{name}: broken numbers"); test(np.abs(np.linalg.norm(v["normal"], axis=1) - 1).max() < 0.02, f"{name}: normals not unit length"); test((v["weights"].astype(int).sum(1) == 255).all(), f"{name}: weights do not add up"); test(v["joints"].max() < 81, f"{name}: unknown bone"); test(abs(v["pos"][:, 1].min()) < 0.02, f"{name}: feet not on the ground ({v['pos'][:, 1].min():.3f})")
    if name in ("boone", "truck"): notes.append(frozen(name, m))
    if name in NAMED: test(set(m.morphs) == set(mx.SHAPES), f"{name}: face shapes missing: {sorted(set(mx.SHAPES) - set(m.morphs))[:5]}"); [test(False, f"{name}: {f}") for f in faces.faults(m)]; notes.append(f"{len(m.morphs)} face shapes")
    for s in m.subs:
        test(s[0] in mats, f"{name}: no material {s[0]}")
        for key, f in mats.get(s[0], {}).items():
            if key in ("albedo", "normal", "orm"): test(os.path.exists(f"{root}/{f}"), f"{name}: missing {f}"); size = Image.open(f"{root}/{f}").size if os.path.exists(f"{root}/{f}") else (0, 0); test(size[0] == size[1] and size[0] & (size[0] - 1) == 0, f"{name}: {f} is {size}")
    print(f"{name}: " + ", ".join(notes))

if __name__ == "__main__":
    root = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "../../assets"); mats = {}
    for l in open(f"{root}/materials/characters.txt"):
        if l.strip() and not l.startswith("#"): n, *kv = l.split(); mats[n] = dict(x.split("=", 1) for x in kv if "=" in x)
    for n in CAST:
        if os.path.exists(f"{root}/characters/{n}.dfm"): person(n, root, mats)
        else: test(False, f"{n}: not there")
    used = {os.path.basename(f) for m in mats.values() for k, f in m.items() if k in ("albedo", "normal", "orm")} | {n + ".dfm" for n in CAST} | {"LICENSE-rocketbox.md"}; there = set(os.listdir(f"{root}/characters")); test(there <= used, f"left over files: {sorted(there - used)[:6]}")
    size = sum(os.path.getsize(f"{root}/characters/{f}") for f in there) / 1e6; test(size < 55, f"folder is {size:.1f} MB, more than 55"); print(f"{size:.1f} MB in all, " + (f"{len(bad)} problems" if bad else "everything fine")); sys.exit(bool(bad))
