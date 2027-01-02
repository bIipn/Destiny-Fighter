"""A tailor for our people: lengths, widths and girths in centimetres, taken from the mesh the way a tape measure would.

    python measure.py everett nathan            finished people in assets/characters (or CHAR_OUT), next to what they should be
    python measure.py /some/folder/everett.dfm

Skin that lies under shorts has been cut away or pressed in on a finished person; fighters.py therefore measures hips and thighs before he gets dressed (`table` with the naked mesh).
"""
import os
import sys

import numpy as np

import mesh as mx

SOLE = 0.012                                                       # everybody stands on soles this thick
TRUNK = ("Pelvis", "Spine", "Spine1", "Spine2", "Neck", "L Clavicle", "R Clavicle")
# What the four should measure, from the brief of January 2: (least, most) in centimetres.
WANTED = {
    "everett": dict(height=(172, 173.5), shoulders=(51, 54), chest=(112, 116), waist=(85, 88), hips=(98, 100), thigh=(61, 63), calf=(39.5, 40.5), neck=(42.5, 44.5), arm=(42, 44)),
    "nathan": dict(height=(179.5, 181), shoulders=(46, 47), chest=(94, 96), navel=(92, 94), hips=(93, 95), thigh=(52, 54), calf=(36, 37), arm=(30, 31)),
    "jonathan": dict(height=(172, 173.5), shoulders=(47, 48), chest=(97, 99), waist=(77, 79), thigh=(54, 56), calf=(37.5, 38.5)),
    "raul": dict(height=(172, 174), shoulders=(58, 60), chest=(123, 127), waist=(113, 117), neck=(46, 49), arm=(42, 44), forearm=(33, 35), thigh=(66, 69), calf=(44, 46)),
    "billy": dict(height=(156.5, 158.5), shoulders=(42.5, 43.5), chest=(89, 91), waist=(70, 72), thigh=(49, 51), calf=(33.5, 34.5)),
}


def rings(q, w, T, at, n):
    """Closed lines in which the plane through `at` with normal `n` cuts the surface: a list of point clouds (k,3). w: welded number of every point."""
    d = (q - at) @ n; s = d[T] > 0; cut = T[(s.sum(1) % 3) != 0]; s = d[cut] > 0; out, keys = [], []
    for a, b in ((0, 1), (1, 2), (2, 0)):
        k = s[:, a] != s[:, b]; i, j = cut[k, a], cut[k, b]; t = d[i] / (d[i] - d[j]); out.append((np.nonzero(k)[0], np.minimum(w[i], w[j]) * (w.max() + 1) + np.maximum(w[i], w[j]), q[i] + (q[j] - q[i]) * t[:, None]))
    tri = np.concatenate([o[0] for o in out]); key = np.concatenate([o[1] for o in out]); p = np.concatenate([o[2] for o in out])
    if not len(p): return []
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    _, node = np.unique(key, return_inverse=True); o = np.argsort(tri, kind="stable"); a, b = node[o][0::2], node[o][1::2]; lab = connected_components(coo_matrix((np.ones(len(a)), (a, b)), (node.max() + 1,) * 2), directed=False)[1][node]
    return [p[lab == i] for i in range(lab.max() + 1)]

def around(q, w, T, at, n, wide=9):
    """The one cut that goes round the place `at`: (length of a tape pulled tight round it, its points), or None. wide: nothing further from the middle of the body than this, where arms join the chest."""
    from scipy.spatial import ConvexHull
    x = mx.unit(np.cross(n, [0.3, 0.1, 1.0] if abs(n[2]) < 0.9 else [1.0, 0, 0])); y = np.cross(n, x); best = None
    for p in rings(q, w, T, at, n):
        p = p[np.abs(p[:, 0]) < wide]
        if len(p) < 8: continue
        f = np.column_stack([p @ x, p @ y])
        if np.ptp(f, 0).min() < 0.01: continue
        h = ConvexHull(f); g = h.area                                # in the plane, "area" is the length round it
        if np.all(h.equations[:, :2] @ [at @ x, at @ y] + h.equations[:, 2] < 0) and (best is None or g > best[0]): best = (g, p)
    return best

def hang(m, out=10):
    """The points with the arms hanging down, `out` degrees from the body, elbows a little bent: how shoulders are measured."""
    from dfio import axis_angle, fk, from_to, qmul, skin, world_to_local
    P, Q = m.bind_world(); Q = Q.copy(); a = np.radians(out)
    for s, k in (("L", 1), ("R", -1)):
        u, f, h = (mx.B[f"{s} {b}"] for b in ("UpperArm", "Forearm", "Hand")); arm = [u, f, h] + [i for i, n in enumerate(mx.BONES[:53]) if n.startswith(s + " Finger")]
        r = from_to(P[0, f] - P[0, u], np.array([k * np.sin(a), -np.cos(a), 0.0])); Q[0, arm] = qmul(np.broadcast_to(r, (len(arm), 4)), Q[0, arm])
    p, q = fk(m, np.array([m.bind_pos[0] / m.hip_height]), world_to_local(m, Q)); return skin(m, p, q)

