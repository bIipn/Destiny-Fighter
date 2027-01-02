"""Real anatomy: the MakeHuman body (public domain, CC0) in the build a man needs, put into the pose of our skeleton.

Only data files are read, all CC0: the base mesh, the shape targets, joint positions and bone weights that ship with MPFB
(https://github.com/makehumancommunity/mpfb2, folder src/mpfb/data). Lengths there are in decimetres, Y up, facing +Z.
"""
import functools
import gzip
import json
import os

import numpy as np

import mesh as mx

DATA = os.environ.get("CHAR_ANATOMY", os.path.join(mx.WORK, "mpfb2/src/mpfb/data"))
FINGERS = {"thumb": 0, "index": 1, "middle": 2, "ring": 3, "pinky": 4}


# ---------------------------------------------------------------- reading
@functools.lru_cache(None)
def base():
    """The resting mesh: points, four-sided faces of the body, and the point numbers of each joint marker."""
    v, faces, marks, group = [], [], {}, ""
    for line in open(os.path.join(DATA, "3dobjs/base.obj")):
        f = line.split()
        if not f: continue
        if f[0] == "v": v.append([float(x) for x in f[1:4]])
        elif f[0] == "g": group = f[1]
        elif f[0] == "f":
            q = [int(x.split("/")[0]) - 1 for x in f[1:]]
            if group == "body": faces.append(q)
            elif group.startswith("joint-"): marks.setdefault(group, set()).update(q)
    return np.array(v), np.array(faces), {k: np.array(sorted(s)) for k, s in marks.items()}

@functools.lru_cache(None)
def target(name):
    """One shape target: which points move, and how far."""
    rows = [l.split() for l in gzip.open(os.path.join(DATA, "targets", name + ".target.gz"), "rt") if l.strip() and not l.startswith("#")]
    return np.array([int(r[0]) for r in rows], int), np.array([[float(x) for x in r[1:4]] for r in rows], float).reshape(-1, 3)

def mixed(value, names):
    """Share of each named step for a slider 0..1, for example muscle 0.75 is half average, half max."""
    x = value * (len(names) - 1); i = min(int(x), len(names) - 2); return {names[i]: 1 - (x - i), names[i + 1]: x - i}

def shaped(muscle=0.5, weight=0.5, ideal=0.5, age=0.0, details={}):
    """Points of a man with this much muscle and weight (0..1). ideal: 0 ordinary proportions, 1 those of a statue. age: 0 is twenty-five, 1 ninety; a little of it lets chest and belly hang. details: {target name: strength}; x- stands for both sides."""
    v = base()[0].copy(); add = lambda n, a: a and np.add.at(v, target(n)[0], target(n)[1] * a)
    for y, c in (("young", 1 - age), ("old", age)):
        add(f"macrodetails/caucasian-male-{y}", c)
        for m, a in mixed(muscle, ["minmuscle", "averagemuscle", "maxmuscle"]).items():
            for w, b in mixed(weight, ["minweight", "averageweight", "maxweight"]).items():
                add(f"macrodetails/universal-male-{y}-{m}-{w}", a * b * c); add(f"macrodetails/proportions/male-{y}-{m}-{w}-idealproportions", a * b * c * ideal)
    for n, a in details.items():
        for side in ("l-", "r-") if "/x-" in n else ("",): add(n.replace("/x-", "/" + side), a)
    return v

SLIDERS = {                                                       # short names for the shape targets we use. Each goes both ways, from -1 (less) to 1 (more)
    "shoulders": "torso/measure-shoulder-dist", "chest": "torso/measure-bust-circ", "pecs": "torso/torso-muscle-pectoral", "back": "torso/torso-muscle-dorsi", "vshape": "torso/torso-vshape", "wide": "torso/torso-scale-horiz", "deep": "torso/torso-scale-depth",
    "waist": "torso/measure-waist-circ", "hips": "torso/measure-hips-circ", "belly": "stomach/stomach-pregnant", "firm": "stomach/stomach-tone", "neck": "neck/measure-neck-circ",
    "deltoid": "arms/x-upperarm-shoulder-muscle", "arm": "arms/x-upperarm-muscle", "forearm": "arms/x-lowerarm-muscle",
    "thigh": "legs/measure-thigh-circ", "thigh_muscle": "legs/x-upperleg-muscle", "thigh_fat": "legs/x-upperleg-fat", "knee": "legs/measure-knee-circ", "calf": "legs/x-lowerleg-muscle",
    "ribs": "torso/measure-underbust-circ", "loins": "hip/hip-scale-horiz", "arm_fat": "arms/x-upperarm-fat", "forearm_fat": "arms/x-lowerarm-fat", "calf_fat": "legs/x-lowerleg-fat", "neck_wide": "neck/neck-scale-horiz", "neck_deep": "neck/neck-scale-depth", "nape": "neck/neck-back-scale-depth"}

