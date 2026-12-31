"""The two bodies as the grappling tools see them.

Turns are kept "aligned": every bone has no turn at all in the bind pose (arms out, facing +Z), whatever axes the
game's skeleton uses inside. X is the man's own left, Y is up, Z is his front. Only export() knows the game's axes.
"""
import os
import sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
DEMO = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(DEMO, "tools"))
import dfio  # noqa: E402
from dfio import B, BONES, CORE, FINGERS  # noqa: E402

J = {name: i for i, name in enumerate(CORE)}       # the 23 bones that get solved; fingers follow a hand shape
NJ = len(CORE)
MASS = {"boone": 77.0, "truck": 127.0}
CUFF = .088                                         # a rolled sleeve counts as this thick at most (m from the middle of the arm)

# Share of body weight per bone (de Leva), moved toward the belly for Truck.
WEIGHT = {"Pelvis": .142, "Spine1": .139, "Spine2": .216, "Head": .081, "UpperArm": .027, "Forearm": .016, "Hand": .006,
          "Thigh": .10, "Calf": .0465, "Foot": .0145}


def orient_parent(name, parent):
    """Which bone a bone's turn is measured against. The game hangs collarbones on the neck and thighs on the lower
    spine; a body turns them against the ribcage and the pelvis, so poses are described that way."""
    if name.endswith("Clavicle"): return "Spine2"
    if name.endswith("Thigh"): return "Bip01"
    return parent


