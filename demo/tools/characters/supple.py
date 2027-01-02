"""Make skin bend well: new bone weights for shoulders, armpits, elbows, waist, hips and knees.

The avatars' weights were made for thinner men. On big shoulders they turn the skin inside out when the arms go up. So the fighters' own clips and the hard poses of
poses.py are played, and for each of many different poses flesh.py works out how the skin should lie. The four weights per point that come closest to that in all
poses together are the new ones: closest in shape first (a whole shoulder may lie a little lower, but no point may stand out from its neighbours), then in place,
and the direction of the skin counts too: the graphics card turns it with the same weights, and a wrong one shows as a dark slit where there is none.
At rest nothing changes. CHAR_CLIPS: another folder of clips than assets/anim.
"""
import glob
import os
import subprocess
import sys
import tempfile

import numba
import numpy as np
from scipy.sparse import coo_matrix, diags

import dfio
import flesh
import mesh as mx

HERE = os.path.dirname(os.path.abspath(__file__)); CLIPS = os.environ.get("CHAR_CLIPS", os.path.join(HERE, "../../assets/anim"))
JOINTS = ["Pelvis", "Spine", "Spine1", "Spine2", "Neck", "Head"] + [side + n for side in ("L ", "R ") for n in ("Clavicle", "UpperArm", "Forearm", "Thigh", "Calf")]
SOFT = {"UpperArm": 0.150, "Forearm": 0.080, "Thigh": 0.165, "Calf": 0.095}                      # how far from each joint (metres) flesh is free to find its own place

TIPS = {"Calf": ("Thigh", 1, 0.032, 0.080, -0.100), "Forearm": ("UpperArm", -1, 0.014, 0.060, -0.070)}      # the bone above, which side is bony (1: the front), and how far along: up to here it goes with the lower bone, from here on with the upper one, and down to here


def tips(m, v, soft, hold):
    """Kneecap and elbow are bone under thin skin: they go with the shin and with the forearm and keep their shape, and the skin above them gives. Without this a knee bends like a hose."""
    P, Q = (x[0] for x in m.bind_world()[:2]); R = dfio.to_mat(Q); firm = np.zeros(len(v))
    for s in "LR":
        for b, (a, ahead, top, free, low) in TIPS.items():
            A, B = mx.B[f"{s} {a}"], mx.B[f"{s} {b}"]; up = mx.unit(P[A] - P[B]); out = mx.unit(np.cross(R[B][:, 2], R[B][:, 0])); out = out if out[2] * ahead > 0 else -out
            d = v - P[B]; u = d @ up; h = d - u[:, None] * up; r = np.linalg.norm(h, axis=1); ours = (soft[:, A] + soft[:, B] > 0.6) & (r < 0.14) & (np.abs(u) < 0.20)
            on = ours * mx.smooth(0.30, 0.80, h @ out / np.maximum(r, 1e-6)) * mx.smooth(low - 0.04, low, u) * (1 - mx.smooth(free + 0.03, free + 0.08, u)); share = 1 - mx.smooth(top, free, u)
            bone = np.zeros_like(soft); bone[:, B], bone[:, A] = share, 1 - share; soft = soft * (1 - on[:, None]) + bone * on[:, None]; solid = on * (2 * share - 1) ** 2; hold = np.maximum(hold, 0.2 * on + 9 * solid); firm = np.maximum(firm, solid)
    return soft, hold, firm


def poses(m, folders, count=56):
    """The most different poses in these clips, and after them the hard ones, each also mirrored. Returns bone places and directions, (poses, bones, 3 and 4), and how much each pose counts: more when the clips show it often."""
    clips = [dfio.Clip.load(f) for d in folders for f in sorted(glob.glob(os.path.join(CLIPS, d, "*.dfa")))]; hip, rot = (np.concatenate([getattr(c, k)[::3] for c in clips]) for k in ("hip", "rot"))
    q = rot[:, [mx.B[n] for n in JOINTS]]; far = np.full(len(q), 9.0); like = np.zeros(len(q), int); pick = []
    for k in range(count): pick.append(int(far.argmax())); d = np.sum(1 - np.sum(q * q[pick[k]], 2) ** 2, 1); like[d < far] = k; far = np.minimum(far, d)      # each next pose is the one least like those already picked
    often = np.clip(np.sqrt(np.bincount(like, minlength=count) * count / len(q)), 0.3, 3)
    with tempfile.TemporaryDirectory() as d: m.save(d + "/m.dfm"); subprocess.run([sys.executable, "-W", "ignore", os.path.join(HERE, "poses.py"), d + "/m.dfm", d + "/hard.dfa"], check=True); c = dfio.Clip.load(d + "/hard.dfa")     # a program of its own: the animation kit has a hands.py too
    return *dfio.fk(m, np.concatenate([hip[pick], c.hip]), np.concatenate([rot[pick], c.rot])), np.r_[often, np.ones(len(c.rot))]

