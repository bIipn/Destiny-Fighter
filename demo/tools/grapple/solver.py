"""Poses two bodies together, one frame or a whole clip at a time.

Every frame starts from a wished-for pose. The solver finds the smallest, smoothest change to it that keeps hands and feet
where they are told to be, skin out of skin, everything above the ground and every joint inside human limits.
The unknowns are 72 numbers per man and frame: 3 for where the hips are, 3 for the turn of each of the 23 bones.
(Damped least squares; all frames are solved at once, so a correction eases in before it is needed and out after.)
"""
import numpy as np
from scipy.linalg import solveh_banded
from people import J, NJ, man, mat_to_quat

NV = 3 + 3 * NJ                       # unknowns per man
DEG = np.pi / 180
WHO = ("boone", "truck")


# ---------------------------------------------------------------- small maths on arrays of turns
def exp(r):
    r = np.asarray(r, float)
    a = np.linalg.norm(r, axis=-1)[..., None, None]
    K = skew(r)
    small = a < 1e-5
    s = np.where(small, 1 - a * a / 6, np.sin(a) / np.where(small, 1, a))
    c = np.where(small, .5 - a * a / 24, (1 - np.cos(a)) / np.where(small, 1, a * a))
    return np.eye(3) + s * K + c * (K @ K)
def log(R):
    R = np.asarray(R, float)
    v = np.stack([R[..., 2, 1] - R[..., 1, 2], R[..., 0, 2] - R[..., 2, 0], R[..., 1, 0] - R[..., 0, 1]], -1) / 2
    s = np.linalg.norm(v, axis=-1, keepdims=True)
    c = (np.trace(R, axis1=-2, axis2=-1)[..., None] - 1) / 2
    a = np.arctan2(s, c)
    k = np.where(s < 1e-6, 1 + a * a / 6, a / np.where(s < 1e-6, 1, s)); out = v * k
    flip = (a[..., 0] > np.pi - 1e-3)
    if np.any(flip):
        S = (R[flip] + np.eye(3)) / 2
        i = np.argmax(np.diagonal(S, axis1=-2, axis2=-1), -1)
        ax = S[np.arange(len(S)), i]
        ax = ax / np.linalg.norm(ax, axis=-1, keepdims=True)
        out[flip] = ax * a[flip]
    return out
def cross(a, b):
    a0, a1, a2, b0, b1, b2 = a[..., 0], a[..., 1], a[..., 2], b[..., 0], b[..., 1], b[..., 2]
    out = np.empty(np.broadcast_shapes(a.shape, b.shape))
    out[..., 0] = a1 * b2 - a2 * b1
    out[..., 1] = a2 * b0 - a0 * b2
    out[..., 2] = a0 * b1 - a1 * b0
    return out
def skew(v):
    z = np.zeros(v.shape[:-1])
    return np.stack([np.stack([z, -v[..., 2], v[..., 1]], -1), np.stack([v[..., 2], z, -v[..., 0]], -1), np.stack([-v[..., 1], v[..., 0], z], -1)],
        -2)
def left_jac(r):
    a = np.linalg.norm(r, axis=-1)[..., None, None]
    K = skew(r)
    s = a < 1e-4
    A = np.where(s, .5, (1 - np.cos(a)) / np.where(s, 1, a * a))
    C = np.where(s, 1 / 6, (a - np.sin(a)) / np.where(s, 1, a ** 3))
    return np.eye(3) + A * K + C * (K @ K)
def left_jac_inv(r):
    a = np.linalg.norm(r, axis=-1)[..., None, None]
    K = skew(r)
    s = a < 1e-4
    h = a / 2
    C = np.where(s, 1 / 12, 1 / np.where(s, 1, a * a) * (1 - h * np.cos(h) / np.where(s, 1, np.sin(h))))
    return np.eye(3) - .5 * K + C * (K @ K)
def unit(v): v = np.asarray(v, float); return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)


