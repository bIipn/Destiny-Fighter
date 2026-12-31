"""Sculpting with distance: cones, eggs, slabs and lines that melt into each other, get cut out of each other, or press the skin in and out.

A Field is a list of such shapes in the order they were added. `Field.sampler(points)` answers, for many points at once, how far each one is
from the skin (negative inside) and which materials it is made of there. Shapes far away from a block of points are left out, so it stays quick."""
import numpy as np
from numba import njit, prange

ADD, CUT, PRESS = 0, 1, 2                 # melt in, take away, push the skin out (or in, with a negative amount)
CONE, EGG, SLAB, LINE = 0, 1, 2, 3
WIDE, PARTS = 26, 8                       # numbers per shape; most materials in one body


@njit(cache=True, fastmath=True, inline="always")
def _cone(x, r, h, r1, r2):
    """Distance to a cone with round ends; x runs along it from the first end, r is the distance to its axis."""
    b = (r1 - r2) / h
    if b >= 1: return np.sqrt(x * x + r * r) - r1
    if b <= -1: return np.sqrt((x - h) ** 2 + r * r) - r2
    a = np.sqrt(1 - b * b); k = -b * r + a * x
    if k < 0: return np.sqrt(x * x + r * r) - r1
    if k > a * h: return np.sqrt((x - h) ** 2 + r * r) - r2
    return a * r + b * x - r1


@njit(cache=True, fastmath=True)
def one(T, V, i, px, py, pz):
    """Distance from a point to shape number i alone."""
    kind = int(T[i, 0])
    if kind == LINE:
        best = 1e9
        for j in range(int(T[i, 22]), int(T[i, 23]) - 1):
            ax, ay, az, r1 = V[j]; bx, by, bz, r2 = V[j + 1]; dx, dy, dz = bx - ax, by - ay, bz - az; h = np.sqrt(dx * dx + dy * dy + dz * dz) + 1e-9
            qx, qy, qz = px - ax, py - ay, pz - az; x = (qx * dx + qy * dy + qz * dz) / h; rr = qx * qx + qy * qy + qz * qz - x * x; d = _cone(x, np.sqrt(rr) if rr > 0 else 0.0, h, r1, r2)
            if d < best: best = d
        return best
    qx, qy, qz = px - T[i, 3], py - T[i, 4], pz - T[i, 5]
    x = T[i, 6] * qx + T[i, 7] * qy + T[i, 8] * qz; y = T[i, 9] * qx + T[i, 10] * qy + T[i, 11] * qz; z = T[i, 12] * qx + T[i, 13] * qy + T[i, 14] * qz
    if kind == CONE:
        sy, sz = T[i, 18], T[i, 19]; u, v = y / sy, z / sz; r = np.sqrt(u * u + v * v); d = _cone(x, r, T[i, 15], T[i, 16], T[i, 17])
        if r > 1e-6: d /= np.sqrt((u / sy) ** 2 + (v / sz) ** 2) / r
        return d
    if kind == EGG:
        a = T[i, 15] if x > 0 else T[i, 16]; b = T[i, 17] if y > 0 else T[i, 18]; c = T[i, 19] if z > 0 else T[i, 20]
        u, v, w = x / a, y / b, z / c; k0 = np.sqrt(u * u + v * v + w * w); k1 = np.sqrt((u / a) ** 2 + (v / b) ** 2 + (w / c) ** 2)
        return k0 * (k0 - 1) / k1 if k1 > 1e-9 else -min(a, b, c)
    r = T[i, 18]; u, v, w = abs(x) - T[i, 15] + r, abs(y) - T[i, 16] + r, abs(z) - T[i, 17] + r
    ou, ov, ow = max(u, 0.0), max(v, 0.0), max(w, 0.0); return np.sqrt(ou * ou + ov * ov + ow * ow) + min(max(u, max(v, w)), 0.0) - r


