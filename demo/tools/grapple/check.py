"""Measures finished clips from the posed skin, the way the game will draw it.

  python check.py [names...]        depth of one man in the other, cuts into the ground, feet and hands that slide, joint speeds, and every join
    --joins       only the joins          --every N     look at every Nth frame (default 1)          --from DIR     clips that lie somewhere else
build.py prints the same for every clip it makes, plus how well the grips hold and how far any joint is past what a body can do. It looks
only at every third frame to save time, so run this one at the end: it has found cuts that build.py stepped over.
"""
import argparse
import os
import numpy as np
from scipy.spatial import cKDTree
from flesh import inside
from people import DEMO, J, man
from solver import DEG, WHO
import dfio

NAME = list(J)
FOLDER = os.path.join(DEMO, "assets/anim/pair")


def posed(who, clip, frames, only=slice(None)):
    """The skin that counts (see people.py) and its outward directions (n,v,3), plus bone places and turns. only: just these points."""
    h = man(who)
    m = h.mesh
    P, Q = dfio.fk(m, clip.hip[frames], clip.rot[frames])
    skin, normal, joints, weights = (x[only] for x in (h.skin, h.normal, h.joints, h.weights))
    V, N = (np.zeros((len(frames), len(skin), 3)) for _ in range(2))
    for k in range(len(frames)):
        T = np.zeros((len(m.parent), 3, 4))
        M = dfio.to_mat(Q[k])
        T[..., :3] = M @ m.inv_bind[:, :, :3]
        T[..., 3] = np.einsum("bij,bj->bi", M, m.inv_bind[:, :, 3]) + P[k]
        for c in range(4):
            t, w = T[joints[:, c]], weights[:, c:c + 1]
            V[k] += (np.einsum("vij,vj->vi", t[..., :3], skin) + t[..., 3]) * w
            N[k] += np.einsum("vij,vj->vi", t[..., :3], normal) * w
    return V, N / np.maximum(np.linalg.norm(N, axis=-1, keepdims=True), 1e-9), P, Q


def depths(Va, Vb, Nb, tree=None):
    """How deep each vertex of A is inside B (0 outside), and the nearest vertex of B."""
    out, who = np.zeros(len(Va)), np.zeros(len(Va), int)
    lo, hi = Vb.min(0) - .01, Vb.max(0) + .01
    near = np.nonzero(((Va > lo) & (Va < hi)).all(1))[0]
    if not len(near): return out, who
    d, k = (tree or cKDTree(Vb)).query(Va[near], k=5)
    s = np.einsum("pkj,pkj->pk", Va[near][:, None] - Vb[k], Nb[k])
    out[near] = np.maximum(inside(d, s), 0)
    who[near] = k[:, 0]
    return out, who


def slides(clip, who, touching=.007):
    """Feet and hands that drift over the gravel while they are on it: (metres, name, first frame, last frame), the worst of each.
    Rolling from heel to toe and turning on the spot are fine, so only the slowest point that touches counts. The steps are added up with
    their direction, so trembling cancels out."""
    out = []; fr = np.arange(len(clip.rot))
    for part in ("L Foot", "R Foot", "L Hand", "R Hand"):
        own = [J[part]] + ([J[part[0] + " Toe0"]] if "Foot" in part else [])
        V = posed(who, clip, fr, np.nonzero(np.isin(man(who).main, own))[0])[0]
        on = V[..., 1] < touching
        D = np.diff(V[..., [0, 2]], axis=0)
        d = np.where(on[1:] & on[:-1], np.linalg.norm(D, axis=-1), 9)
        path, start, worst = [np.zeros(2)], 0, (0.0, part, 0, 0)
        for f, i in enumerate(d.argmin(1)):
            if d[f, i] > 8: path, start = [np.zeros(2)], f + 1; continue
            path.append(path[-1] + D[f, i]); far = np.linalg.norm(np.array(path) - path[-1], axis=1); k = int(far.argmax())
            if far[k] > worst[0]: worst = (float(far[k]), part, start + k, f + 1)
        out.append(worst)
    return out