# ---------------------------------------------------------------- what a body can do (degrees)
def limits(m):
    """Per joint: ("box", axes, low, high) on the turn itself; ("cone", rest direction, middle, widest angle, most twist); ("hinge", axis,
    along, low, high, most twist)."""
    out = {}
    q = lambda n: dfio_axes(m, n)
    out["Spine"] = ("box", np.eye(3), (-6, -4, -5), (9, 4, 5))
    out["Spine1"] = ("box", np.eye(3), (-18, -18, -18), (30, 18, 18))
    out["Spine2"] = ("box", np.eye(3), (-16, -22, -16), (28, 22, 16))
    out["Neck"] = ("box", np.eye(3), (-28, -32, -20), (28, 32, 20)); out["Head"] = ("box", np.eye(3), (-32, -40, -22), (28, 40, 22))
    for s, k in (("L", 1), ("R", -1)):
        lo, hi = np.array([-12, -24, -10.]), np.array([12, 22, 34.])
        out[f"{s} Clavicle"] = ("box", np.eye(3), lo if k > 0 else (-12, -22, -34), hi if k > 0 else (12, 24, 10))
        x, y, z = q(f"{s} UpperArm"); out[f"{s} UpperArm"] = ("cone", x, unit([.62 * k, -.12, .78]), 118, 85)
        x, y, z = q(f"{s} Forearm"); out[f"{s} Forearm"] = ("hinge", z, x, -142, 8, 60)
        x, y, z = q(f"{s} Hand"); out[f"{s} Hand"] = ("box", np.stack([x, y, z]), (-42, -28, -82), (42, 28, 76))
        x, y, z = q(f"{s} Thigh"); out[f"{s} Thigh"] = ("cone", x, unit([.36 * k, -.62, .70]), 82, 50)
        x, y, z = q(f"{s} Calf"); out[f"{s} Calf"] = ("hinge", z, x, -150, 4, 16)
        out[f"{s} Foot"] = ("box", np.eye(3), (-34, -18, -20), (52, 18, 20)); out[f"{s} Toe0"] = ("box", np.eye(3), (-62, -2, -2), (22, 2, 2))
    return {J[k]: v for k, v in out.items()}
def dfio_axes(m, name): import dfio; q = m.bind_q[J[name]]; return [dfio.qrot(q, e) for e in np.eye(3)]

# How far each joint likes to stray from the wished-for pose, in degrees. Big, loose joints move first.
LOOSE = {"Bip01": 40, "Pelvis": .01, "Spine": 5, "Spine1": 13, "Spine2": 13, "Neck": 14, "Head": 16, "Clavicle": 11, "UpperArm": 45, "Forearm": 45,
    "Hand": 26, "Thigh": 40, "Calf": 40, "Foot": 22, "Toe0": 18}
def looseness(): return np.array([LOOSE[n.split()[-1]] * DEG for n in J])