class Man:
    def __init__(self, who):
        self.who = who
        self.mesh = m = dfio.Mesh.load(os.path.join(DEMO, "assets/characters", who + ".dfm"))
        P, Q = m.bind_world(); self.bind_p, self.bind_q = P[0], Q[0]
        self.hip_height = m.hip_height
        self.pos_parent = np.array([m.parent[B[n]] for n in CORE])
        self.rot_parent = np.array([-1] + [J[orient_parent(n, CORE[self.pos_parent[J[n]]])] for n in CORE[1:]])
        self.offset = np.array([self.bind_p[i] - (self.bind_p[p] if p >= 0 else self.bind_p[i]) for i, p in enumerate(self.pos_parent)])
        self.affects = np.zeros((NJ, NJ), bool)        # affects[b, j]: turning joint j turns bone b
        for b in range(NJ):
            k = b
            while k >= 0: self.affects[b, k] = True; k = self.rot_parent[k]
        self._solid()
        self.fingers = {s: [B[f"{s} Finger{a}{b}"] for a in range(5) for b in ("", "1", "2")] for s in "LR"}
        self._capsules(); self._weights(); self._ground_points()

    def _solid(self):
        """The skin that counts when two bodies touch: body and head, without hair, beard, ties and the inner layers of rolled cloth.
        keep: which of the mesh's points those are; points added by _fill come after them. Everything below knows only these."""
        m = self.mesh; pos = m.verts["pos"].astype(float); joints, weights = m.verts["joints"].astype(int), m.verts["weights"] / 255.0
        n = m.verts["normal"][:, :3].astype(float); n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)
        main = self._to_core(joints[np.arange(len(pos)), weights.argmax(1)]); solid = np.zeros(len(pos), bool)
        for name, first, count in m.subs: solid[m.indices[first:first + count]] |= name.endswith(("_body", "_head"))
        self.skin, self.main = pos[solid], main[solid]                                     # end() needs these two
        for bone in ("Neck", *(f"{s} {n}" for s in "LR" for n in ("UpperArm", "Forearm", "Thigh", "Calf"))):
            a = self.bind_p[B[bone]]
            u = self.end(bone) - a
            u /= np.linalg.norm(u)
            v = np.nonzero(main == J[bone])[0]
            d = pos[v] - a
            out = d - np.outer(d @ u, u)
            r = np.maximum(np.linalg.norm(out, axis=1), 1e-6)
            solid[v[np.sum(out * n[v], 1) < (.3 if bone.endswith("Forearm") else -.2) * r]] = False
            # a loose cuff gives way until it lies on the arm
            if bone.endswith("Forearm"):
                pos[v] -= out * np.maximum(1 - CUFF / r, 0)[:, None]
        self.keep = np.nonzero(solid)[0]
        self.skin, self.main, self.normal, self.joints, self.weights = pos[solid], main[solid], n[solid], joints[solid], weights[solid]
        new = np.full(len(pos), -1)
        new[self.keep] = np.arange(len(self.keep))
        t = new[m.indices.reshape(-1, 3).astype(int)]
        self.tris = t[(t >= 0).all(1)]
        self._fill()

    def _fill(self, gap=.022):
        """Big triangles have nothing in their middle that could be tested, so points are added there, `gap` apart."""
        corner = self.skin[self.tris]
        size = np.linalg.norm(corner - np.roll(corner, 1, 1), axis=2).max(1)
        parts = np.minimum(np.ceil(size / gap).astype(int), 8)
        at, tri = [], []
        for n in range(2, 9):
            b = np.array([(i, j, n - i - j) for i in range(n + 1) for j in range(n + 1 - i) if max(i, j, n - i - j) < n]) / n
            r = np.nonzero(parts == n)[0]
            at.append(np.tile(b, (len(r), 1)))
            tri.append(np.repeat(r, len(b)))
        at, tri = np.concatenate(at), self.tris[np.concatenate(tri)]
        mix = lambda x: np.einsum("nc,nc...->n...", at, x[tri])
        pos = mix(self.skin)
        _, one = np.unique(np.floor(pos / (gap * .5)).astype(int), axis=0, return_index=True)
        at, tri, pos = at[one], tri[one], pos[one]; W = np.zeros((len(pos), len(BONES)))
        for c in range(3):
            for q in range(4): np.add.at(W, (np.arange(len(pos)), self.joints[tri[:, c], q]), at[:, c] * self.weights[tri[:, c], q])
        four = np.argsort(-W, axis=1)[:, :4]
        w = np.take_along_axis(W, four, 1)
        n = mix(self.normal)
        n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)
        self.skin, self.normal, self.joints, self.weights = np.vstack([self.skin, pos]), np.vstack([self.normal, n]), np.vstack([self.joints,
            four]), np.vstack([self.weights, w / w.sum(1, keepdims=True)])
        self.main = np.append(self.main, self._to_core(four[:, 0]))

    def _to_core(self, bones):
        """Fingers count as the hand, face bones as the head."""
        out = np.array(bones)
        for i in range(len(BONES)):
            k = i
            while k >= NJ: k = self.mesh.parent[k]
            out[np.asarray(bones) == i] = k
        return out

    # ------------------------------------------------------------ shape
    def end(self, name):
        """The far end of a bone in the bind pose."""
        nxt = {"Bip01": "Spine1", "Pelvis": "Spine1", "Spine": "Spine1", "Spine1": "Spine2", "Spine2": "Neck", "Neck": "Head"}
        for s in "LR":
            nxt.update({f"{s} Clavicle": f"{s} UpperArm", f"{s} UpperArm": f"{s} Forearm", f"{s} Forearm": f"{s} Hand", f"{s} Thigh": f"{s} Calf",
                f"{s} Calf": f"{s} Foot", f"{s} Foot": f"{s} Toe0"})
        if name in nxt: return self.bind_p[B[nxt[name]]]
        if name == "Head": return np.array([0, self.skin[self.main == J["Head"], 1].max(), self.bind_p[B["Head"]][2]])
        if name.endswith("Hand"): return self.bind_p[B[name[0] + " Finger2"]]
        if name.endswith("Toe0"): t = self.skin[self.main == J[name]]; return np.array([self.bind_p[B[name]][0], 0.02, t[:, 2].max()])
        raise KeyError(name)

    def _capsules(self):
        """Smooth stand-ins for the skin: rounded bars along the limbs and a stack of wide slabs for the trunk, all measured from the mesh."""
        caps = []
        def add(name, bone, a, b, ra, rb):
            o = self.bind_p[B[bone]]
            caps.append((name, J[bone], np.asarray(a, float) - o, np.asarray(b, float) - o, ra, rb))
        arms = np.isin(self.main, [J[f"{s} {n}"] for s in "LR" for n in ("UpperArm", "Forearm", "Hand")]) | (self.main == J["Head"])
        hip, s1, s2, nk = (self.bind_p[B[n]][1] for n in ("Bip01", "Spine1", "Spine2", "Neck"))
        levels = [("hips", "Bip01", hip - .03), ("hips2", "Bip01", hip + .06), ("belt", "Spine", s1 - .09), ("belly", "Spine1", s1 + .0),
            ("belly2", "Spine1", (s1 + s2) / 2), ("ribs", "Spine2", s2 + .01), ("chest", "Spine2", s2 + .09), ("shoulders", "Spine2", nk - .055)]
        for name, bone, h in levels:
            q = self.skin[~arms & (np.abs(self.skin[:, 1] - h) < .035)]
            front, back = np.percentile(q[:, 2], 97), np.percentile(q[:, 2], 3)
            half = np.percentile(np.abs(q[:, 0]), 95 if name != "shoulders" else 85)
            r = (front - back) / 2 * .97; x = max(half - r, .01); z = (front + back) / 2
            add(name, bone, (-x, h, z), (x, h, z), r, r)
        p = lambda n: self.bind_p[B[n]]
        hd = self.skin[self.main == J["Head"]]
        crown = hd[:, 1].max()
        wide = np.percentile(np.abs(hd[:, 0]), 97)
        mid = (np.percentile(hd[:, 2], 90) + np.percentile(hd[:, 2], 3)) / 2
        add("neck", "Neck", p("Neck") + [0, -.01, .0], p("Head") + [0, .01, 0], .066 * self.hip_height / .9, .062 * self.hip_height / .9)
        add("skull", "Head", (0, crown - wide - .035, mid + .02), (0, crown - wide - .002, mid - .025), wide * 1.0, wide * 1.0)
        add("jaw", "Head", (0, p("Head")[1] + .035, mid + .055), (0, p("Head")[1] + .06, mid + .05), .058 * self.hip_height / .9,
            .06 * self.hip_height / .9)
        for s in "LR":
            for name, bone in (("upperarm", "UpperArm"), ("forearm", "Forearm"), ("thigh", "Thigh"), ("shin", "Calf")):
                a, b = p(f"{s} {bone}"), self.end(f"{s} {bone}")
                L = np.linalg.norm(b - a)
                u = (b - a) / L
                d = self.skin[self.main == J[f"{s} {bone}"]] - a
                t = d @ u / L
                r = np.linalg.norm(d - np.outer(d @ u, u), axis=1)
                # a rolled sleeve covers the first part of a forearm; the bare rest decides
                lo = {"upperarm": .35, "thigh": .35, "forearm": .42, "shin": .12}[name]
                fit = np.array([(x, np.percentile(q, 45)) for x in np.linspace(lo, .92, 9) if len(q := r[np.abs(t - x) < .07]) > 5])
                k1, k0 = np.polyfit(*fit.T, 1)
                rs = fit[:, 1]
                ra, rb = min(k0, rs.max() * 1.08), k0 + k1
                add(f"{s} {name}", f"{s} {bone}", a, b, ra, rb)
            w, i1, i4 = p(f"{s} Hand"), p(f"{s} Finger1"), p(f"{s} Finger4"); k = self.hip_height / .9
            add(f"{s} palm1", f"{s} Hand", w, i1, .019 * k, .015 * k); add(f"{s} palm2", f"{s} Hand", w, i4, .019 * k, .014 * k)
            fx, fy = dfio.qrot(self.bind_q[B[f"{s} Hand"]], np.array([1.0, 0, 0])), dfio.qrot(self.bind_q[B[f"{s} Hand"]], np.array([0, 1.0, 0]))
            mid = (i1 + i4) / 2
            add(f"{s} fingers", f"{s} Hand", mid, mid + (fx * .055 + fy * .022) * k, .022 * k, .017 * k)
            toe = self.end(f"{s} Toe0")
            ball = p(f"{s} Toe0")
            f = np.array([1, 0, 1.0]) * (ball - p(f"{s} Foot"))
            f /= np.linalg.norm(f)
            r = .040 * k
            heel = np.array([p(f"{s} Foot")[0], r, p(f"{s} Foot")[2]]) - f * .055 * k
            add(f"{s} foot", f"{s} Foot", heel, np.array([ball[0], r * .92, ball[2]]), r, r * .92)
            add(f"{s} toes", f"{s} Toe0", np.array([ball[0], r * .9, ball[2]]), np.array([ball[0], r * .8, ball[2]]) + f * .045 * k, r * .9, r * .8)
        self.cap_names = [c[0] for c in caps]; self.cap = {n: i for i, n in enumerate(self.cap_names)}
        self.cap_bone = np.array([c[1] for c in caps])
        self.cap_a = np.array([c[2] for c in caps])
        self.cap_b = np.array([c[3] for c in caps])
        self.cap_ra = np.array([c[4] for c in caps])
        self.cap_rb = np.array([c[5] for c in caps])

    def _ground_points(self, count=260):
        """A few hundred points spread over the skin, to keep it above the gravel. Each rides on its two strongest bones.
        The last eight are the tips of the fingers of an open hand (gp_tip), four a side; they only count while the hand is open."""
        core = self._to_core(np.arange(len(BONES)))
        W = np.zeros((len(self.skin), NJ))
        np.add.at(W, (np.arange(len(self.skin))[:, None], core[self.joints]), self.weights)
        finger = np.isin(self.joints[np.arange(len(self.skin)), self.weights.argmax(1)], [b for s in "LR" for b in self.fingers[s]])
        pool = np.nonzero(~finger)[0]
        pick = [pool[np.argmin(self.skin[pool, 1])]]
        d = np.linalg.norm(self.skin[pool] - self.skin[pick[0]], axis=1)
        for _ in range(count - 1): k = pool[d.argmax()]; pick.append(k); d = np.minimum(d, np.linalg.norm(self.skin[pool] - self.skin[k], axis=1))
        pick = np.array(pick)
        two = np.argsort(-W[pick], axis=1)[:, :2]
        w = np.take_along_axis(W[pick], two, 1)
        self.gp_bone, self.gp_w = two, w / w.sum(1, keepdims=True)
        self.gp_at = self.skin[pick][:, None] - self.bind_p[two]
        tips = []
        for s in "LR":
            q = self.bind_q[B[f"{s} Hand"]]; fx, fy = dfio.qrot(q, np.array([1.0, 0, 0])), dfio.qrot(q, np.array([0, 1.0, 0]))
            for n in "14":
                r = np.isin(self.joints[np.arange(len(self.skin)), self.weights.argmax(1)], [B[f"{s} Finger{n}{x}"] for x in ("1", "2")])
                v = self.skin[r] - self.bind_p[B[f"{s} Hand"]]
                far = v @ fx > np.percentile(v @ fx, 80)
                tips += [(J[f"{s} Hand"], v[far][np.argmax(v[far] @ fy)]), (J[f"{s} Hand"], v[far][np.argmin(v[far] @ fy)])]
        self.gp_tip = {s: np.arange(4) + len(pick) + 4 * k for k, s in enumerate("LR")}
        b = np.array([t[0] for t in tips])
        o = np.array([t[1] for t in tips])
        self.gp_bone = np.vstack([self.gp_bone, np.stack([b, b], 1)])
        self.gp_w = np.vstack([self.gp_w, np.tile([1.0, 0.0], (8, 1))])
        self.gp_at = np.concatenate([self.gp_at, np.stack([o, o], 1)])

    def _weights(self):
        """Where the weight sits, for balance."""
        pts = []
        for n, f in WEIGHT.items():
            if self.who == "truck" and n == "Spine1": f += .05
            if self.who == "truck" and n in ("Thigh", "Spine2"): f -= .0166
            for s in ([""] if n in ("Pelvis", "Spine1", "Spine2", "Head") else ["L ", "R "]):
                b = "Bip01" if n == "Pelvis" else s + n; a = self.bind_p[B[b]]; e = self.end(b) if b != "Bip01" else a + [0, .06, 0]
                if n == "Spine1": a = a + [0, 0, .03]; e = e + [0, 0, .03]
                pts.append((J[b], (a + e) / 2 - self.bind_p[B[b]], f))
        self.com_bone = np.array([p[0] for p in pts])
        self.com_at = np.array([p[1] for p in pts])
        w = np.array([p[2] for p in pts])
        self.com_w = w / w.sum()
        self.mass = MASS[self.who]

    def girth(self, bone, t):
        """How thick a limb is at a share t along it, measured on the skin (radius, metres)."""
        a, e = self.bind_p[B[bone]], self.end(bone)
        L = np.linalg.norm(e - a)
        u = (e - a) / L
        d = self.skin[self.main == J[bone]] - a
        along = d @ u / L
        r = np.linalg.norm(d - np.outer(d @ u, u), axis=1)
        return float(np.percentile(r[np.abs(along - t) < .07], 62))

    def spot(self, bone, t=.5, way=(0, 0, 1), side=(0, 0, 0)):
        """A place on the skin: go a share t along a bone, step aside by `side` metres, then straight out along `way` until the skin.
        Returns (bone index, offset from the bone, outward direction), all in the aligned bind frame."""
        a = self.bind_p[B[bone]]; o = a + (self.end(bone) - a) * t + np.asarray(side, float); d = np.asarray(way, float) / np.linalg.norm(way)
        v0, v1, v2 = (self.skin[self.tris[:, k]] for k in range(3))
        e1, e2 = v1 - v0, v2 - v0
        h = np.cross(d, e2)
        det = np.sum(e1 * h, -1)
        ok = np.abs(det) > 1e-10
        inv = np.where(ok, 1 / np.where(ok, det, 1), 0)
        s = o - v0; u = np.sum(s * h, -1) * inv; q = np.cross(s, e1); v = q @ d * inv; dist = np.sum(e2 * q, -1) * inv
        near = np.isin(self.main[self.tris[:, 0]], self._around(J[bone]))
        hit = ok & near & (u >= -1e-6) & (v >= -1e-6) & (u + v <= 1 + 1e-6) & (dist > .004) & (dist < .35)
        far = dist[hit].max() if hit.any() else .05
        return J[bone], o + d * far - a, d

    def _around(self, j):
        near = {j, self.pos_parent[j]} | {i for i in range(NJ) if self.pos_parent[i] == j}
        if j in (J["Bip01"], J["Pelvis"], J["Spine"]): near |= {J[n] for n in ("Bip01", "Pelvis", "Spine", "Spine1", "L Thigh", "R Thigh")}
        return list(near)

    # ------------------------------------------------------------ posing
    def fk(self, root, R):
        """root (n,3) metres, R (n,23,3,3) aligned turns against rot_parent -> world positions (n,23,3) and turns (n,23,3,3)."""
        n = len(R); X, D = np.zeros((n, NJ, 3)), np.zeros((n, NJ, 3, 3)); D[:, 0] = R[:, 0]; X[:, 0] = root
        for i in range(1, NJ):
            D[:, i] = D[:, self.rot_parent[i]] @ R[:, i]; p = self.pos_parent[i]; X[:, i] = X[:, p] + D[:, p] @ self.offset[i]
        return X, D

    def export(self, root, R, fingers):
        """Aligned pose -> what a .dfa clip stores: hip (n,3) in hip heights and local turns (n,53,4). fingers: {"L": (n,15), "R": (n,15)}
        curl in radians, plus {"Lt","Rt"} thumb swing."""
        n = len(R); _, D = self.fk(root, R); Q = np.zeros((n, dfio.NUM_BODY, 4)); Q[..., 3] = 1
        for i in range(NJ): Q[:, i] = dfio.qmul(mat_to_quat(D[:, i]), self.bind_q[i])
        rot = np.zeros_like(Q); rot[:, 0] = Q[:, 0]
        for i in range(1, NJ): rot[:, i] = dfio.qmul(dfio.qinv(Q[:, self.mesh.parent[i]]), Q[:, i])
        for s in "LR":
            for k, b in enumerate(self.fingers[s]):
                curl = dfio.axis_angle(np.array([0, 0, 1.0]), fingers[s][:, k]); rot[:, b] = dfio.qmul(self.mesh.bind_rot[b], curl)
                if k == 0: rot[:, b] = dfio.qmul(rot[:, b], dfio.axis_angle(np.array([0, 1.0, 0]), fingers[s + "t"]))
        return root / self.hip_height, dfio.qnorm(rot)