@njit(cache=True, fastmath=True)
def _fold(T, V, part, ids, x, y, z, w, own):
    """All shapes near a point, one after the other. w receives how much of each material is there, own the shape that lies on top."""
    d = 0.25; w[:] = 0; own[0] = -1; top = 1e9
    for i in ids:
        e = one(T, V, i, x, y, z); op, k = int(T[i, 1]), T[i, 2]
        if op == ADD and e < top: top = e; own[0] = i
        if op == PRESS:
            u = e / T[i, 21]
            if u < 1:
                u = max(u, 0.0); s = 1 - u * u; d -= T[i, 24] * s * s
            continue
        if op == CUT:
            e = -e; h = max(k - abs(d - e), 0.0) / k; t = 0.5 * h if e < d else 1 - 0.5 * h; d = max(d, e) + h * h * h * k / 6
        else:
            h = max(k - abs(d - e), 0.0) / k; t = 0.5 * h if e > d else 1 - 0.5 * h; d = min(d, e) - h * h * h * k / 6
        p = part[i]
        if p >= 0 and t > 0:
            for j in range(PARTS): w[j] *= 1 - t
            w[p] += t
    return d


@njit(cache=True, fastmath=True, parallel=True)
def _lists(T, V, centres, reach):
    """For every block: which shapes can matter inside it."""
    n, m = len(centres), len(T); near = np.zeros((n, m), np.bool_)
    for b in prange(n):
        for i in range(m): near[b, i] = one(T, V, i, centres[b, 0], centres[b, 1], centres[b, 2]) < reach + T[i, 2] + T[i, 21]
    return near


@njit(cache=True, fastmath=True, parallel=True)
def _run(T, V, part, P, order, starts, near, D, M, O):
    for b in prange(len(starts) - 1):
        ids = np.nonzero(near[b])[0]; w = np.zeros(PARTS); own = np.zeros(1, np.int32)
        for s in range(starts[b], starts[b + 1]): j = order[s]; D[j] = _fold(T, V, part, ids, P[j, 0], P[j, 1], P[j, 2], w, own); M[j] = w; O[j] = own[0]


@njit(cache=True, fastmath=True, parallel=True)
def _alone(T, V, tag, P, D):
    for j in prange(len(P)):
        for i in range(len(T)):
            g = tag[i]
            if g >= 0:
                e = one(T, V, i, P[j, 0], P[j, 1], P[j, 2])
                if e < D[j, g]: D[j, g] = e


@njit(cache=True, fastmath=True, parallel=True)
def _local(T, V, G, P, own, out):
    """Every point as its own shape sees it: along the grain, and two ways across it. Bent lines are followed."""
    for n in prange(len(P)):
        i = own[n]
        if i < 0: out[n] = P[n]; continue
        if int(T[i, 0]) != LINE:
            q = P[n] - T[i, 3:6]
            for a in range(3): out[n, a] = T[i, 6 + 3 * a] * q[0] + T[i, 7 + 3 * a] * q[1] + T[i, 8 + 3 * a] * q[2]
            continue
        best, at, u = 1e9, 0, 0.0
        for j in range(int(T[i, 22]), int(T[i, 23]) - 1):
            e = V[j + 1, :3] - V[j, :3]; q = P[n] - V[j, :3]; h = e @ e + 1e-12; t = min(max((q @ e) / h, 0.0), 1.0); r = q - e * t; d = np.sqrt(r @ r) - V[j, 3] * (1 - t) - V[j + 1, 3] * t
            if d < best: best = d; at = j; u = t
        q = P[n] - V[at, :3] * (1 - u) - V[at + 1, :3] * u; y = G[at, 1:4] * (1 - u) + G[at + 1, 1:4] * u; z = G[at, 4:7] * (1 - u) + G[at + 1, 4:7] * u; out[n, 0] = G[at, 0] * (1 - u) + G[at + 1, 0] * u; out[n, 1] = q @ y; out[n, 2] = q @ z