def form(muscle, weight, ideal=0.0, age=0.0, **sliders):
    """Arguments for `shaped`, with the short names of SLIDERS."""
    return dict(muscle=muscle, weight=weight, ideal=ideal, age=age, details={SLIDERS[k] + ("-incr" if v > 0 else "-decr"): abs(v) for k, v in sliders.items() if v})

@functools.lru_cache(None)
def bones():
    """The bones of the MakeHuman game skeleton under our names: {our bone: (joint marker or points at its start, the same at its end)}."""
    rig = json.load(open(os.path.join(DATA, "rigs/standard/rig.game_engine.json"))); out = {}
    for n, b in rig.items():
        o = our_name(n)
        if o: out[o] = tuple((b[k]["cube_name"] if b[k]["strategy"] == "CUBE" else tuple(b[k].get("vertex_indices") or [b[k]["vertex_index"]])) for k in ("head", "tail"))
    return out

def our_name(n):
    middle = {"pelvis": "Pelvis", "spine_01": "Spine", "spine_02": "Spine1", "spine_03": "Spine2", "neck_01": "Neck", "head": "Head"}; limb = {"clavicle": "Clavicle", "upperarm": "UpperArm", "lowerarm": "Forearm", "hand": "Hand", "thigh": "Thigh", "calf": "Calf", "foot": "Foot", "ball": "Toe0"}
    if n in middle: return middle[n]
    if n[-2:] not in ("_l", "_r"): return None
    side, k = n[-1].upper(), n[:-2]
    if k in limb: return f"{side} {limb[k]}"
    f, j = k.split("_"); return f"{side} Finger{FINGERS[f]}" + ("" if j == "01" else str(int(j) - 1))

def joints(v):
    """Start and end of every bone for these points."""
    marks = base()[2]; at = lambda k: v[marks[k] if isinstance(k, str) else list(k)].mean(0); return {b: (at(a), at(c)) for b, (a, c) in bones().items()}

@functools.lru_cache(None)
def weights():
    """Bone weights in our bone order (points, 81)."""
    w = json.load(open(os.path.join(DATA, "rigs/standard/weights.game_engine.json")))["weights"]; out = np.zeros((len(base()[0]), len(mx.BONES)), np.float32)
    for n, rows in w.items():
        o = our_name(n)
        if o: r = np.array(rows); np.add.at(out[:, mx.B[o]], r[:, 0].astype(int), r[:, 1])
    s = out.sum(1, keepdims=True); return out / np.maximum(s, 1e-6)


# ---------------------------------------------------------------- onto our skeleton
HEIGHT = 1.804                                                    # the avatars' height with bare feet
LIMBS = [(f"{s} {a}", f"{s} {b}") for s in "LR" for a, b in (("UpperArm", "Forearm"), ("Forearm", "Hand"), ("Thigh", "Calf"), ("Calf", "Foot"))]
HIP, KNEE, BREASTBONE = 0.950, 0.512, 0.024                       # where a real man of that height has his hips and knees; and how far from the middle his collarbones begin

def rejoint(m, shoulder):
    """Put the joints where they sit in a real body: the avatars' hips turn 5 cm too low (by their crotch), their shoulders are wide and pulled back, their collarbones start at the nipples.
    shoulder: place of his left shoulder joint in metres on the avatar. Every bone keeps its direction, what hangs on it goes along, and the skin follows. Call before wrap."""
    P, Q = (x[0] for x in m.bind_world()); B = mx.B; new = P.copy(); new[[0, 1]] += [0, HIP - P[1, 1], 0]
    for s, k in (("L", 1), ("R", -1)):
        t, c, u = (B[f"{s} {n}"] for n in ("Thigh", "Calf", "UpperArm")); up = mx.unit(P[t] - P[c]); knee = P[c] + [0, KNEE - P[c, 1], 0]; new[c], new[t] = knee, knee + up * (HIP - KNEE) / up[1]
        at = np.array([k * shoulder[0], *shoulder[1:]]); arm = [u] + [i for i, n in enumerate(mx.BONES[:53]) if n[0] == s and (n.endswith((" Forearm", " Hand")) or "Finger" in n)]; d = mx.unit(P[u] - P[B[f"{s} Clavicle"]]); new[arm] = P[arm] + at - P[u]; new[B[f"{s} Clavicle"]] = at - d * (shoulder[0] - BREASTBONE) / abs(d[0])
    w = mx.weights(m); arms = [i for i, n in enumerate(mx.BONES[:53]) if n.endswith((" UpperArm", " Forearm", " Hand")) or "Finger" in n]; p = m.verts["pos"].astype(float); rise = np.interp(p[:, 1], (0.12, 0.42, 0.56, 0.80, 0.87, 1.06), (0, KNEE - 0.4975, KNEE - 0.4975, 0.042, 0.036, 0))
    p += w[:, arms] @ (new - P)[arms]; p[:, 1] += rise * (1 - w[:, arms].sum(1)); par = m.parent; m.bind_pos = np.array([mx.dfio.qrot(mx.dfio.qinv(Q[par[i]]), new[i] - new[par[i]]) if par[i] >= 0 else new[i] for i in range(len(par))]); mx.set_inverse(m); mx.move(m, p); return m