def measure(cb, ct, every=3, contacts=()):
    """cb, ct: the two dfio clips. contacts: (man, bone, other man, bone, frames) that should touch, from Clip.contacts. Everything in
    metres and degrees a second."""
    fr = np.arange(0, len(cb.rot), every); V, N, P = {}, {}, {}
    for i, (w, c) in enumerate(((WHO[0], cb), (WHO[1], ct))): V[i], N[i], P[i], _ = posed(w, c, fr)
    out = {k: v for n in ("depth", "under", "gap", "slide", "spin", "snap") for k, v in ((n, 0), (n + "_at", ""))}
    tree = {(i, n): cKDTree(V[i][n], balanced_tree=False, compact_nodes=False) for i in (0, 1) for n in range(len(fr))}
    for a, b in ((0, 1), (1, 0)):
        ma, mb = man(WHO[a]).main, man(WHO[b]).main
        for n, f in enumerate(fr):
            d, k = depths(V[a][n], V[b][n], N[b][n], tree[b, n]); q = d.argmax()
            if d[q] > out["depth"]: out["depth"] = d[q]; out["depth_at"] = f"{WHO[a]} {NAME[ma[q]]} in {NAME[mb[k[q]]]} at {f}"
    for i, x, j, y, on in contacts:
        mine = np.nonzero(man(WHO[i]).main == x)[0]; his = np.nonzero(man(WHO[j]).main == y)[0]
        for n, f in enumerate(fr):
            if f not in on: continue
            d = (cKDTree(V[j][n][his]) if i == j else tree[j, n]).query(V[i][n][mine])[0].min()
            if d > out["gap"]: out["gap"] = d; out["gap_at"] = f"{WHO[i]} {NAME[x]} on {NAME[y]} at {f}"
    for i, c in enumerate((cb, ct)):
        y = V[i][:, :, 1]; q = np.unravel_index(y.argmin(), y.shape)
        if -y[q] > out["under"]: out["under"] = -y[q]; out["under_at"] = f"{WHO[i]} {NAME[man(WHO[i]).main[q[1]]]} at {fr[q[0]]}"
        far, part, f0, f1 = max(slides(c, WHO[i]))
        if far > out["slide"]: out["slide"] = far; out["slide_at"] = f"{WHO[i]} {part} {f0}-{f1}"
        r = c.rot[:, :23]; w = np.clip(np.abs(np.sum(r[1:] * r[:-1], -1)), 0, 1); spin = 2 * np.arccos(w) / DEG * c.fps
        dq = dfio.qmul(dfio.qinv(r[:-1]), r[1:])
        vel = 2 * dq[..., :3] * np.sign(dq[..., 3:]) / DEG * c.fps
        snap = np.linalg.norm(np.diff(vel, axis=0), axis=-1)
        q, z = (np.unravel_index(x.argmax(), x.shape) for x in (spin, snap))
        if spin[q] > out["spin"]: out["spin"] = spin[q]; out["spin_at"] = f"{WHO[i]} {NAME[q[1]]} at {q[0]}"
        if snap[z] > out["snap"]: out["snap"] = snap[z]; out["snap_at"] = f"{WHO[i]} {NAME[z[1]]} at {z[0]}"
    return out


def line(m):
    if m is None:
        return ("cm: worst depth in the other man, under the ground, open gap at a grip, slide of a foot or hand; "
                "degrees a second: fastest joint, sharpest change")
    return "  ".join(f"{word} {m[n] * k:{size}} {'(' + m[n + '_at'] + ')' if m[n + '_at'] else ''}" for word, n, k,
        size in (("in", "depth", 100, "4.1f"), ("under", "under", 100, "3.1f"), ("gap", "gap", 100, "3.1f"), ("slide", "slide", 100, "3.1f"),
        ("spin", "spin", 1, "4.0f"), ("snap", "snap", 1, "4.0f")))