def mat_to_quat(m):
    """Fast and safe for arrays (n,3,3)."""
    m = np.asarray(m, float)
    t = np.stack([m[:, 0, 0] - m[:, 1, 1] - m[:, 2, 2], m[:, 1, 1] - m[:, 0, 0] - m[:, 2, 2], m[:, 2, 2] - m[:, 0, 0] - m[:, 1, 1], m[:, 0, 0]
        + m[:, 1, 1] + m[:, 2, 2]], -1)
    k = t.argmax(-1)
    q = np.zeros((len(m), 4))
    s = np.sqrt(np.maximum(1 + t[np.arange(len(m)), k], 1e-12)) * 2
    for i in range(3):
        r = k == i; j, l = (i + 1) % 3, (i + 2) % 3
        if r.any():
            q[r, i] = s[r] / 4
            q[r, j] = (m[r, j, i] + m[r, i, j]) / s[r]
            q[r, l] = (m[r, l, i] + m[r, i, l]) / s[r]
            q[r, 3] = (m[r, l, j] - m[r, j, l]) / s[r]
    r = k == 3
    if r.any():
        q[r, 3] = s[r] / 4
        q[r, 0] = (m[r, 2, 1] - m[r, 1, 2]) / s[r]
        q[r, 1] = (m[r, 0, 2] - m[r, 2, 0]) / s[r]
        q[r, 2] = (m[r, 1, 0] - m[r, 0, 1]) / s[r]
    return q


_men = {}
def man(who):
    if who not in _men: _men[who] = Man(who)
    return _men[who]
