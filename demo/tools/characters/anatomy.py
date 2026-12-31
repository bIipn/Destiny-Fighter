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

def shaped(muscle=0.5, weight=0.5, ideal=0.5, details={}):
    """Points of a young man with this much muscle and weight (0..1). ideal: 0 ordinary proportions, 1 those of a statue. details: {target name: strength}; x- stands for both sides."""
    v = base()[0].copy(); add = lambda n, a: a and np.add.at(v, target(n)[0], target(n)[1] * a)
    add("macrodetails/caucasian-male-young", 1.0)
    for m, a in mixed(muscle, ["minmuscle", "averagemuscle", "maxmuscle"]).items():
        for w, b in mixed(weight, ["minweight", "averageweight", "maxweight"]).items():
            add(f"macrodetails/universal-male-young-{m}-{w}", a * b); add(f"macrodetails/proportions/male-young-{m}-{w}-idealproportions", a * b * ideal)
    for n, a in details.items():
        for side in ("l-", "r-") if "/x-" in n else ("",): add(n.replace("/x-", "/" + side), a)
    return v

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
