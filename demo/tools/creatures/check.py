"""Check the finished creatures: bones, weights, face shapes, pictures, loose parts, size, and how the skin holds up in ten hard poses and in his own moves.
Run:  python check.py [ids...] [--assets folder] [--look folder]      --look also draws every pose in grey clay, stretched places in red"""
import argparse
import os
import sys

import numpy as np
from PIL import Image

import look
from body import dfio

HERE = os.path.dirname(os.path.abspath(__file__)); ALL = ["tizon", "thicket", "chupa", "jack", "sabine", "lechuza", "pumpjack", "marfa"]
FACES = ["AK_25_JawOpen", "AK_09_EyeBlinkLeft", "AK_10_EyeBlinkRight", "AK_01_BrowDownLeft", "AK_02_BrowDownRight", "AK_50_NoseSneerLeft", "AK_51_NoseSneerRight", "AK_44_MouthSmileLeft", "AK_45_MouthSmileRight"]
POSES = [("boone/stance", .5), ("boone/jab", .16), ("boone/right", .24), ("boone/hit_heavy_l", .25), ("boone/ko_back", .9), ("truck/stance", .5), ("truck/wide_right", .4), ("pair/clinch_loop_t", .5), ("pair/mount_loop_t", .5), ("up", 0)]
OWN = [("stance", .5), ("right", .24), ("hit_heavy_l", .25), ("sig", .6), ("taunt", .8)]          # and in his own moves, where he has them
JOINTS = [s + j for s in ("L ", "R ") for j in ("UpperArm", "Forearm", "Hand", "Calf", "Foot")]; bad = []


def test(ok, what):
    if not ok: bad.append(what); print("   FAIL", what)


def materials(path): lines = [x.split() for x in open(path) if x.strip() and not x.startswith("#")]; return {n: dict(x.split("=", 1) for x in kv if "=" in x) for n, *kv in lines}


def model(i, root, m, mats, ref):
    """What can be told from the files alone."""
    v = m.verts; p = v["pos"]; tri = len(m.indices) // 3; test(np.isfinite(p).all() and np.isfinite(v["normal"]).all(), f"{i}: broken numbers"); test((v["weights"].astype(int).sum(1) == 255).all(), f"{i}: weights do not add up"); skin = np.unique(np.concatenate([m.indices[a:a + n] for s, a, n in m.subs if not s.endswith("_hair")])); test(abs(p[skin, 1].min()) < .02, f"{i}: feet not on the ground ({p[skin, 1].min():.3f})"); test(p[:, 1].min() > -.02, f"{i}: hair in the ground ({p[:, 1].min():.3f})")
    turn = 2 * np.degrees(np.arccos(np.clip(np.abs((m.bind_rot[:53] * ref.bind_rot[:53]).sum(1)), 0, 1))); test(turn.max() < .1, f"{i}: bone {turn.argmax()} is turned by {turn.max():.1f} degrees"); test(list(m.parent[:53]) == list(ref.parent[:53]), f"{i}: other parents"); test((m.parent[1:] < np.arange(1, 81)).all(), f"{i}: a bone comes before its parent")
    test(20000 <= tri <= 46500, f"{i}: {tri} triangles"); test(len(v) < 65536, f"{i}: too many points"); test(len(m.subs) <= 5, f"{i}: {len(m.subs)} materials"); test(not set(FACES) - set(m.morphs), f"{i}: no {sorted(set(FACES) - set(m.morphs))}"); size = os.path.getsize(f"{root}/characters/{i}.dfm"); still = [n for n, d in m.morphs.items() if len(d) < 10 or np.linalg.norm(d["dpos"], axis=1).max() < .002]; test(not still, f"{i}: shapes that do nothing: {still}")
    for s in m.subs:
        test(s[0] in mats, f"{i}: no material {s[0]}")
        for k in ("albedo", "normal", "orm", "emissive"):
            f = mats.get(s[0], {}).get(k)
            if not f: continue
            test(os.path.exists(f"{root}/{f}"), f"{i}: missing {f}"); w = Image.open(f"{root}/{f}").size; size += os.path.getsize(f"{root}/{f}"); test(w[0] == w[1] and w[0] & (w[0] - 1) == 0 and w[0] <= 2048, f"{i}: {f} is {w}")
    lite = f"{root}/lite/{i}.dfl"; test(os.path.exists(lite), f"{i}: no phone model"); size += os.path.getsize(lite) if os.path.exists(lite) else 0; test(size < 7.5e6, f"{i}: {size / 1e6:.1f} MB"); rig = f"{root}/characters/{i}.rig"; chains = [[int(x) for x in y.split()[2:] if "=" not in x] for y in (open(rig) if os.path.exists(rig) else []) if y.startswith("chain")]
    for c in chains: test(all(53 <= x < 81 for x in c) and all(m.parent[b] == a for a, b in zip(c, c[1:])), f"{i}: chain {c} does not hang together")
    return f"{len(v)} points, {tri} triangles, {p[:, 1].max():.2f} m, {len(m.morphs)} shapes, {len(chains)} loose parts, {size / 1e6:.1f} MB"