def _grain(T, V):
    """Along each bent line: how far it is from its start, and a frame that turns with it."""
    G = np.zeros((len(V), 7))
    for t in T:
        if t[0] != LINE: continue
        a, b = int(t[22]), int(t[23]); p = V[a:b, :3]; e = np.gradient(p, axis=0); e /= np.linalg.norm(e, axis=1, keepdims=True) + 1e-12; G[a + 1:b, 0] = np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1)); y = np.cross(e[0], (0.3, 0.9, 0.31)); y /= np.linalg.norm(y)
        for i in range(a, b): x = e[i - a]; y = y - x * (x @ y); y /= np.linalg.norm(y); G[i, 1:4] = y; G[i, 4:7] = np.cross(x, y)
    return G


def turned(x=0, y=0, z=0):
    """A turn in degrees: first about x, then y, then z. The rows are the axes of the shape."""
    a, b, c = np.radians([x, y, z]); X = np.array([[1, 0, 0], [0, np.cos(a), -np.sin(a)], [0, np.sin(a), np.cos(a)]]); Y = np.array([[np.cos(b), 0, np.sin(b)], [0, 1, 0], [-np.sin(b), 0, np.cos(b)]]); Z = np.array([[np.cos(c), -np.sin(c), 0], [np.sin(c), np.cos(c), 0], [0, 0, 1]])
    return (Z @ Y @ X).T


def along(a, b, side=None):
    """The axes of something that runs from a to b; `side` is where its broad side (second axis) should point."""
    x = np.asarray(b, float) - a; x /= np.linalg.norm(x) + 1e-12; s = np.array(side if side is not None else (0, 0, 1) if abs(x[2]) < 0.9 else (0, 1, 0), float); y = s - x * (s @ x); y /= np.linalg.norm(y) + 1e-12
    return np.stack([x, y, np.cross(x, y)])


def curve(points, n=12, radii=None):
    """A smooth line through a few points, as n points (with the radii in between, if there are any)."""
    p = np.asarray(points, float); r = np.asarray(radii, float) if radii is not None else None; k = len(p); t = np.linspace(0, k - 1, n); i = np.minimum(t.astype(int), k - 2); f = (t - i)[:, None]; q = np.concatenate([[2 * p[0] - p[1]], p, [2 * p[-1] - p[-2]]]); a, b, c, d = q[i], q[i + 1], q[i + 2], q[i + 3]
    out = 0.5 * (2 * b + (c - a) * f + (2 * a - 5 * b + 4 * c - d) * f ** 2 + (3 * b - a - 3 * c + d) * f ** 3)
    return out if r is None else (out, r[i] * (1 - f[:, 0]) + r[i + 1] * f[:, 0])


def other_side(name): return name if name is None else name.replace("L ", "\0", 1).replace("R ", "L ", 1).replace("\0", "R ", 1) if name[:2] in ("L ", "R ") else name


