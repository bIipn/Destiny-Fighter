"""The real skin, for the last and finest pass. The solver first works with simple rounded shapes; this finds where the drawn
bodies still cut into each other or into the ground, and tells the solver to push exactly those places apart.
"""
import numpy as np
from scipy.spatial import cKDTree
from people import B, BONES, CORE, J, NJ, man                                        # (people.py also shows Python where dfio is)
import dfio
from solver import DEG, WHO, exp

# How far flesh may give (metres): the two parts' numbers are added to BASE. More than this looks like cutting, not pressing.
BASE, SOFT = .006, {"Bip01": .006, "Pelvis": .006, "Spine": .007, "Spine1": .007, "Spine2": .004, "Thigh": .004, "Calf": .002, "UpperArm": .003,
    "Clavicle": .003, "Neck": .002}
GROUND = {"Foot": .003, "Toe0": .003, "Hand": .003}                                  # everything else may press 8 mm into loose gravel
WIDE = {J[n] for n in ("Bip01", "Pelvis", "Spine", "Spine1", "Spine2", "L Thigh", "R Thigh")}   # parts that need more than one point to rest on


def inside(dist, side):
    """How deep points are inside a skin, from their 5 nearest skin points (distance, and how far out along that skin's own outward direction).
    At least 4 of the 5 must agree, and the way out must lead straight back to the surface: a sleeve is open at the armpit and the cuff.
    Outside: minus the distance."""
    ok = ((side < -.001) & (-side > .85 * dist - .012)).sum(1) >= 4; return np.where(ok, np.minimum(dist[:, 0], -np.median(side, 1)), -dist[:, 0])


def tree(V, keep):
    """A search tree over the chosen points only, and what they were called before. (Most of a body is nowhere near the other man.)"""
    # the last one stands for "nothing near"
    c = np.nonzero(keep)[0]
    return cKDTree(V[c], balanced_tree=False, compact_nodes=False), np.append(c, 0)


class Skin:
    """One man's skin with his fingers in the shape a clip gives them."""
    def __init__(self, who, hands):
        m = self.m = man(who)
        nodes = list(range(NJ)) + [b for s in "LR" for b in m.fingers[s]]
        where = {b: n for n, b in enumerate(nodes)}
        up = np.array([where.get(b, -1) for b in range(len(BONES))])
        for b in range(len(BONES)):
            k = b
            while up[k] < 0: k = m.mesh.parent[k]
            up[b] = up[k]
        self.node, self.w = up[m.joints], m.weights
        self.off = m.skin
        self.bp = m.bind_p[nodes]
        self.nodes = nodes
        self.main = m.main
        self.hands = hands
        self.nrm = m.normal
        top = m.joints[np.arange(len(m.skin)), m.weights.argmax(1)]
        finger = np.isin(top, nodes[NJ:])
        cell = np.floor(m.skin / .014).astype(int)
        _, first = np.unique(cell, axis=0, return_index=True)
        self.probe = {True: first, False: first[~finger[first]]}
        self.rel = {s: self._fingers(s, *hands[s]) for s in "LR"}
    def _fingers(self, s, curl, swing):
        """Finger bones as seen from the hand: turns (F,15,3,3) and places (F,15,3)."""
        m = self.m; F = len(curl); D, X = np.zeros((F, 15, 3, 3)), np.zeros((F, 15, 3)); hand = m.bind_p[B[f"{s} Hand"]]
        for k, b in enumerate(m.fingers[s]):
            z, y = (dfio.qrot(m.bind_q[b], np.array(a)) for a in ([0, 0, 1.0], [0, 1.0, 0]))
            R = exp(z * curl[:, k, None])
            R = R @ exp(y * swing[:, None]) if k == 0 else R
            if k % 3 == 0: D[:, k] = R; X[:, k] = m.bind_p[b] - hand
            else: D[:, k] = D[:, k - 1] @ R; X[:, k] = X[:, k - 1] + D[:, k - 1] @ (m.bind_p[b] - m.bind_p[m.fingers[s][k - 1]])
        return D, X
    def pose(self, X, D, f):
        """Skin points and outward directions in frame f, from the 23 solved bones."""
        P, Q = [X], [D]
        for s in "LR": h = J[f"{s} Hand"]; d, x = (a[min(f, len(a) - 1)] for a in self.rel[s]); Q.append(D[h] @ d); P.append(X[h] + x @ D[h].T)
        P, Q = np.concatenate(P), np.concatenate(Q)
        M = np.concatenate([Q, (P - np.einsum("nij,nj->ni", Q, self.bp))[..., None]], 2).reshape(len(P), 12)
        T = np.einsum("vk,vkm->vm", self.w, M[self.node]).reshape(-1, 3, 4)
        n = np.einsum("vij,vj->vi", T[..., :3], self.nrm)
        return np.einsum("vij,vj->vi", T[..., :3], self.off) + T[..., 3], n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)