def bend(m, parts=("_body", "_head"), folders=("boone", "vs", "pair", "everett", "nathan", "jonathan", "billy"), top=1.545, keep=0.0004, light=0.020, slide=0.25):
    """Give the skin of these parts better weights. top: height of the jaw, above which nothing changes; keep: pull toward the old weights; light: metres out of place that count as much as a direction that is wrong by one radian; slide: how much
    it counts when skin slides along itself, as it does when an arm turns about its length."""
    ids = np.unique(np.concatenate([mx.tris(m, k).ravel() for k in parts]).astype(int)); w = mx.weld(m.verts["pos"][ids]); n = w.max() + 1; one = np.zeros(n, int); one[w] = ids; at = np.zeros(len(m.verts), int); at[ids] = w
    T = at[np.concatenate([mx.tris(m, k) for k in parts]).astype(int)]; T = T[(T[:, 0] != T[:, 1]) & (T[:, 1] != T[:, 2]) & (T[:, 2] != T[:, 0])]; e = np.concatenate([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]]); A = coo_matrix((np.ones(2 * len(e)), (np.r_[e[:, 0], e[:, 1]], np.r_[e[:, 1], e[:, 0]])), (n, n)).tocsr(); A.data[:] = 1; A = diags(1 / np.maximum(np.asarray(A.sum(1)).ravel(), 1)) @ A
    v = m.verts["pos"][one].astype(float); old = mx.weights(m)[one].astype(float); J = [mx.B[k] for k in JOINTS]; ours = old[:, J].sum(1); free = (ours > 0.97) & (v[:, 1] < top); g = free.astype(float)
    for _ in range(6): g = 0.5 * g + 0.5 * (A @ g)
    g = np.clip(2 * g - 1, 0, 1) * free                                                       # fades out toward hands, feet and face
    smooth = lambda x, k: x if k == 0 else smooth(0.5 * x + 0.5 * (A @ x), k - 1); near = old[:, J]
    for _ in range(14): near = np.maximum(near, 0.85 * (A @ near))                              # which bones may pull at a point: those of its neighbours too
    at = m.bind_world()[0][0]; far = np.min([np.linalg.norm(v - at[mx.B[f"{s} {k}"]], axis=1) / r for s in "LR" for k, r in SOFT.items()], 0); hold = 0.004 + 0.25 * mx.smooth(0.85, 1.5, far) + 2.0 * (1 - g)
    P, Q, often = poses(m, folders); R = dfio.to_mat(Q); M = np.einsum("pbij,bjk->pbik", R, m.inv_bind); M[..., 3] += P; h = np.c_[v, np.ones(n)]; soft = smooth(old, 6) * g[:, None] + old * (1 - g[:, None]); goal = np.zeros((len(P), n, 3)); soft, hold, firm = tips(m, v, soft, hold)
    part = np.where(v[:, 1] < top + 0.05)[0]; spot = np.full(n, -1); spot[part] = np.arange(len(part)); t = spot[T]; body = flesh.Flesh(v[part], t[(t >= 0).all(1)], hold[part])
    for p in range(len(P)):
        B = np.einsum("nb,bij->nij", soft, M[p], optimize=True); goal[p] = a = np.einsum("nij,nj->ni", B, h); u, _, t = np.linalg.svd(B[part, :, :3]); u[np.linalg.det(u @ t) < 0, :, 2] *= -1; goal[p, part] = body.lie(a[part], a[part], u @ t)
    i = np.where(g > 0)[0]; pick = np.argsort(-near[i], 1)[:, :7]; may = np.take_along_axis(near[i], pick, 1) > 0.01; each = np.einsum("pbij,nj->nbpi", M[:, J], h[i]); each = np.take_along_axis(each, pick[:, :, None, None], 1) - goal[:, i].transpose(1, 0, 2)[:, None]     # where every bone alone would take the point, seen from where it should be
    face = np.stack([normals(x, T)[i] for x in goal], 1)[:, None]; way = np.einsum("pbij,nj->nbpi", M[:, J, :, :3], normals(v, T)[i]); way = np.take_along_axis(way, pick[:, :, None, None], 1) - face                     # the same for the direction of the skin there
    each = slide * each + (1 - slide) * (each * face).sum(3, keepdims=True) * face                                                                                                                                    # skin that only slides along itself does no harm
    was = np.take_along_axis(soft[i][:, J], pick, 1); spot = np.full(n, -1); spot[i] = np.arange(len(i)); A = A.tocsr(); cut = A[i][:, i].tocsr(); much = np.sqrt(often / often.mean())[:, None]; W = settle((much * each).astype(np.float32), (light * much * way).astype(np.float32), may, was, pick, cut.indptr, cut.indices, len(J), keep + 0.030 * firm[i])
    new = old.copy(); new[i] = 0; np.add.at(new, (np.repeat(i, 7), np.array(J)[pick].ravel()), W.ravel()); new = old * (1 - g[:, None]) + new * g[:, None]; mx.set_weights(m, new[w], ids); return ids