def posed(v, m):
    """Bring the points of `shaped` into the pose of the avatar `m` at its original size: the trunk keeps its own form, arms and legs turn and stretch to our joints. Metres."""
    faces = base()[1]; body = np.unique(faces); at = v[body]; k = HEIGHT / np.ptp(at[:, 1]); mid = np.array([0, at[:, 1].min(), 0]); p = (v - mid) * k; J = {b: ((a - mid) * k, (c - mid) * k) for b, (a, c) in joints(v).items()}; P = m.bind_world()[0][0]; w = weights()
    own = {b: P[mx.B[b]] for b in ("Neck", "Pelvis", "L Thigh", "L UpperArm")}; back = np.array([0, 0, (own["Neck"][2] + own["Pelvis"][2]) / 2 - (J["Neck"][0][2] + J["Pelvis"][0][2]) / 2]); p = p + back; J = {b: (a + back, c + back) for b, (a, c) in J.items()}
    out = p * (1 - sum(w[:, mx.B[a]] for a, _ in LIMBS) - sum(w[:, i] for i, n in enumerate(mx.BONES[:53]) if n.endswith((" Hand", " Foot", " Toe0")) or "Finger" in n))[:, None]
    for a, b in LIMBS:
        s, e = J[a]; to_s, to_e = P[mx.B[a]].copy(), P[mx.B[b]].copy()
        if "Thigh" in a: to_s[0] = s[0] * 0.75 + to_s[0] * 0.25                                            # hips stay as wide as the anatomy says
        R = mx.to_mat(mx.dfio.from_to(e - s, to_e - to_s)); d = mx.unit(e - s); q = p - s; along = (q @ d)[:, None]; stretch = np.linalg.norm(to_e - to_s) / np.linalg.norm(e - s); moved = (q + d * along * (stretch - 1)) @ R.T + to_s; carry = w[:, mx.B[a]].copy()
        tail = [i for i, n in enumerate(mx.BONES[:53]) if n[0] == a[0] and (("Forearm" in a and (n.endswith(" Hand") or "Finger" in n)) or ("Calf" in a and n.endswith((" Foot", " Toe0"))))]; carry += w[:, tail].sum(1); out += moved * carry[:, None]
    return out

def surface(p, count=500000, smooth_out=()):
    """Points and normals spread evenly over the posed body. smooth_out: (place, radius) of small bumps to level, such as the nipples, which our own skin already has elsewhere."""
    F = base()[1]; T = np.concatenate([F[:, [0, 1, 2]], F[:, [0, 2, 3]]]); p = p.copy()
    E = np.unique(np.sort(np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 3]], F[:, [3, 0]]]), 1), axis=0); deg = np.maximum(np.bincount(E.ravel(), minlength=len(p)), 1)[:, None]
    for at, r in smooth_out:
        k = np.exp(-np.sum(((p - np.asarray(at)) / r) ** 2, 1))[:, None]
        for _ in range(12): s = np.zeros_like(p); np.add.at(s, E[:, 0], p[E[:, 1]]); np.add.at(s, E[:, 1], p[E[:, 0]]); p += (s / deg - p) * k * 0.6 * (deg > 1)
    A = p[T]; n = np.cross(A[:, 1] - A[:, 0], A[:, 2] - A[:, 0]); size = np.linalg.norm(n, axis=1); vn = np.zeros_like(p)
    for i in range(3): np.add.at(vn, T[:, i], n)
    vn = mx.unit(vn); r = np.random.default_rng(1); j = r.choice(len(T), count, p=size / size.sum()); b = r.random((count, 2)); f = b.sum(1) > 1; b[f] = 1 - b[f]; c = np.column_stack([1 - b.sum(1), b]); return np.einsum("nk,nkj->nj", c, A[j]), mx.unit(np.einsum("nk,nkj->nj", c, vn[T[j]]))