def pose(m, name, t, clips):
    """The model in one moment of a clip; 'up' is the resting body with both arms straight up."""
    if name == "up":
        P, Q = m.bind_world(); Q = Q.copy()
        for s in ("L ", "R "):
            a, b = P[0, dfio.B[s + "UpperArm"]], P[0, dfio.B[s + "Hand"]]; q = dfio.from_to((b - a) / np.linalg.norm(b - a), np.array([.12 if s == "L " else -.12, 1.0, .05]) / np.linalg.norm([.12, 1, .05]))
            for j in range(81):
                k = j
                while k >= 0 and k != dfio.B[s + "UpperArm"]: k = m.parent[k]
                if k >= 0: Q[0, j] = dfio.qmul(q, Q[0, j])
        rot = np.array([[Q[0, j] if m.parent[j] < 0 else dfio.qmul(dfio.qinv(Q[0, m.parent[j]]), Q[0, j]) for j in range(81)]]); return dfio.fk(m, np.array([m.bind_pos[0] / m.hip_height]), rot)
    c = dfio.Clip.load(f"{clips}/{name}.dfa"); k = min(int(round(t * c.fps)), len(c.rot) - 1); return dfio.fk(m, c.hip[k:k + 1], c.rot[k:k + 1])


def stretch(m, x, tri):
    """How much longer or shorter the longest and shortest edges of each triangle have become."""
    p = m.verts["pos"].astype(float); e = np.concatenate([tri[:, [0, 1]], tri[:, [1, 2]], tri[:, [2, 0]]]); a, b = np.linalg.norm(p[e[:, 0]] - p[e[:, 1]], axis=1), np.linalg.norm(x[e[:, 0]] - x[e[:, 1]], axis=1); r = ((b + .002) / (a + .002)).reshape(3, -1); return r.max(0), r.min(0)


def poses(i, m, clips, folder):
    """Skin in ten poses: no part may be pulled out like gum, no joint may shrink to a thread."""
    hair = np.zeros(len(m.indices) // 3, bool)
    for s, first, n in m.subs: hair[first // 3:(first + n) // 3] = s.endswith("_hair")
    tri = m.indices.reshape(-1, 3).astype(int)[~hair]; P0, Q0 = m.bind_world(); p = m.verts["pos"].astype(float); w = np.zeros((len(p), 81)); [np.add.at(w, (np.arange(len(p)), m.verts["joints"][:, k]), m.verts["weights"][:, k] / 255.0) for k in range(4)]; used = np.zeros(len(p), bool); used[tri] = True; worst, shots = [], []
    for name, t in POSES + [(f"{i}/{n}", t) for n, t in OWN if os.path.exists(f"{clips}/{i}/{n}.dfa")]:
        P, Q = pose(m, name, t, clips); x = dfio.skin(m, P, Q); up, down = stretch(m, x, tri); share = (up > 2.6).mean() * 100; thin = []
        for j in JOINTS:
            b, a = dfio.B[j], m.parent[dfio.B[j]]; r = np.linalg.norm(p - P0[0, b], axis=1); on = used & (w[:, b] + w[:, a] > .9) & (np.minimum(w[:, b], w[:, a]) > .30) & (r < .16)
            if on.sum() > 12: thin.append((np.linalg.norm(x[on] - P[0, b], axis=1).mean() / r[on].mean(), j))
        k = min(thin) if thin else (1, "-"); worst.append((share, k[0], k[1], name)); test(share < 1.5, f"{i}: {name}: {share:.1f} % of the skin is pulled out too far"); test(k[0] > .56, f"{i}: {name}: {k[1]} shrinks to {k[0]:.2f}")
        if folder: red = np.zeros(len(p)); np.maximum.at(red, tri.reshape(-1), np.repeat(np.clip((up - 1.8) / 1.5, 0, 1), 3)); col = np.array([.72, .70, .68]) * (1 - red[:, None]) + np.array([.9, .10, .05]) * red[:, None]; lie = np.ptp(x[used][:, 1]) < 1.1; path = f"{folder}/{i}_{len(shots)}.png"; look.clay(x, m.indices.reshape(-1, 3).astype(int), path, sides=("34", "back34") if not lie else ("34", "top"), size=(300, 380), colour=col, tall=2.1 if not lie else 2.3); shots.append(path)
    if folder:
        im = [Image.open(q) for q in shots]; rows = (len(im) + 4) // 5; out = Image.new("RGB", (3000, 380 * rows)); [out.paste(q, ((k % 5) * 600, k // 5 * 380)) for k, q in enumerate(im)]; out.resize((1800, 228 * rows), Image.LANCZOS).save(f"{folder}/{i}_poses.png"); [os.remove(q) for q in shots]
    a, b = max(worst), min(worst, key=lambda q: q[1]); return f"most pulled: {a[0]:.2f} % in {a[3]}; thinnest joint: {b[2]} at {b[1]:.2f} in {b[3]}"


if __name__ == "__main__":
    a = argparse.ArgumentParser(); a.add_argument("ids", nargs="*"); a.add_argument("--assets", default=os.path.join(HERE, "../../assets")); a.add_argument("--look"); a = a.parse_args(); mats = materials(f"{a.assets}/materials/creatures.txt"); ref = dfio.Mesh.load(f"{a.assets}/characters/boone.dfm")
    for i in a.ids or ALL:
        if not os.path.exists(f"{a.assets}/characters/{i}.dfm"): test(False, f"{i}: not there"); continue
        m = dfio.Mesh.load(f"{a.assets}/characters/{i}.dfm"); print(f"{i}: {model(i, a.assets, m, mats, ref)}\n   {poses(i, m, f'{a.assets}/anim', a.look)}")
    print(f"{len(bad)} problems" if bad else "everything fine"); sys.exit(bool(bad))