class Flesh:
    """fingers: whether they count as well. Not at first, because they are fitted to whatever the hand ends up on (see wrap)."""
    def __init__(self, S, hands, every=1, fingers=False):
        self.S, self.skins, self.every, self.fingers, self.w, self.set = S, [Skin(w, hands[w]) for w in WHO], every, fingers, 280.0, None
        self.owed = {}
        self.turn = 0
    def find(self, k):
        """Lists every place that is too deep: which man and bone, where on it, against which man and bone (or the ground)."""
        S = self.S; out = []; worst = 0.0; soft = lambda j: SOFT.get(CORE[j].split()[-1], 0)
        # the odd frames in one round, the even ones in the next
        frames = sorted({0, S.F - 1, *range(self.turn % self.every, S.F, self.every)})
        self.turn += 1
        for f in frames:
            skin = [s.pose(k["X"][f, i], k["D"][f, i], f) for i, s in enumerate(self.skins)]; X, D = k["X"][f], k["D"][f]
            for i, s in enumerate(self.skins):
                y = skin[i][0][:, 1]; low = np.nonzero(y < .012)[0]; low = low[np.argsort(y[low])]
                for v in self._spread(low, s.main[low], skin[i][0]):
                    j = s.main[v]
                    out.append((f, i, j, D[i, j].T @ (skin[i][0][v] - X[i, j]), -1, 0, np.array([0, 1.0, 0]) * skin[i][0][v], np.array([0, 1.0, 0]),
                        GROUND.get(CORE[j].split()[-1], .008)))
            for a, b in ((0, 1), (1, 0)):
                A, C = self.skins[a], self.skins[b]
                (Va, _), (Vb, Nb) = skin[a], skin[b]
                p = A.probe[self.fingers]
                q = Va[p]
                p = p[((q > Vb.min(0)) & (q < Vb.max(0))).all(1)]
                if not len(p): continue
                q = Va[p]; t, name = tree(Vb, ((Vb > q.min(0) - .14) & (Vb < q.max(0) + .14)).all(1))
                if t.n < 5: continue
                d, near = t.query(q, k=5, distance_upper_bound=.14)
                near = name[near]
                ok = np.isfinite(d[:, 4])
                p, d, near = p[ok], d[ok], near[ok]
                side = np.einsum("pkj,pkj->pk", Va[p][:, None] - Vb[near], Nb[near])
                deep = inside(d, side)
                r = np.nonzero(deep > -.006)[0]
                r = r[np.argsort(-deep[r])]
                p, near, deep = p[r], near[r, 0], deep[r]; pick = self._spread(np.arange(len(p)), A.main[p] * NJ + C.main[near], Va[p], A.main[p])
                for n in pick:
                    v, c = p[n], near[n]
                    j, l = A.main[v], C.main[c]
                    allowed = BASE + soft(j) + soft(l)
                    worst = max(worst, deep[n] - allowed)
                    out.append((f, a, j, D[a, j].T @ (Va[v] - X[a, j]), b, l, D[b, l].T @ (Vb[c] - X[b, l]), D[b, l].T @ Nb[c], allowed))
        self.worst = worst; self.set = [np.array(x) for x in zip(*out)] if out else None
        if out and S.F > 12: self._ease(k)
        if out: self._insist(k)
        return self
    def _insist(self, k):
        """A grip that pulls the other way would keep half of a cut open for ever: whatever is still too deep now is pushed that much
        harder from the next round on."""
        f, i, j, o, b, l, p, n, allowed = self.set
        F = self.S.F
        over = np.maximum(-self.gaps(k)[0], 0)
        keys = list(zip(i.tolist(), j.tolist(), b.tolist(), l.tolist()))
        more = {}
        for q, key in enumerate(keys):
            if over[q] > 0 and (F == 1 or 0 < f[q] < F - 1):
                a = more.setdefault(key, np.zeros(F))
                a[f[q]:f[q] + self.every] = np.maximum(a[f[q]:f[q] + self.every], over[q])
        for key, a in more.items(): self.owed[key] = np.minimum(self.owed.get(key, 0) + .7 * a, .03)
        for q, key in enumerate(keys): allowed[q] -= self.owed[key][f[q]] if key in self.owed else 0
    def _ease(self, k, frames=9):
        """The first and last frame are fixed (another clip joins on there). Whatever is still pressed too deep in them may be so close by
        as well, a little less in every frame."""
        S = self.S; f, i, j, o, b, l, p, n, allowed = self.set; gap = self.gaps(k)[0]; left = {}
        for q in np.nonzero(((f == 0) | (f == S.F - 1)) & (gap < 0))[0]:
            key = (f[q] > 0, i[q], j[q], b[q], l[q])
            left[key] = max(left.get(key, 0), -gap[q])
        if left:
            for q in range(len(f)):
                for end, near in ((False, f[q]), (True, S.F - 1 - f[q])):
                    if near < frames: allowed[q] += left.get((end, i[q], j[q], b[q], l[q]), 0) * (1 - near / frames)
    @staticmethod
    def _spread(order, group, V, part=None, gap=.075):
        """The first of each group, and for wide parts up to three that lie apart."""
        got = {}; part = group if part is None else part
        for n, g in zip(order, group):
            have = got.setdefault(int(g), []); most = 3 if int(part[n] if part is not group else g) in WIDE else 2
            if len(have) < most and all(np.linalg.norm(V[n] - V[h]) > gap for h in have): have.append(n)
        return [n for v in got.values() for n in v]
    def gaps(self, k):
        """How much room is left at every listed place (negative: too deep), with the way out."""
        f, i, j, o, b, l, p, n, allowed = self.set
        g = b < 0
        m = ~g
        xa = k["X"][f, i, j] + np.einsum("nij,nj->ni", k["D"][f, i, j], o)
        xb, nw = p.copy(), n.copy()
        xb[m] = k["X"][f[m], b[m], l[m]] + np.einsum("nij,nj->ni", k["D"][f[m], b[m], l[m]], p[m])
        xb[g] = 0
        nw[m] = np.einsum("nij,nj->ni", k["D"][f[m], b[m], l[m]], n[m])
        return np.sum((xa - xb) * nw, 1) + allowed, nw
    def rows(self, S, k, add):
        if self.set is None: return
        f, i, j, o, b, l, p, n, allowed = self.set; gap, nw = self.gaps(k); on = np.nonzero(gap < 0)[0]
        if not len(on): return
        def Jf():
            out = np.zeros((len(on), S.e.shape[2] * 2))
            for man_ in (0, 1):
                r = np.nonzero(i[on] == man_)[0]
                out[r] += np.einsum("ni,nij->nj", nw[on[r]], S.jac_point(k, man_, j[on[r]], o[on[r]], f[on[r]])) if len(r) else 0
                r = np.nonzero(b[on] == man_)[0]
                out[r] -= np.einsum("ni,nij->nj", nw[on[r]], S.jac_point(k, man_, l[on[r]], p[on[r]], f[on[r]])) if len(r) else 0
            return self.w * out
        S._scatter(add, f[on], self.w * gap[on], Jf)