def normals(x, T):
    """Which way the skin faces at every point, from the places alone."""
    a, b, c = (x[T[:, k]] for k in range(3)); f = np.cross(b - a, c - a); n = np.stack([np.bincount(T.ravel(), np.repeat(f[:, k], 3), len(x)) for k in range(3)], 1); return mx.unit(n)

@numba.njit(cache=True)
def settle(each, way, may, was, pick, start, other, bones, keep, smooth=0.008, place=0.25, rounds=36, four=18):
    """The weights that bring every point closest to its place. each: (points, candidate bones, poses, 3), where a bone alone takes the point, seen from the goal; way: the same for the
    direction of the skin, as metres; may: which candidates count; was: weights to stay near to, and how much (keep, one number per point); pick: which bones the candidates are; start, other: the neighbours of every point, as in a sparse matrix.
    smooth: how much neighbours want equal weights; place: how much the place itself counts against the shape. After `four` rounds only the four strongest bones stay."""
    n, c, P = each.shape[0], each.shape[1], each.shape[2]; G = np.zeros((n, c, c)); W = was * may; off = np.zeros((n, P, 3)); may = may.copy()
    for i in range(n):
        W[i] /= max(W[i].sum(), 1e-9)
        for a in range(c):
            for b in range(a, c):
                q = 0.0
                for p in range(P):
                    for k in range(3): q += each[i, a, p, k] * each[i, b, p, k] + way[i, a, p, k] * way[i, b, p, k]
                G[i, a, b] = G[i, b, a] = q / P
    full = np.zeros((n, bones))
    for turn in range(rounds):
        for i in range(n):
            if turn == four:
                order = np.argsort(-W[i])
                for a in order[4:]: may[i, a] = False; W[i, a] = 0
                W[i] /= max(W[i].sum(), 1e-9)
            for p in range(P):
                for k in range(3):
                    q = 0.0
                    for a in range(c): q += W[i, a] * each[i, a, p, k]
                    off[i, p, k] = q                                # how far the point is from its goal in this pose
            full[i] = 0
            for a in range(c): full[i, pick[i, a]] += W[i, a]
        for i in range(n):
            m = start[i + 1] - start[i]; r = np.zeros(c); mean = np.zeros(c)
            if m:
                for j in other[start[i]:start[i + 1]]:
                    for a in range(c):
                        mean[a] += full[j, pick[i, a]] / m
                        if may[i, a]:
                            q = 0.0
                            for p in range(P):
                                for k in range(3): q += each[i, a, p, k] * off[j, p, k]
                            r[a] += q / P / m
            even = smooth if m else 0.0; near = keep[i]
            for _ in range(6):                                     # shift weight between two bones at a time, as long as it helps
                for a in range(c):
                    if not may[i, a]: continue
                    for b in range(a + 1, c):
                        if not may[i, b]: continue
                        d = (even + near) * (W[i, a] - W[i, b]) - even * (mean[a] - mean[b]) - near * (was[i, a] - was[i, b]) - (r[a] - r[b]) * (1 - place)
                        for k in range(c): d += W[i, k] * (G[i, a, k] - G[i, b, k])
                        x = d / max(G[i, a, a] + G[i, b, b] - 2 * G[i, a, b] + 2 * (even + near), 1e-12); x = min(max(x, -W[i, b]), W[i, a]); W[i, a] -= x; W[i, b] += x
    return W