def body(m, scale=1.0, part="_body", fine=1.0):
    """All measures of a person in centimetres. scale: what he will still be multiplied with; fine: less than 1 looks at fewer heights and is quicker."""
    P = m.bind_world()[0][0]; B = mx.B; q = m.verts["pos"].astype(float); w = mx.weld(q); T = np.concatenate([mx.tris(m, k).astype(int) for k in (part, "_head")]); head = q[np.unique(mx.tris(m, "_head").astype(int))]; top = head[:, 1].max(); L = np.linalg.norm; out = {"height": top - (SOLE / scale)}
    H = top; up = np.array([0, 1.0, 0]); mid = lambda y: np.array([0, y, np.interp(y, [P[B["Pelvis"], 1], P[B["Spine2"], 1]], [P[B["Pelvis"], 2], P[B["Spine2"], 2]]) + 0.01]); flat = lambda y: around(q, w, T, mid(y), up, abs(P[B["L UpperArm"], 0]) * 0.97); level = lambda a, b, n=21: [(y, *c) for y in np.linspace(a, b, max(int(n * fine), 1)) * H for c in [flat(y)] if c]
    def put(name, cuts, pick):
        if cuts: y, g, p = pick(cuts, key=lambda c: c[1]); out[name] = g; out[name + " wide"], out[name + " deep"] = np.ptp(p[:, 0]), np.ptp(p[:, 2]); out[name + " at"] = y
    put("chest", level(0.690, 0.735), max); put("waist", level(0.580, 0.665), min); put("navel", level(0.594, 0.594, 1), max); put("hips", level(0.475, 0.540), max)
    crotch = next((y for y in np.linspace(0.40, 0.50, 101) * H for c in [flat(y)] if c and min(-c[1][:, 0].min(), c[1][:, 0].max()) > 0.05), None); out["inside leg"] = crotch or 0
    h = hang(m); near = (np.abs(h[:, 1] - P[B["L UpperArm"], 1]) < 0.09 * H) & np.isin(np.arange(len(h)), np.unique(mx.tris(m, part).astype(int))); out["shoulders"] = np.ptp(h[near, 0]); out["shoulder joints"] = 2 * abs(P[B["L UpperArm"], 0]); out["hip joints"] = 2 * abs(P[B["L Thigh"], 0])
    def limb(a, b, lo, hi, n=17):
        r = []
        for s in "LR":
            A, E = P[B[f"{s} {a}"]], P[B[f"{s} {b}"]]; d = mx.unit(E - A); c = [x[0] for t in np.linspace(lo, hi, max(int(n * fine), 1)) for x in [around(q, w, T, A + (E - A) * t, d)] if x]; r.append(c)
        return r
    top_of = lambda c: np.mean([max(x) for x in c if x]) if any(c) else 0; low_of = lambda c: np.mean([min(x) for x in c if x]) if any(c) else 0
    k = [(P[B["L Thigh"], 1] - (crotch or 0.45 * H)) / (P[B["L Thigh"], 1] - P[B["L Calf"], 1]) + 0.03]; out["thigh"] = top_of(limb("Thigh", "Calf", k[0], k[0] + 0.15, 6)); out["mid thigh"] = top_of(limb("Thigh", "Calf", 0.5, 0.5, 1)); out["knee"] = top_of(limb("Thigh", "Calf", 0.99, 0.99, 1)); out["calf"] = top_of(limb("Calf", "Foot", 0.15, 0.55)); out["ankle"] = low_of(limb("Calf", "Foot", 0.70, 0.95))
    out["arm"] = top_of(limb("UpperArm", "Forearm", 0.40, 0.75)); out["forearm"] = top_of(limb("Forearm", "Hand", 0.05, 0.45)); out["wrist"] = low_of(limb("Forearm", "Hand", 0.75, 0.97))
    a, b = P[B["Neck"]], P[B["Head"]]; d = mx.unit(b - a); out["neck"] = min([c[0] for t in np.linspace(-0.1, 1.0, 12) for c in [around(q, w, T, a + (b - a) * t, d)] if c], default=0)
    return {k: v * scale * 100 for k, v in out.items()}

def table(name, got, dressed=False):
    """Print the measures next to the wanted ones. Returns how many are off."""
    want = WANTED.get(name, {}); off = 0; print(f"  {name}: measured in cm, [wanted]")
    for k in ("height", "shoulders", "shoulder joints", "chest", "waist", "navel", "hips", "hip joints", "neck", "arm", "forearm", "wrist", "thigh", "mid thigh", "knee", "calf", "ankle", "inside leg"):
        v = got.get(k); more = f"  {got[k + ' wide']:5.1f} wide {got[k + ' deep']:5.1f} deep, {got[k + ' at']:5.1f} up" if k + " wide" in got else ""
        if not v: continue
        hidden = dressed and k in ("hips", "thigh", "mid thigh", "inside leg"); w = want.get(k); bad = bool(w) and not hidden and not w[0] - 0.05 <= v <= w[1] + 0.05; off += bad; print(f"    {k:16s}{v:6.1f}" + (f"  [{w[0]:g} to {w[1]:g}]" if w else "") + ("  <--" if bad else "") + more + ("  (under the shorts)" if hidden else ""))
    return off


if __name__ == "__main__":
    folder = os.environ.get("CHAR_OUT", os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../assets/characters"))
    for a in sys.argv[1:] or list(WANTED):
        path = a if a.endswith(".dfm") else os.path.join(folder, a + ".dfm"); m = mx.dfio.Mesh.load(path); table(os.path.basename(path)[:-4], body(m), any(s[0].endswith("_shorts") for s in m.subs))
