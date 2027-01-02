"""How soft flesh lies on a bent body, worked out the slow way, as an example for the skin weights (supple.py).

Every point of the skin wants to keep its place among its neighbours and its distance to the skin on the far side of the limb (struts through the body, so nothing caves in).
Away from the joints the bones hold it. For one pose, the places that suit all points best together are found in a few rounds ("as rigid as possible").
"""
import numba
import numpy as np
from scipy.sparse import coo_matrix, diags

import mesh as mx


def struts(v, n, T, count=6, wide=0.9, far=0.32, seed=3):
    """Pairs of points that face each other through the body: rays from every point inward, in a cone. v: points, n: normals, T: triangles."""
    from embreex import rtcore_scene as rs
    from embreex.mesh_construction import TriangleMesh
    scene = rs.EmbreeScene(); TriangleMesh(scene, v[T].astype(np.float32)); r = np.random.default_rng(seed); out = []
    for k in range(count):
        d = mx.unit(-n + (wide * mx.unit(r.normal(size=v.shape)) * r.random((len(v), 1)) ** 0.5 if k else 0)); o = v + d * 0.0015; hit = scene.run(o.astype(np.float32), d.astype(np.float32), query="INTERSECT"); i = np.nonzero(hit >= 0)[0]; t = T[hit[i]]
        j = t[np.arange(len(i)), np.linalg.norm(np.cross(v[t] - o[i, None], d[i, None]), axis=2).argmin(1)]; L = np.linalg.norm(v[i] - v[j], axis=1); ok = (L > 0.004) & (L < far) & (i != j); out.append(np.stack([i[ok], j[ok]], 1))
    return np.unique(np.sort(np.concatenate(out), 1), axis=0)

@numba.njit(cache=True)
def turned(x, R, e, w, d, grow):
    """One look round: how the neighbourhood of every point has turned (R, improved a little from last time), and the pull (grow) this turn asks for."""
    C = np.zeros((len(x), 3, 3)); grow[:] = 0
    for k in range(len(e)):
        i, j = e[k]
        for a in range(3):
            p = w[k] * (x[i, a] - x[j, a])
            for b in range(3): C[i, a, b] += p * d[k, b]; C[j, a, b] += p * d[k, b]
    for i in range(len(x)):                                        # nearest rotation, by turning step by step toward it (Mueller and others, 2016)
        for _ in range(4):
            o0 = o1 = o2 = 0.0; s = 1e-12
            for b in range(3):
                r0, r1, r2, c0, c1, c2 = R[i, 0, b], R[i, 1, b], R[i, 2, b], C[i, 0, b], C[i, 1, b], C[i, 2, b]; o0 += r1 * c2 - r2 * c1; o1 += r2 * c0 - r0 * c2; o2 += r0 * c1 - r1 * c0; s += r0 * c0 + r1 * c1 + r2 * c2
            s = abs(s) + 1e-12; o0 /= s; o1 /= s; o2 /= s; a = np.sqrt(o0 * o0 + o1 * o1 + o2 * o2)
            if a < 1e-7: break
            c, t = np.cos(a), np.sin(a); u0, u1, u2 = o0 / a, o1 / a, o2 / a
            for b in range(3):
                r0, r1, r2 = R[i, 0, b], R[i, 1, b], R[i, 2, b]; q = (u0 * r0 + u1 * r1 + u2 * r2) * (1 - c); R[i, 0, b] = r0 * c + (u1 * r2 - u2 * r1) * t + u0 * q; R[i, 1, b] = r1 * c + (u2 * r0 - u0 * r2) * t + u1 * q; R[i, 2, b] = r2 * c + (u0 * r1 - u1 * r0) * t + u2 * q
    for k in range(len(e)):
        i, j = e[k]
        for a in range(3):
            g = 0.0
            for b in range(3): g += (R[i, a, b] + R[j, a, b]) * d[k, b]
            g *= 0.5 * w[k]; grow[i, a] += g; grow[j, a] -= g

class Flesh:
    def __init__(self, v, T, hold, stiff=0.6):
        """v: points at rest; T: triangles; hold: how strongly the bones hold each point (0 free, 1 as strong as a neighbour); stiff: strength of the struts."""
        e = np.unique(np.sort(np.concatenate([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]]), 1), axis=0); a, b, c = (v[T[:, k]] for k in range(3)); f = np.cross(b - a, c - a); n = np.zeros_like(v)
        for k in range(3): np.add.at(n, T[:, k], f)
        l = np.linalg.norm(v[e[:, 0]] - v[e[:, 1]], axis=1); mean = float(np.median(l)); s = struts(v, mx.unit(n), T); L = np.linalg.norm(v[s[:, 0]] - v[s[:, 1]], axis=1); self.e = np.concatenate([e, s]); self.w = np.concatenate([np.clip(mean / l, 0.2, 5), stiff * (mean / L) ** 2])
        i, j = self.e.T; N = len(v); A = coo_matrix((np.r_[self.w, self.w], (np.r_[i, j], np.r_[j, i])), (N, N)).tocsr(); self.hold = hold[:, None]; self.d = v[i] - v[j]; all_ = np.asarray(A.sum(1)).ravel() + hold; self.K = (diags(all_) - A).tocsr(); self.M = 1 / all_[:, None]

    def lie(self, start, aim, turn, rounds=24, steps=6):
        """Where the skin comes to rest. start: first guess; aim: where the bones would hold each point; turn: first guess of how every place has turned (n, 3, 3)."""
        x = start.copy(); R = turn.copy(); g = np.zeros_like(x)
        for _ in range(rounds):
            turned(x, R, self.e, self.w, self.d, g); r = g + self.hold * aim - self.K @ x; z = self.M * r; p = z.copy(); q = (r * z).sum(0)          # then a few steps of conjugate gradients
            for _ in range(steps): y = self.K @ p; a = q / np.maximum((p * y).sum(0), 1e-30); x += a * p; r -= a * y; z = self.M * r; new = (r * z).sum(0); p = z + new / np.maximum(q, 1e-30) * p; q = new
        return x