# ---------------------------------------------------------------- joins: (clip, next clip, how far the anchor moves along +Z)
SHOT_DRIVE, SLAM_DRIVE = 1.90, .60
JOINS = [("shot", "mount_loop", SHOT_DRIVE), ("stuff", "choke_loop", 0), ("choke_loop", "choke_out", 0), ("choke_loop", "choke_finish", 0),
    ("clinch_in", "clinch_loop", 0), ("clinch_loop", "clinch_out", 0),
    *[("mount_loop", n, 0) for n in ("mount_loop", "elbow_l", "elbow_r", "buck_l", "buck_r", "ko_ground")],
    *[(n, "mount_loop", 0) for n in ("elbow_l", "elbow_r", "save_l", "save_r")], ("buck_l", "save_l", 0), ("buck_r", "save_r", 0),
    ("buck_l", "thrown_l", 0), ("buck_r", "thrown_r", 0), ("thrown_l", "getup_l", 0), ("thrown_r", "getup_r", 0), ("tap_loop", "tap_loop", 0),
    ("tap_loop", "release", 0), ("tap_loop", "late", 0), ("release", "help_up", 0), ("release", "help_refused", 0), ("rest_loop", "rest_loop", 0),
    ("choke_loop", "choke_loop", 0), ("clinch_loop", "clinch_loop", 0),
    ("mount_loop", "rest_in", 0), ("rest_in", "rest_loop", 0), ("rest_loop", "rest_out", 0), ("rest_out", "mount_loop", 0),
    *[j for q in "lr" for j in (("rest_loop", f"rest_elbow_{q}", 0), (f"rest_elbow_{q}", "mount_loop", 0), ("rest_loop", f"rest_buck_{q}", 0),
        (f"rest_buck_{q}", f"save_{q}", 0), (f"rest_buck_{q}", f"thrown_{q}", 0), (f"elbow_{q}", "tap_in", 0), ("clinch_loop", f"clinch_body_{q}", 0),
        (f"clinch_body_{q}", "clinch_loop", 0))], ("tap_in", "tap_loop", 0), ("tap_in", "late", 0), ("tap_in", "release", 0),
    *[j for n in ("knee_l", "knee_r") for j in (("clinch_loop", n, 0), (n, "clinch_loop", 0))], ("clinch_loop", "slam", 0), ("slam", "mount_loop", SLAM_DRIVE),
    ("../everett/sig", "mount_loop", SLAM_DRIVE)]


def joins(folder=FOLDER):
    """For each join: the farthest any bone jumps (m), and the biggest change in hip speed (m/s)."""
    out = []
    for a, b, dz in JOINS:
        for i, w in enumerate(WHO):
            p, q = (os.path.join(folder, f"{n}_{w[0]}.dfa") for n in (a, b))
            if not (os.path.exists(p) and os.path.exists(q)): continue
            A, C = dfio.Clip.load(p), dfio.Clip.load(q)
            X, _ = dfio.fk(man(w).mesh, A.hip[-2:], A.rot[-2:])
            Y, _ = dfio.fk(man(w).mesh, C.hip[:2], C.rot[:2])
            jump = np.linalg.norm(X[-1] - [0, 0, dz] - Y[0], axis=-1)
            va, vb = (X[1] - X[0]) * 60, (Y[1] - Y[0]) * 60
            out.append((a, b, w, jump.max(), np.linalg.norm(va - vb, axis=-1).max()))
    return out


if __name__ == "__main__":
    a = argparse.ArgumentParser()
    a.add_argument("names", nargs="*")
    a.add_argument("--from", dest="folder", default=FOLDER)
    a.add_argument("--every", type=int, default=1)
    a.add_argument("--joins", action="store_true")
    a = a.parse_args()
    if not a.joins:
        print(f"{'':14s}{line(None)}")
        for n in a.names or sorted({f[:-6] for f in os.listdir(a.folder) if f.endswith("_b.dfa")}):
            print(f"{n:14s}{line(measure(*(dfio.Clip.load(os.path.join(a.folder, f'{n}_{w[0]}.dfa')) for w in WHO), every=a.every))}", flush=True)
    if a.joins or not a.names:
        print("\njoins: farthest jump of any bone, change of speed")
        for x, y, w, d, v in joins(a.folder): print(f"  {x:13s} > {y:13s} {w:6s} {d*100:6.2f} cm  {v:5.2f} m/s{'   <-- LOOK' if d > .005 else ''}")
