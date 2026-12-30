"""Measures finished clips from the posed skin, the way the game will draw it.

  python check.py [names...]        depth of one man in the other, cuts into the ground, joint speeds, and every join
"""
import os
import sys
import numpy as np
from scipy.spatial import cKDTree
from people import DEMO, J, man
from solver import DEG, WHO
import dfio

NAME = list(J)
FOLDER = os.path.join(DEMO, "assets/anim/pair")


def posed(who, clip, frames):
    """The skin that counts (see people.py) and its outward directions (n,v,3), plus bone places and turns."""
    h = man(who); m = h.mesh; P, Q = dfio.fk(m, clip.hip[frames], clip.rot[frames]); V, N = (np.zeros((len(frames), len(h.keep), 3)) for _ in range(2))
    for k in range(len(frames)):
        T = np.zeros((len(m.parent), 3, 4)); M = dfio.to_mat(Q[k]); T[..., :3] = M @ m.inv_bind[:, :, :3]; T[..., 3] = np.einsum("bij,bj->bi", M, m.inv_bind[:, :, 3]) + P[k]
        for c in range(4): t, w = T[h.joints[:, c]], h.weights[:, c:c + 1]; V[k] += (np.einsum("vij,vj->vi", t[..., :3], h.skin) + t[..., 3]) * w; N[k] += np.einsum("vij,vj->vi", t[..., :3], h.normal) * w
    return V, N / np.maximum(np.linalg.norm(N, axis=-1, keepdims=True), 1e-9), P, Q


def depths(Va, Vb, Nb, tree=None):
    """How deep each vertex of A is inside B (0 outside), and the nearest vertex of B."""
    out, who = np.zeros(len(Va)), np.zeros(len(Va), int); lo, hi = Vb.min(0) - .01, Vb.max(0) + .01; near = np.nonzero(((Va > lo) & (Va < hi)).all(1))[0]
    if not len(near): return out, who
    d, k = (tree or cKDTree(Vb)).query(Va[near], k=5); s = np.einsum("pkj,pkj->pk", Va[near][:, None] - Vb[k], Nb[k]); inside = (s < -.001).sum(1) >= 4; out[near] = np.where(inside, np.minimum(d[:, 0], -np.median(s, 1)), 0); who[near] = k[:, 0]; return out, who


def measure(cb, ct, every=3):
    """cb, ct: the two dfio clips. Everything in metres and degrees a second."""
    fr = np.arange(0, len(cb.rot), every); V, N, P = {}, {}, {}
    for i, (w, c) in enumerate(((WHO[0], cb), (WHO[1], ct))): V[i], N[i], P[i], _ = posed(w, c, fr)
    out = dict(depth=0, depth_at="", under=0, under_at="", spin=0, spin_at="", snap=0, snap_at="")
    for a, b in ((0, 1), (1, 0)):
        ma, mb = man(WHO[a]).main, man(WHO[b]).main
        for n, f in enumerate(fr):
            d, k = depths(V[a][n], V[b][n], N[b][n]); q = d.argmax()
            if d[q] > out["depth"]: out["depth"] = d[q]; out["depth_at"] = f"{WHO[a]} {NAME[ma[q]]} in {NAME[mb[k[q]]]} at {f}"
    for i, c in enumerate((cb, ct)):
        y = V[i][:, :, 1]; q = np.unravel_index(y.argmin(), y.shape)
        if -y[q] > out["under"]: out["under"] = -y[q]; out["under_at"] = f"{WHO[i]} {NAME[man(WHO[i]).main[q[1]]]} at {fr[q[0]]}"
        r = c.rot[:, :23]; w = np.clip(np.abs(np.sum(r[1:] * r[:-1], -1)), 0, 1); spin = 2 * np.arccos(w) / DEG * c.fps
        dq = dfio.qmul(dfio.qinv(r[:-1]), r[1:]); vel = 2 * dq[..., :3] * np.sign(dq[..., 3:]) / DEG * c.fps; snap = np.linalg.norm(np.diff(vel, axis=0), axis=-1); q, z = (np.unravel_index(x.argmax(), x.shape) for x in (spin, snap))
        if spin[q] > out["spin"]: out["spin"] = spin[q]; out["spin_at"] = f"{WHO[i]} {NAME[q[1]]} at {q[0]}"
        if snap[z] > out["snap"]: out["snap"] = snap[z]; out["snap_at"] = f"{WHO[i]} {NAME[z[1]]} at {z[0]}"
    return out