class Solver:
    def __init__(self, root, R, loop=False):
        """root (F,2,3) and R (F,2,23,3,3): the wished-for poses."""
        self.men = [man(w) for w in WHO]
        self.root0, self.R0 = np.asarray(root, float).copy(), np.asarray(R, float).copy()
        self.F = len(self.root0)
        self.e = np.zeros((self.F, 2, NV))
        self.tasks = []
        self.lim = [limits(m) for m in self.men]
        self.w_ref = np.zeros((self.F, 2, NV)); self.w_ref[..., :3] = 1 / .08; self.w_ref[..., 3:] = np.repeat(1 / looseness(), 3)
        self.w_smooth = np.zeros((self.F, 2, NV))
        self.w_hit = 260.0
        self.w_ground = 330.0
        self.w_limit = 18.0
        self.soft = {}
        self.give = {}
        self.sink = [np.full((self.F, len(m.gp_w)), .004) for m in self.men]
        self.pairs = self._pairs()
        self.room = None
        self.skin_rows = None
        self.use_hits = True
        self._allowed = None
        self._sorted = {}
        self.anti = [np.array(m.affects) for m in self.men]

    # ------------------------------------------------------------ body maths
    def kin(self, e):
        k = {}
        R = exp(e[..., 3:].reshape(self.F, 2, NJ, 3)) @ self.R0
        root = self.root0 + e[..., :3]
        X, D = np.zeros((self.F, 2, NJ, 3)), np.zeros((self.F, 2, NJ, 3, 3))
        ax = np.zeros_like(D)
        arm = np.zeros((self.F, 2, NJ, NJ, 3))
        Jl = left_jac(e[..., 3:].reshape(self.F, 2, NJ, 3))
        for i, m in enumerate(self.men):
            X[:, i], D[:, i] = m.fk(root[:, i], R[:, i]); ax[:, i, 0] = Jl[:, i, 0]
            for b in range(1, NJ):
                ax[:, i, b] = D[:, i, m.rot_parent[b]] @ Jl[:, i, b]
                p = m.pos_parent[b]
                arm[:, i, b] = arm[:, i, p] + m.affects[p][None, :, None] * (X[:, i, b] - X[:, i, p])[:, None, :]
        k.update(R=R, X=X, D=D, ax=ax, arm=arm, Jl=Jl, root=root); return k

    def at(self, k, i, b, c, f=slice(None)): return k["X"][f, i, b] + np.einsum("...ij,...j->...i", k["D"][f, i, b], c)
    def way(self, k, i, b, v, f=slice(None)): return np.einsum("...ij,...j->...i", k["D"][f, i, b], v)
    def jac_point(self, k, i, b, c, f):
        """How a point fixed to a bone moves: (len(f),3,144). f, b and c may all vary row by row."""
        m = self.men[i]
        f = np.asarray(f)
        b = np.broadcast_to(b, f.shape)
        o = np.einsum("nij,nj->ni", k["D"][f, i, b], np.broadcast_to(c, (len(f), 3)))
        arm = k["arm"][f, i, b] + m.affects[b][..., None] * o[:, None, :]
        ax = k["ax"][f, i]; Jr = cross(np.swapaxes(ax, -1, -2), arm[:, :, None, :])          # (n, joint, axis, xyz)
        out = np.zeros((len(f), 3, 2 * NV))
        s = i * NV
        out[:, [0, 1, 2], [s, s + 1, s + 2]] = 1
        out[:, :, s + 3:s + NV] = np.swapaxes(Jr.reshape(len(f), NJ * 3, 3), 1, 2)
        return out
    def jac_way(self, k, i, b, v, f):
        """How a direction fixed to a bone turns."""
        m = self.men[i]
        f = np.asarray(f)
        b = np.broadcast_to(b, f.shape)
        d = np.einsum("nij,nj->ni", k["D"][f, i, b], np.broadcast_to(v, (len(f), 3)))
        ax = np.swapaxes(k["ax"][f, i], -1, -2) * m.affects[b][:, :, None, None]
        Jr = cross(ax, d[:, None, None, :])
        out = np.zeros((len(f), 3, 2 * NV))
        s = i * NV
        out[:, :, s + 3:s + NV] = np.swapaxes(Jr.reshape(len(f), NJ * 3, 3), 1, 2)
        return out
    def jac_local(self, k, i, j, g):
        """Row(s) for something that depends only on joint j's own turn, given its slope g (F,n,3) against a small turn in the parent's frame."""
        out = np.zeros((self.F, g.shape[1], 2 * NV)); s = i * NV + 3 + 3 * j; out[:, :, s:s + 3] = g @ k["Jl"][:, i, j]; return out

    # ------------------------------------------------------------ skin against skin
    def _pairs(self):
        a, b, same = [], [], []; n = [len(m.cap_names) for m in self.men]
        for x in range(n[0]):
            for y in range(n[1]): a.append((0, x)); b.append((1, y))
        for i, m in enumerate(self.men):
            for x in range(n[i]):
                for y in range(x + 1, n[i]):
                    if self._apart(m, m.cap_names[x], m.cap_names[y]): a.append((i, x)); b.append((i, y))
        return np.array(a), np.array(b)
    @staticmethod
    def _apart(m, x, y):
        """Which parts of one man can meet each other."""
        limb = lambda n: n.split()[-1] if n[:2] in ("L ", "R ") else n
        trunk = ("hips", "hips2", "belt", "belly", "belly2", "ribs", "chest", "shoulders")
        lx, ly = limb(x), limb(y)
        sx, sy = x[0] if x[:2] in ("L ", "R ") else "", y[0] if y[:2] in ("L ", "R ") else ""
        if lx in trunk and ly in trunk or {lx, ly} <= {"neck", "skull", "jaw", "shoulders", "chest"}: return False
        if not sx and not sy: return False
        if sx and sy and sx == sy:
            order = ("upperarm", "forearm", "palm1", "palm2", "fingers"); legs = ("thigh", "shin", "foot", "toes")
            if lx in order and ly in order: return {lx, ly} in ({"upperarm", "palm1"}, {"upperarm", "palm2"}, {"upperarm", "fingers"})
            if lx in legs and ly in legs: return {lx, ly} in ({"thigh", "foot"},)
            return True
        if sx and sy: return True
        t, l = (lx, ly) if lx in trunk or lx in ("neck", "skull", "jaw") else (ly, lx)
        if l == "upperarm": return t in ("belt", "belly", "hips", "hips2")
        if l == "thigh": return t in ("belly2", "ribs", "chest", "shoulders", "skull", "jaw")
        if l == "shin": return t in ("hips", "belt", "belly", "ribs", "chest")
        return True

    def hits(self, k):
        """Closest points of every pair of stand-in shapes: gap (F,pairs), contact points and outward direction."""
        A, Bb = self.pairs; ends = []
        for i, m in enumerate(self.men):
            X, D = k["X"][:, i][:, m.cap_bone], k["D"][:, i][:, m.cap_bone]
            ends.append((X + np.einsum("fcij,cj->fci", D, m.cap_a), X + np.einsum("fcij,cj->fci", D, m.cap_b)))
        def pick(S):
            p, q, ra, rb = (np.zeros((self.F, len(S), 3)), np.zeros((self.F, len(S), 3)), np.zeros(len(S)), np.zeros(len(S)))
            for i, m in enumerate(self.men):
                r = S[:, 0] == i
                c = S[r, 1]
                p[:, r] = ends[i][0][:, c]
                q[:, r] = ends[i][1][:, c]
                ra[r] = m.cap_ra[c]
                rb[r] = m.cap_rb[c]
            return p, q, ra, rb
        p1, q1, a1, b1 = pick(A)
        p2, q2, a2, b2 = pick(Bb)
        d1, d2, r = q1 - p1, q2 - p2, p1 - p2
        a = np.sum(d1 * d1, -1)
        e = np.sum(d2 * d2, -1)
        f = np.sum(d2 * r, -1)
        c = np.sum(d1 * r, -1)
        b = np.sum(d1 * d2, -1)
        den = a * e - b * b
        s = np.where(den > 1e-9, np.clip((b * f - c * e) / np.where(den > 1e-9, den, 1), 0, 1), .5)
        t = (b * s + f) / np.maximum(e, 1e-9)
        s = np.where(t < 0, np.clip(-c / np.maximum(a, 1e-9), 0, 1), np.where(t > 1, np.clip((b - c) / np.maximum(a, 1e-9), 0, 1), s))
        t = np.clip(t, 0, 1)
        x1, x2 = p1 + d1 * s[..., None], p2 + d2 * t[..., None]
        v = x1 - x2
        L = np.linalg.norm(v, axis=-1)
        gap = L - (a1 + (b1 - a1) * s) - (a2 + (b2 - a2) * t)
        return gap, s, t, v / np.maximum(L, 1e-6)[..., None]

    def allow(self):
        """How far each pair may sink into each other: flesh gives. Set with soft[(name on Boone, name on Truck)] = metres, or a single name."""
        if self._allowed is not None and self._allowed[0] == self.soft: return self._allowed[1]
        A, Bb = self.pairs; out = np.full((1, len(A)), .006); nm = lambda i, c: self.men[i].cap_names[c]
        for p in range(len(A)):
            i, x, j, y = A[p, 0], nm(*A[p]), Bb[p, 0], nm(*Bb[p])
            fat = {"belly": .022, "belly2": .022, "belt": .022, "hips": .012, "hips2": .014, "thigh": .012, "ribs": .010, "chest": .010,
                "shoulders": .010, "upperarm": .010, "neck": .010}
            out[:, p] += fat.get(x.split()[-1], 0) + fat.get(y.split()[-1], 0)
            if i == j: out[:, p] = np.maximum(out[:, p], self._rest_overlap(i)[x, y] + .01)
            for key in ((WHO[i] + " " + x, WHO[j] + " " + y), (WHO[j] + " " + y, WHO[i] + " " + x)):
                if key in self.soft: out[:, p] = self.soft[key]
        self._allowed = dict(self.soft), out; return out
    _rest = {}
    def _rest_overlap(self, i):
        """How much a man's own stand-in shapes overlap when he just stands there."""
        if i not in Solver._rest:
            m = self.men[i]
            n = len(m.cap_names)
            a, b = m.bind_p[m.cap_bone] + m.cap_a, m.bind_p[m.cap_bone] + m.cap_b
            u = np.linspace(0, 1, 12)[:, None]
            out = {}
            P = [a[c] * (1 - u) + b[c] * u for c in range(n)]; r = [m.cap_ra[c] * (1 - u) + m.cap_rb[c] * u for c in range(n)]
            for x in range(n):
                for y in range(n):
                    out[m.cap_names[x], m.cap_names[y]] = max(0, float((r[x] + r[y].T - np.linalg.norm(P[x][:, None] - P[y][None], axis=-1)).max()))
            Solver._rest[i] = out
        return Solver._rest[i]

    # ------------------------------------------------------------ everything the solver tries to satisfy
    def rows(self, e):
        k = self.kin(e); r, Js = [], []
        def add(f, res, Jf):
            """res (n,k) for frames f; Jf() gives (n,k,144) and is only asked for if this step is taken."""
            full = np.zeros((self.F, res.shape[1])); full[f] = res; r.append(full); Js.append((f, res.shape[1], Jf))
        for t in self.tasks: t.rows(self, k, add)
        self._limit_rows(k, add); self._ground_rows(k, add)
        if self.use_hits: self._hit_rows(k, add)
        if self.skin_rows is not None: self.skin_rows(self, k, add)
        quad = 0.5 * np.sum((self.w_ref * e) ** 2)
        if self.F > 2: quad += 0.5 * np.sum((self.w_smooth[1:-1] * (e[2:] - 2 * e[1:-1] + e[:-2])) ** 2)
        R = np.concatenate(r, 1) if r else np.zeros((self.F, 0)); return k, R, Js, 0.5 * np.sum(R * R) + quad
    def slopes(self, Js):
        out = np.zeros((self.F, sum(n for _, n, _ in Js), 2 * NV)); at = 0
        for f, n, Jf in Js: out[f, at:at + n] = Jf(); at += n
        return out

    def _kinds(self, i):
        """The joints of one man sorted by the kind of limit they have, as arrays."""
        if i not in self._sorted:
            out = {}
            for j, L in self.lim[i].items(): out.setdefault(L[0], []).append((j, *L[1:]))
            self._sorted[i] = {kind: [np.array(c, float) if n else np.array(c) for n, c in enumerate(zip(*rows))] for kind, rows in out.items()}
        return self._sorted[i]
    def past(self, k, i):
        """How far every limited joint of one man is past its limits: joints (n), numbers (F,n,3) in radians with their sign, and the slope
        of each (F,n,3,3)."""
        joints, over, slopes = [], [], []
        beyond = lambda v, lo, hi: np.where(v > hi, v - hi, np.where(v < lo, v - lo, 0))
        dot = lambda a, b: np.sum(a * b, -1)
        F = len(k["R"])
        for kind, c in self._kinds(i).items():
            js = c[0]; R = k["R"][:, i, js]; joints.append(js); turn = lambda v: np.einsum("fjab,jb->fja", R, v)
            if kind == "box":
                _, ax, lo, hi = c
                rv = log(R)
                over.append(beyond(np.einsum("fjb,jab->fja", rv, ax), lo * DEG, hi * DEG))
                slopes.append(lambda ax=ax, rv=rv: ax @ left_jac_inv(rv))
            elif kind == "cone":
                _, u, mid, wide, tw = c
                d = turn(u)
                a = np.arccos(np.clip(dot(d, mid), -1, 1))
                t, gt = twist(R, u, d)
                over.append(np.stack([np.maximum(a - wide * DEG, 0), beyond(t, -tw * DEG, tw * DEG), np.zeros_like(a)], -1))
                slopes.append(lambda d=d, mid=mid, a=a,
                    gt=gt: np.stack([-cross(d, mid) / np.maximum(np.sin(a), 1e-3)[..., None], gt, np.zeros_like(gt)], -2))
            else:
                _, h, u, lo, hi, tw = c
                d = turn(u)
                a = np.arctan2(dot(d, cross(h, u)), dot(d, u))
                dh = dot(d, h)
                side = np.arcsin(np.clip(dh, -1, 1))
                hr = turn(h)
                back = unit(hr - d * dot(hr, d)[..., None])
                hh = unit(h - d * dh[..., None])
                t = np.arctan2(dot(cross(hh, back), d), dot(hh, back))
                over.append(np.stack([beyond(a, lo * DEG, hi * DEG), 2 * side, beyond(t, -tw * DEG, tw * DEG)], -1))
                slopes.append(lambda h=h, d=d: np.stack([np.broadcast_to(h, d.shape), 2 * cross(d, h), d], -2))
        return np.concatenate(joints), np.concatenate(over,
            1), lambda: np.concatenate([np.broadcast_to(s_, (F,) + s_.shape[-3:]) for s_ in (g() for g in slopes)], 1)
    def _limit_rows(self, k, add):
        f = np.arange(self.F); w = self.w_limit
        for i in range(2):
            js, over, slope = self.past(k, i)
            if i in self.give: over = np.sign(over) * np.maximum(np.abs(over) - self.give[i], 0)
            on = over != 0; n = np.nonzero(on.any((0, 2)))[0]
            if not len(n): continue
            def Jf(i=i, js=js, on=on, n=n, slope=slope):
                g = w * on[..., None][:, n] * slope()[:, n] @ k["Jl"][:, i, js[n]]; out = np.zeros((self.F, len(n) * 3, 2 * NV)); s = i * NV + 3
                for q, j in enumerate(js[n]): out[:, 3 * q:3 * q + 3, s + 3 * j:s + 3 * j + 3] = g[:, q]
                return out
            add(f, w * over[:, n].reshape(self.F, -1), Jf)

    def low(self, k, i):
        """Heights of the skin points of one man, (F,n)."""
        m = self.men[i]
        return sum(m.gp_w[:, c] * (k["X"][:, i][:, m.gp_bone[:, c], 1] + np.einsum("fnj,nj->fn", k["D"][:, i][:, m.gp_bone[:, c], 1], m.gp_at[:, c]))
            for c in range(2))
    def _ground_rows(self, k, add):
        w = self.w_ground
        for i, m in enumerate(self.men):
            under = self.low(k, i) + self.sink[i]; f, n = np.nonzero(under < 0)
            if len(f):
                self._scatter(add, f, w * under[f, n], lambda f=f, n=n, i=i,
                    m=m: w * sum(m.gp_w[n, c][:, None] * self.jac_point(k, i, m.gp_bone[n, c], m.gp_at[n, c], f)[:, 1] for c in range(2)))

    def _hit_rows(self, k, add):
        gap, s, t, n = self.hits(k); deep = gap + (self.allow() if self.room is None else self.room); f, p = np.nonzero(deep < 0); w = self.w_hit
        if not len(f): return
        A, Bb = self.pairs
        def Jf():
            out = np.zeros((len(f), 2 * NV))
            for S, u, sg in ((A, s, 1), (Bb, t, -1)):
                for i, m in enumerate(self.men):
                    r = S[p, 0] == i
                    if r.any():
                        c = S[p[r], 1]
                        q = u[f[r], p[r]][:, None]
                        out[r] += sg * np.einsum("ni,nij->nj", n[f[r], p[r]],
                            self.jac_point(k, i, m.cap_bone[c], m.cap_a[c] * (1 - q) + m.cap_b[c] * q, f[r]))
            return w * out
        self._scatter(add, f, w * deep[f, p], Jf)

    def _scatter(self, add, f, res, Jf):
        """Rows that belong to single frames, a different number in each."""
        order = np.argsort(f, kind="stable")
        f = f[order]
        slot = np.arange(len(f)) - np.searchsorted(f, f)
        n = slot.max() + 1
        R = np.zeros((self.F, n))
        R[f, slot] = res[order]
        def full(): G = np.zeros((self.F, n, 2 * NV)); G[f, slot] = Jf()[order]; return G
        add(np.arange(self.F), R, full)

    # ------------------------------------------------------------ the solve
    def run(self, steps=30, damp=1e-3, tol=1e-4, say=False):
        F, n = self.F, 2 * NV
        wr2 = (self.w_ref ** 2).reshape(F, n)
        ws2 = (self.w_smooth ** 2).reshape(F, n)
        k, R, Js, cost = self.rows(self.e)
        first = cost
        for it in range(steps):
            G = self.slopes(Js)
            H = np.matmul(np.swapaxes(G, 1, 2), G)
            g = np.einsum("fki,fk->fi", G, R) + wr2 * self.e.reshape(F, n)
            d = np.arange(n)
            H[:, d, d] += wr2 + 1e-9
            off1, off2 = np.zeros((F, n)), np.zeros((F, n))
            if F > 2:
                ee = self.e.reshape(F, n)
                dd = ws2[1:-1] * (ee[2:] - 2 * ee[1:-1] + ee[:-2])
                g[2:] += dd
                g[1:-1] -= 2 * dd
                g[:-2] += dd
                H[2:, d, d] += ws2[1:-1]
                H[1:-1, d, d] += 4 * ws2[1:-1]
                H[:-2, d, d] += ws2[1:-1]
                off1[1:-1] -= 2 * ws2[1:-1]; off1[:-2] -= 2 * ws2[1:-1]; off2[:-2] += ws2[1:-1]
            better = False
            for _ in range(8):
                x = self._banded(H, off1, off2, g, damp); new = self.e + x.reshape(self.e.shape); k, R2, Js2, c2 = self.rows(new)
                if c2 < cost: better = True; break
                damp = damp * 6 + 1e-6
            if not better: break
            gain = cost - c2; self.e, R, Js, cost = new, R2, Js2, c2; damp = max(damp / 4, 1e-7)
            if say: print(f"   step {it:2d}  cost {cost:.4g}  damp {damp:.1e}")
            if gain < tol * cost: break
        self.cost = cost; self.first = first; return self

    def _banded(self, H, off1, off2, g, damp):
        F, n = self.F, 2 * NV; H = H.copy(); d = np.arange(n); H[:, d, d] += damp * (H[:, d, d] + 1.0)
        if F == 1: return -np.linalg.solve(H[0], g[0])
        bw = 2 * n if F > 2 else n; ab = np.zeros((bw + 1, F * n))                   # lower band: ab[i-j, j]
        for j in range(n): ab[:n - j, np.arange(F) * n + j] = H[:, j:, j].T
        ab[n, :(F - 1) * n] += off1[:-1].ravel()
        if F > 2: ab[2 * n, :(F - 2) * n] += off2[:-2].ravel()
        return -solveh_banded(ab, g.ravel(), lower=True, check_finite=False, overwrite_ab=True)

    def result(self): k = self.kin(self.e); return k["root"], k["R"], k["X"], k["D"]


def twist(R, u, d):
    """Turn about the bone's own length, and its slope. R (F,n,3,3), u (n,3)."""
    q = mat_to_quat(R.reshape(-1, 3, 3)).reshape(R.shape[:-2] + (4,))
    s = np.sign(q[..., 3:])
    q = q * np.where(s == 0, 1, s)
    t = 2 * np.arctan2(np.sum(q[..., :3] * u, -1), q[..., 3])
    return t, (u + d) / np.maximum(1 + np.sum(d * u, -1), .05)[..., None]