class Field:
    def __init__(self, parts=("skin",)): self.rows, self.points, self.part, self.bone, self.parts, self.zoom = [], [], [], [], list(parts), 1.0     # zoom: every thickness that follows is multiplied by it

    def _put(self, kind, op, k, o, R, numbers, bone, part, amount=0.0, width=0.0, line=(0, 0)):
        z = self.zoom; row = np.zeros(WIDE); row[:3] = kind, op, max(k * z, 1e-5); row[3:6] = o; row[6:15] = np.asarray(R).reshape(-1); row[15:15 + len(numbers)] = numbers; row[21] = width * z; row[22:24] = line; row[24] = amount * z
        self.rows.append(row); self.part.append(-1 if part is None else self.parts.index(part)); self.bone.append(bone); self.frozen = None

    def _both(self, both, make):
        make(1.0)
        if both: make(-1.0)

    def cone(self, a, b, ra, rb, k=0.03, flat=(1, 1), side=None, op=ADD, bone=None, part=None, both=False, amount=0.0, width=0.0):
        """A limb from a to b. flat: how wide it is along `side` and across it."""
        def make(s):
            m = np.array([s, 1, 1]); p, q = np.asarray(a, float) * m, np.asarray(b, float) * m; sd = None if side is None else np.asarray(side, float) * m
            self._put(CONE, op, k, p, along(p, q, sd), [np.linalg.norm(q - p), ra * self.zoom, rb * self.zoom, flat[0], flat[1]], bone if s > 0 else other_side(bone), part, amount, width)
        self._both(both, make); return self

    def egg(self, c, r, k=0.03, turn=None, op=ADD, bone=None, part=None, both=False, amount=0.0, width=0.0):
        """An egg. r: one number, three, or six (+x, -x, +y, -y, +z, -z). turn: its axes as rows, or three angles in degrees."""
        r = np.broadcast_to(np.asarray(r, float), (3,)) if np.size(r) != 6 else np.asarray(r, float); r6 = (np.repeat(r, 2) if len(r) == 3 else r) * self.zoom; R = np.eye(3) if turn is None else turned(*turn) if np.ndim(turn) == 1 else np.asarray(turn, float)
        def make(s):
            if s > 0: self._put(EGG, op, k, c, R, r6, bone, part, amount, width)
            else: M = np.diag([-1.0, 1, 1]); self._put(EGG, op, k, M @ np.asarray(c, float), M @ R @ M, r6[[1, 0, 2, 3, 4, 5]], other_side(bone), part, amount, width)
        self._both(both, make); return self

    def slab(self, c, half, round=0.01, k=0.02, turn=None, op=ADD, bone=None, part=None, both=False, amount=0.0, width=0.0):
        R = np.eye(3) if turn is None else turned(*turn) if np.ndim(turn) == 1 else np.asarray(turn, float)
        def make(s):
            M = np.diag([s, 1.0, 1.0]); self._put(SLAB, op, k, M @ np.asarray(c, float), M @ R @ M, np.array([*half, round]) * self.zoom, bone if s > 0 else other_side(bone), part, amount, width)
        self._both(both, make); return self

    def line(self, points, radii, k=0.02, op=ADD, bone=None, part=None, both=False, amount=0.0, width=0.0):
        """A tube through many points: horns, tails, veins; or, as PRESS, a stroke with a finger: `width` wide, `amount` out of the skin."""
        p = np.asarray(points, float); r = np.broadcast_to(np.asarray(radii, float), (len(p),)) * self.zoom
        def make(s):
            at = sum(len(x) for x in self.points); self.points.append(np.column_stack([p * [s, 1, 1], r])); self._put(LINE, op, k, (0, 0, 0), np.eye(3), [], bone if s > 0 else other_side(bone), part, amount, width, (at, at + len(p)))
        self._both(both, make); return self

    def stroke(self, points, width, amount, both=False, radius=0.0): return self.line(points, radius, op=PRESS, width=width, amount=amount, both=both)

    def freeze(self):
        if self.frozen is None: self.frozen = np.array(self.rows), (np.concatenate(self.points) if self.points else np.zeros((1, 4))), np.array(self.part, np.int64)
        return self.frozen

    def box(self, pad=0.02):
        """The space the body takes up."""
        T, V, _ = self.freeze(); lo, hi = np.full(3, 1e9), np.full(3, -1e9)
        for t in T:
            if t[1] != ADD: continue
            if t[0] == LINE: v = V[int(t[22]):int(t[23])]; a, b = (v[:, :3] - v[:, 3:]).min(0), (v[:, :3] + v[:, 3:]).max(0)
            else:
                R = t[6:15].reshape(3, 3); r = max(t[16], t[17]) * max(t[18], t[19], 1) if t[0] == CONE else 0; ends = np.array([[0, 0, 0], [t[15], 0, 0]]) if t[0] == CONE else np.array([[x, y, z] for x in ((-t[16], t[15]) if t[0] == EGG else (-t[15], t[15])) for y in ((-t[18], t[17]) if t[0] == EGG else (-t[16], t[16])) for z in ((-t[20], t[19]) if t[0] == EGG else (-t[17], t[17]))])
                e = ends @ R + t[3:6]; a, b = e.min(0) - r, e.max(0) + r
            lo, hi = np.minimum(lo, a), np.maximum(hi, b)
        return lo - pad, hi + pad

    def meet(self, starts, way, far=0.7, step=0.003, leave=False):
        """The first places where rays from outside touch the skin, or with `leave` where rays from inside come out of it (the far end where they miss)."""
        p = np.atleast_2d(np.asarray(starts, float)); w = np.broadcast_to(np.asarray(way, float), p.shape); w = w / np.linalg.norm(w, axis=1, keepdims=True); t = np.arange(0, far, step); d = self((p[:, None] + w[:, None] * t[None, :, None]).reshape(-1, 3))[0].reshape(len(p), -1) * (-1 if leave else 1); i = np.where((d < 0).any(1), (d < 0).argmax(1), len(t) - 1); e = np.take_along_axis(d, i[:, None], 1)[:, 0]; return p + w * (t[i] + np.minimum(e, 0))[:, None]

    def round(self, height, turns, gap=0.0, axis=(0, 0), far=0.5):
        """A line that runs round the body: at each angle (degrees, 0 in front) the place on the skin at that height, plus a gap."""
        t = np.radians(np.asarray(turns, float)); out = np.stack([np.sin(t), 0 * t, np.cos(t)], 1); mid = np.stack([0 * t + axis[0], np.broadcast_to(np.asarray(height, float), t.shape), 0 * t + axis[1]], 1); return self.meet(mid, out, far, leave=True) + out * gap

    def sampler(self, points, block=0.05, reach=0.03): return Sampler(self, points, block, reach)

    def __call__(self, points): return self.sampler(points)(points)

    def local(self, points, own):
        """Each point seen from the shape it belongs to: x along it, y and z across."""
        T, V, _ = self.freeze(); out = np.empty((len(points), 3)); _local(T, V, _grain(T, V), np.ascontiguousarray(points, np.float64), np.ascontiguousarray(own, np.int32), out); return out

    def nearest(self, points, names):
        """How far each point is from the shapes of each bone: one column per name."""
        T, V, _ = self.freeze(); keep = T[:, 1] == ADD; tag = np.array([names.index(b) if b in names and k else -1 for b, k in zip(self.bone, keep)], np.int64); D = np.full((len(points), len(names)), 9.0); _alone(T, V, tag, np.ascontiguousarray(points, np.float64), D); return D


class Sampler:
    """Knows for a cloud of points which shapes are near, and can be asked again and again for points that lie within `reach` of them."""
    def __init__(self, field, points, block, reach):
        self.T, self.V, self.part = field.freeze(); key = np.floor(np.asarray(points) / block).astype(np.int64); base = key.min(0); key -= base; size = key.max(0) + 1; flat = (key[:, 0] * size[1] + key[:, 1]) * size[2] + key[:, 2]
        self.order = np.argsort(flat, kind="stable"); f = flat[self.order]; at = np.flatnonzero(np.r_[True, f[1:] != f[:-1]]); self.starts = np.r_[at, len(f)]; cells = f[at]; c = np.stack([cells // size[2] // size[1], cells // size[2] % size[1], cells % size[2]], 1)
        self.near = _lists(self.T, self.V, (c + base + 0.5) * block, block * 0.87 + reach)

    def __call__(self, points):
        """Distance to the skin, how much of each material, and which shape lies on top (-1: none near)."""
        P = np.ascontiguousarray(points, np.float64); D, M, O = np.empty(len(P)), np.empty((len(P), PARTS)), np.empty(len(P), np.int32); _run(self.T, self.V, self.part, P, self.order, self.starts, self.near, D, M, O); return D, M, O