def line(m):
    if m is None: return "worst depth in the other man, under the ground (cm); fastest joint, sharpest change (degrees a second)"
    return f"in {m['depth']*100:4.1f} {'(' + m['depth_at'] + ')':46s} under {m['under']*100:4.1f} {'(' + m['under_at'] + ')':24s} spin {m['spin']:5.0f} {'(' + m['spin_at'] + ')':27s} snap {m['snap']:4.0f} ({m['snap_at']})"


# ---------------------------------------------------------------- joins: (clip, next clip, how far the anchor moves along +Z)
SHOT_DRIVE = 1.90
JOINS = [("shot", "mount_loop", SHOT_DRIVE), ("stuff", "choke_loop", 0), ("choke_loop", "choke_out", 0), ("choke_loop", "choke_finish", 0), ("clinch_in", "clinch_loop", 0), ("clinch_loop", "clinch_out", 0),
         *[("mount_loop", n, 0) for n in ("mount_loop", "rest_loop", "elbow_l", "elbow_r", "buck_l", "buck_r", "tap_loop", "ko_ground")], *[(n, "mount_loop", 0) for n in ("rest_loop", "elbow_l", "elbow_r", "save_l", "save_r")],
         ("buck_l", "save_l", 0), ("buck_r", "save_r", 0), ("buck_l", "thrown_l", 0), ("buck_r", "thrown_r", 0), ("thrown_l", "getup_l", 0), ("thrown_r", "getup_r", 0), ("tap_loop", "tap_loop", 0), ("tap_loop", "release", 0), ("tap_loop", "late", 0), ("release", "help_up", 0), ("release", "help_refused", 0), ("rest_loop", "rest_loop", 0), ("choke_loop", "choke_loop", 0), ("clinch_loop", "clinch_loop", 0)]
def joins(folder=FOLDER):
    """For each join: the farthest any bone jumps (m), and the biggest change in hip speed (m/s)."""
    out = []
    for a, b, dz in JOINS:
        for i, w in enumerate(WHO):
            p, q = (os.path.join(folder, f"{n}_{w[0]}.dfa") for n in (a, b))
            if not (os.path.exists(p) and os.path.exists(q)): continue
            A, C = dfio.Clip.load(p), dfio.Clip.load(q); X, _ = dfio.fk(man(w).mesh, A.hip[-2:], A.rot[-2:]); Y, _ = dfio.fk(man(w).mesh, C.hip[:2], C.rot[:2]); jump = np.linalg.norm(X[-1] - [0, 0, dz] - Y[0], axis=-1); va, vb = (X[1] - X[0]) * 60, (Y[1] - Y[0]) * 60; out.append((a, b, w, jump.max(), np.linalg.norm(va - vb, axis=-1).max()))
    return out


if __name__ == "__main__":
    names = sys.argv[1:] or sorted({f[:-6] for f in os.listdir(FOLDER) if f.endswith("_b.dfa")})
    print(f"{'':14s}{line(None)}")
    for n in names: print(f"{n:14s}{line(measure(*(dfio.Clip.load(os.path.join(FOLDER, f'{n}_{w[0]}.dfa')) for w in WHO)))}", flush=True)
    print("\njoins: farthest jump of any bone, change of speed")
    for a, b, w, d, v in joins(): print(f"  {a:13s} > {b:13s} {w:6s} {d*100:6.2f} cm  {v:5.2f} m/s{'   <-- LOOK' if d > .005 else ''}")