def wrap(m, name, build, strength=1.0, rounds=14, jaw=(1.590, 1.500)):
    """Draw the skin of person `m` (parts <name>_body and the neck of <name>_head) onto the anatomical body: same mesh, same picture, new form.
    build: arguments of `shaped`. Hands, feet and everything above the neck stay as they are. jaw: between these heights the new form fades into the old throat."""
    from scipy.sparse import coo_matrix, diags
    from scipy.spatial import cKDTree
    q, qn = surface(posed(shaped(**build), m)); tree = cKDTree(q); T = np.concatenate([mx.tris(m, "_body"), mx.tris(m, "_head")]).astype(int); ids = np.unique(T); weld = mx.weld(m.verts["pos"]); first = np.unique(weld, return_index=True)[1]; W = weld[T]; n = weld.max() + 1; x = m.verts["pos"][first].astype(float)
    e = np.unique(np.sort(np.concatenate([W[:, [0, 1]], W[:, [1, 2]], W[:, [2, 0]]]), 1), axis=0); e = e[e[:, 0] != e[:, 1]]; A = coo_matrix((np.ones(2 * len(e)), (np.r_[e[:, 0], e[:, 1]], np.r_[e[:, 1], e[:, 0]])), (n, n)).tocsr(); A = diags(1 / np.maximum(np.asarray(A.sum(1)).ravel(), 1)) @ A
    bw = mx.weights(m); far = np.zeros(len(m.verts)); tips = [i for i, b in enumerate(mx.BONES[:53]) if b.endswith((" Hand", " Foot", " Toe0")) or "Finger" in b]; far = bw[:, tips].sum(1) + bw[:, mx.B["Head"]] + bw[:, 53:].sum(1); hold = np.zeros(n); np.maximum.at(hold, weld[ids], far[ids]); on = np.zeros(n, bool); on[weld[ids]] = True
    k = (1 - mx.smooth(0.05, 0.75, hold)) * mx.smooth(jaw[0], jaw[1], x[:, 1]) * on
    for _ in range(4): k = k * 0.4 + (A @ k) * 0.6
    k = (k * strength)[:, None]; start = x.copy()
    def normals(x):
        a = x[W]; f = np.cross(a[:, 1] - a[:, 0], a[:, 2] - a[:, 0]); s = np.zeros_like(x)
        for i in range(3): np.add.at(s, W[:, i], f)
        return mx.unit(s)
    for r in range(rounds):
        nn = normals(x); d, j = tree.query(x, k=24); fit = np.einsum("nkj,nj->nk", qn[j], nn); cost = d + 0.05 * np.clip(0.6 - fit, 0, 2); b = cost.argmin(1); j = j[np.arange(n), b]; sure = mx.smooth(0.1, 0.5, fit[np.arange(n), b]) * mx.smooth(0.10, 0.05, d[np.arange(n), b]); gap = q[j] - x; gap = nn * np.sum(gap * nn, 1, keepdims=True) * 0.9 + gap * 0.1
        c = (sure * on)[:, None]; top, low = gap * c, c
        for _ in range(max(2, 40 >> (r // 2))): top, low = 0.5 * top + 0.5 * (A @ top), 0.5 * low + 0.5 * (A @ low)
        x = x + top / np.maximum(low, 0.02) * (0.8 if r else 0.9)
    x = start + (x - start) * k; x = unfold(x, W, A, (k[:, 0] > 0.5) & (x[:, 1] > 1.05)); new = m.verts["pos"].astype(float); new[ids] = x[weld[ids]]; mx.move(m, new); return m

def unfold(x, W, A, where, rounds=60, sharp=0.45):
    """Where the skin ended up folded over itself (deep in the armpits), relax it until every crease is open. W: triangles, A: averages the neighbours of each point."""
    e = np.concatenate([W[:, [0, 1]], W[:, [1, 2]], W[:, [2, 0]]]); face = np.tile(np.arange(len(W)), 3); key = np.sort(e, 1); o = np.lexsort((key[:, 1], key[:, 0])); same = (key[o][1:] == key[o][:-1]).all(1); a, b = face[o][:-1][same], face[o][1:][same]; ends = key[o][:-1][same]
    for _ in range(rounds):
        q = x[W]; n = mx.unit(np.cross(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0])); bad = (np.sum(n[a] * n[b], 1) < sharp) & where[ends].all(1)
        if not bad.any(): break
        hot = np.zeros(len(x)); hot[ends[bad].ravel()] = 1
        for _ in range(3): hot = np.maximum(hot, (A @ hot) * 1.6)
        hot = np.minimum(hot, 1) * where; x = x + (A @ x - x) * hot[:, None] * 0.6
    return x