def settle(S, hands, holding, rounds=4, steps=4, every=1, fit=4):
    """A few rounds of: find what cuts, push it apart. The simple shapes step back a little and only guard against big mistakes.
    Then the fingers are fitted, and whatever a finger cannot get out of moves the whole hand. Returns the fitted fingers."""
    A, C = S.pairs
    S.room = (S.allow() if S.room is None else S.room) + np.where(A[:, 0] != C[:, 0], .014, 0)
    now = wrap(S, S.kin(S.e), hands, holding, fit)
    for fingers, times in ((False, rounds), (True, max(rounds // 2, 1))):
        fl = Flesh(S, now, every, fingers); S.skin_rows = fl.rows
        for _ in range(times): fl.find(S.kin(S.e)); S.run(steps, damp=1e-3, tol=1e-3)
        now = wrap(S, S.kin(S.e), hands, holding, fit if not fingers else min(fit, 2))
    return now


# ---------------------------------------------------------------- fingers close until they touch
SWING = np.array([-58, -44, -30, -14, 4, 22]) * DEG                                   # how far a thumb may stand off from the hand
def _curls(name): from poses import shape; return shape(name)
def fade(u): u = np.clip(u, 0, 1); return 1 - u * u * (3 - 2 * u)
def wrap(S, k, hands, holding, every=2):
    """Fits every finger to what the hand is on. hands[who][side] = (curl (F,15), swing (F,)); holding(who, side) -> (F,) 0..1.
    A hand that holds something closes each finger until it meets skin or gravel; any other hand only opens a finger that would go in.
    Thumbs may also swing away from the hand, so that they end up beside a neck and not in it."""
    (flat, _), (fist, _) = _curls("flat"), _curls("fist")
    U = np.linspace(0, 1, 15)
    span = fist - flat
    frames = np.arange(0, S.F, every)
    frames = np.append(frames, S.F - 1) if frames[-1] != S.F - 1 else frames
    skins = [Skin(w, hands[w]) for w in WHO]; grid = {}; new = {w: {} for w in WHO}; fit = {}
    for i, sk in enumerate(skins):
        top = sk.m.joints[np.arange(len(sk.m.skin)), sk.m.weights.argmax(1)]
        for s in "LR":
            pts = {}
            for a in range(5):
                for w in range(len(SWING)) if a == 0 else (3,):
                    D, X = sk._fingers(s, flat + U[:, None] * span, np.full(15, SWING[w])); q = []
                    for c in range(3):
                        b = sk.m.fingers[s][a * 3 + c]
                        v = np.nonzero(top == b)[0]
                        v = v[:: max(len(v) // 16, 1)]
                        q.append(X[:, None, a * 3 + c] + (sk.m.skin[v] - sk.m.bind_p[b]) @ np.swapaxes(D[:, a * 3 + c], 1, 2))
                    pts[a, w] = np.concatenate(q, 1)
            grid[i, s] = pts; fit[i, s] = np.zeros((len(frames), 6))
    asked = {(i, s): ((hands[w][s][0].reshape(-1, 5, 3) - flat.reshape(5, 3)) / span.reshape(5, 3)).mean(2) for i, w in enumerate(WHO) for s in "LR"}
    hold = {(i, s): holding(w, s) for i, w in enumerate(WHO) for s in "LR"}
    for n, f in enumerate(frames):
        skin = [s.pose(k["X"][f, i], k["D"][f, i], f) for i, s in enumerate(skins)]
        at = np.stack([k["X"][f, i, J[f"{s} Hand"]] for i in (0, 1) for s in "LR"])
        trees = [tree(v[0], (((v[0][:, None] - at) ** 2).sum(2) < .32 ** 2).any(1)) for v in skin]
        for (i, s), pts in grid.items():
            want = asked[i, s][f]
            swing = hands[WHO[i]][s][1][f]
            h = J[f"{s} Hand"]
            H, T = k["D"][f, i, h], k["X"][f, i, h]
            own = np.isin(skins[i].main, [h, J[f"{s} Forearm"]])
            best = np.append(want, swing)
            closing = hold[i, s][f] > .5
            thumb = []
            for (a, w), local in pts.items():
                p = T + local @ H.T; far = np.full(p.shape[:2], .1); flatp = p.reshape(-1, 3)
                for o in (0, 1):
                    t, name = trees[o]
                    if t.n < 4: continue
                    d, c = t.query(flatp, k=4, distance_upper_bound=.05)
                    c = name[c]
                    ok = np.isfinite(d[:, 3]) & (~own[np.where(d < 1, c, 0)].any(1) if o == i else True)
                    side = np.einsum("pkj,pkj->pk", flatp[ok][:, None] - skin[o][0][c[ok]], skin[o][1][c[ok]])
                    g = np.full(len(flatp), .1)
                    g[ok] = np.median(side, 1)
                    far = np.minimum(far, g.reshape(far.shape))
                room = np.minimum(far, p[..., 1]).min(1) + .004
                stop = np.nonzero(room < 0)[0]
                if not len(stop): free = 1.0
                elif stop[0] == 0: free = U[np.argmax(room[:4])]
                else:
                    first = stop[0]
                    free = U[first - 1] + (U[1] - U[0]) * room[first - 1] / (room[first - 1] - room[first])
                got = min(free, max(want[a], .12) + .45) if closing and len(stop) else min(want[a], free)
                if a: best[a] = got
                else:
                    deep = max(-room[:4].max(), 0) if len(stop) and stop[0] == 0 else 0
                    thumb.append((60 * deep + .5 * abs(got - want[0]) + .5 * abs(SWING[w] - swing), got, SWING[w] if deep or len(stop) else swing))
            # a soft choice, so the thumb never jumps from one answer to another
            c = np.array([t[0] for t in thumb])
            g = np.exp(-(c - c.min()) / .06)
            g = g / g.sum()
            best[0], best[5] = g @ [t[1] for t in thumb], g @ [t[2] for t in thumb]
            fit[i, s][n] = best
    for i, w in enumerate(WHO):
        for s in "LR":
            full = np.stack([np.interp(np.arange(S.F), frames, fit[i, s][:, a]) for a in range(6)], 1)
            # the first and last frame stay as the pose alone gives them, so that the next clip joins on; the difference fades out slowly
            if S.F > 8:
                z = np.pad(full, ((4, 4), (0, 0)), "edge")
                g = np.exp(-.5 * (np.arange(-4, 5) / 1.8) ** 2)
                full2 = np.stack([np.convolve(z[:, a], g / g.sum(), "valid") for a in range(6)], 1)
                t = np.arange(S.F)
                m = min(15, S.F // 3)
                full = full2 + (full[0] - full2[0]) * fade(t / m)[:, None] + (full[-1] - full2[-1]) * fade(t[::-1] / m)[:, None]
            curl = hands[w][s][0]; new[w][s] = (curl + np.repeat(full[:, :5] - asked[i, s], 3, 1) * span, full[:, 5])
    return new
