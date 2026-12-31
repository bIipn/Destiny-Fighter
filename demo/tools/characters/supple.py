"""Make skin bend well: new bone weights for shoulders, armpits, elbows, waist, hips and knees.

The avatars' weights were made for thinner men. On big shoulders they turn the skin inside out when the arms go up. So the fighters' own clips are played, and for
each of many different poses this works out how the skin should lie: the bent surface is smoothed until no fold is left, then the muscles are put back on top of it.
The four weights per point that come closest to that in all poses together are the new ones. At rest nothing changes.
"""
import glob
import os

import numpy as np
from scipy.optimize import nnls
from scipy.sparse import coo_matrix, diags

import dfio
import mesh as mx

CLIPS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../assets/anim")
JOINTS = ["Pelvis", "Spine", "Spine1", "Spine2", "Neck", "Head"] + [side + n for side in ("L ", "R ") for n in ("Clavicle", "UpperArm", "Forearm", "Thigh", "Calf")]


def poses(m, folders, count=72):
    """The most different poses in these clips. Returns bone places and directions, (count, bones, 3 and 4)."""
    clips = [dfio.Clip.load(f) for d in folders for f in sorted(glob.glob(os.path.join(CLIPS, d, "*.dfa")))]; hip, rot = (np.concatenate([getattr(c, k)[::3] for c in clips]) for k in ("hip", "rot"))
    q = rot[:, [mx.B[n] for n in JOINTS]]; far = np.full(len(q), 9.0); pick = [0]                # each next pose is the one least like those already picked
    for _ in range(count - 1): far = np.minimum(far, np.sum(1 - np.sum(q * q[pick[-1]], 2) ** 2, 1)); pick.append(int(far.argmax()))
    return dfio.fk(m, hip[pick], rot[pick])

def frames(p, T, n):
    """A small set of axes standing on the surface at every point. T: triangles, n: number of points."""
    a, b, c = (p[T[:, k]] for k in range(3)); f = np.cross(b - a, c - a); up = np.zeros((n, 3)); run = np.zeros((n, 3))
    for k in range(3): np.add.at(up, T[:, k], f)
    first = np.full(n, -1); first[T[::-1].ravel()] = np.roll(T, -1, 1)[::-1].ravel(); has = first >= 0; run[has] = p[first[has]] - p[has]; up = mx.unit(up); run = mx.unit(run - up * np.sum(run * up, 1, keepdims=True))
    return np.stack([run, up, np.cross(run, up)], 2)

def bend(m, parts=("_body", "_head"), folders=("boone", "vs", "pair", "everett", "nathan", "jonathan", "billy"), top=1.545, rounds=24, keep=0.02):
    """Give the skin of these parts better weights. top: height of the jaw, above which nothing changes; rounds: how far a fold is smoothed out; keep: pull toward the old weights."""
    ids = np.unique(np.concatenate([mx.tris(m, k).ravel() for k in parts]).astype(int)); w = mx.weld(m.verts["pos"][ids]); n = w.max() + 1; one = np.zeros(n, int); one[w] = ids; at = np.zeros(len(m.verts), int); at[ids] = w
    T = at[np.concatenate([mx.tris(m, k) for k in parts]).astype(int)]; T = T[(T[:, 0] != T[:, 1]) & (T[:, 1] != T[:, 2]) & (T[:, 2] != T[:, 0])]; e = np.concatenate([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]]); A = coo_matrix((np.ones(2 * len(e)), (np.r_[e[:, 0], e[:, 1]], np.r_[e[:, 1], e[:, 0]])), (n, n)).tocsr(); A.data[:] = 1; A = diags(1 / np.maximum(np.asarray(A.sum(1)).ravel(), 1)) @ A
    v = m.verts["pos"][one].astype(float); old = mx.weights(m)[one].astype(float); J = [mx.B[k] for k in JOINTS]; ours = old[:, J].sum(1); free = (ours > 0.97) & (v[:, 1] < top); g = free.astype(float)
    for _ in range(6): g = 0.5 * g + 0.5 * (A @ g)
    g = np.clip(2 * g - 1, 0, 1) * free                                                       # fades out toward hands, feet and face
    smooth = lambda x, k: x if k == 0 else smooth(0.5 * x + 0.5 * (A @ x), k - 1); near = old[:, J]
    for _ in range(10): near = np.maximum(near, 0.8 * (A @ near))                               # which bones may pull at a point: those of its neighbours too
    P, Q = poses(m, folders); R = dfio.to_mat(Q); M = np.einsum("pbij,bjk->pbik", R, m.inv_bind); M[..., 3] += P; h = np.c_[v, np.ones(n)]; soft = smooth(old, 6)
    flat = smooth(v, rounds); F = frames(flat, T, n); d = np.einsum("nji,nj->ni", F, v - flat); goal = np.zeros((len(P), n, 3))
    for p in range(len(P)): s = smooth(np.einsum("nb,bij,nj->ni", soft, M[p], h, optimize=True), rounds); goal[p] = s + np.einsum("nij,nj->ni", frames(s, T, n), d)
    new = old.copy(); each = np.einsum("pbij,nj->npbi", M[:, J], h)                            # where every bone alone would take the point
    for i in np.where(g > 0)[0]:
        c = np.argsort(-near[i])[:7]; c = c[near[i, c] > 0.01]
        for last in (0, 1):
            X = np.concatenate([each[i][:, c].transpose(0, 2, 1).reshape(-1, len(c)) - np.repeat(goal[:, i].reshape(-1, 1), len(c), 1), keep * np.sqrt(len(P)) * np.eye(len(c)), 30 * np.ones((1, len(c)))]); y = np.r_[np.zeros(3 * len(P)), keep * np.sqrt(len(P)) * soft[i, J][c], 30.0]
            x, _ = nnls(np.linalg.qr(np.c_[X, y])[1][:, :-1], np.linalg.qr(np.c_[X, y])[1][:, -1]); c, x = c[np.argsort(-x)[:4]], np.sort(x)[::-1][:4]
        new[i] = 0; new[i, np.array(J)[c]] = x / x.sum()
    new = old * (1 - g[:, None]) + smooth(new, 2) * g[:, None]; mx.set_weights(m, new[w], ids); return ids
