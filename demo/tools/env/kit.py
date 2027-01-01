"""A small modelling kit for the place: trucks, buildings, props.

Runs inside Blender's Python (`blender -b -P build.py`). Units are metres in the game's own axes: Y up, +Z forward, +X to the
left of something facing +Z (a pickup's driver side). Every shape knows its exact normals, so rounded edges catch the light the
way real ones do without spending many triangles.
"""

import os
import sys
import bpy
import numpy as np
from mathutils.geometry import delaunay_2d_cdt
from mathutils.bvhtree import BVHTree

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
import dfio  # noqa: E402

DEMO = os.path.normpath(os.path.join(HERE, "..", ".."))
OUT = os.path.join(DEMO, "assets", "env")

LIGHT = False  # True while the small versions for the phone are made: the same shapes with sharp edges and far fewer segments


def fewer(n, least=4):
    """How many segments a round thing gets."""
    return min(n, max(least, round(n * 0.38))) if LIGHT else n


def thinned(v, more_than=3):
    """Every second value of a list, the first and the last included."""
    v = np.asarray(v, float)
    return v[np.unique(np.round(np.linspace(0, len(v) - 1, len(v) // 2 + 1)).astype(int))] if LIGHT and len(v) > more_than else v


def unit(v):
    v = np.asarray(v, float)
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-12)


def lerp(a, b, t):
    return a + (b - a) * t


def smooth(a, b, x):
    t = np.clip((np.asarray(x, float) - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def turn(axis, deg):
    """3x3 rotation about an axis ('x', 'y', 'z' or a vector). Positive yaw takes +Z toward +X."""
    a = {"x": (1, 0, 0), "y": (0, 1, 0), "z": (0, 0, 1)}.get(axis, axis) if isinstance(axis, str) else axis
    x, y, z = unit(a)
    c, s = np.cos(np.radians(deg)), np.sin(np.radians(deg))
    k = 1 - c
    return np.array(
        [
            [c + x * x * k, x * y * k - z * s, x * z * k + y * s],
            [y * x * k + z * s, c + y * y * k, y * z * k - x * s],
            [z * x * k - y * s, z * y * k + x * s, c + z * z * k],
        ]
    )


class Geo:
    """Triangles with positions, normals and (optionally) a texture layout. Methods return a changed copy."""

    def __init__(self, p, n, t, uv=None):
        self.p = np.asarray(p, float).reshape(-1, 3)
        self.n = np.asarray(n, float).reshape(-1, 3)
        self.t = np.asarray(t, int).reshape(-1, 3)
        self.uv = None if uv is None else np.asarray(uv, float).reshape(-1, 2)

    def copy(self):
        return Geo(self.p.copy(), self.n.copy(), self.t.copy(), None if self.uv is None else self.uv.copy())

    def at(self, x=0, y=0, z=0):
        g = self.copy()
        g.p += (x, y, z)
        return g

    def turned(self, axis, deg, about=(0, 0, 0)):
        g = self.copy()
        r = turn(axis, deg)
        g.p = (g.p - about) @ r.T + about
        g.n = g.n @ r.T
        return g

    def scaled(self, x=1, y=1, z=1):
        g = self.copy()
        s = np.array([x, y, z], float)
        g.p *= s
        g.n = unit(g.n / s)
        return g if np.prod(s) > 0 else g.flipped_winding()

    def mirrored(self):
        g = self.copy()
        g.p[:, 0] *= -1
        g.n[:, 0] *= -1
        return g.flipped_winding()

    def flipped_winding(self):
        g = self.copy()
        g.t = g.t[:, ::-1].copy()
        return g

    def inside_out(self):
        g = self.flipped_winding()
        g.n = -g.n
        return g

    def bent(self, fn):
        """Move every point through fn(points) -> points and rebuild the normals."""
        g = self.copy()
        g.n = _bend_normals(self, fn)
        g.p = fn(self.p)
        return g

    def mapped(self, uv):
        g = self.copy()
        g.uv = np.asarray(uv, float)
        return g

    def mapped_flat(self, u, v):
        return self.mapped(np.tile([u, v], (len(self.p), 1)))

    def mapped_box(self, r):
        """Spread one tile of a picture over the front (XY) of a shape."""
        lo, hi = self.p.min(0), self.p.max(0)
        q = (self.p - lo) / np.maximum(hi - lo, 1e-9)
        return self.mapped(np.stack([lerp(r[0], r[2], q[:, 0]), lerp(r[3], r[1], q[:, 1])], -1))

    def uv_to(self, u0, v0, u1, v1):
        """Squeeze a 0..1 layout into a rectangle of a shared picture (v runs down the picture)."""
        g = self.copy()
        g.uv = np.stack([lerp(u0, u1, g.uv[:, 0]), lerp(v0, v1, g.uv[:, 1])], -1)
        return g

    def __add__(self, o):
        return join([self, o])


def _bend_normals(g, fn):
    e = 1e-4
    a = unit(np.cross(g.n, np.where(np.abs(g.n[:, :1]) < 0.9, [[1.0, 0, 0]], [[0, 1.0, 0]])))
    b = np.cross(g.n, a)
    da = fn(g.p + a * e) - fn(g.p - a * e)
    db = fn(g.p + b * e) - fn(g.p - b * e)
    return unit(np.cross(da, db))


def join(gs):
    gs = [g for g in gs if g is not None and len(g.t)]
    if not gs:
        return Geo(np.zeros((0, 3)), np.zeros((0, 3)), np.zeros((0, 3), int))
    base = np.cumsum([0] + [len(g.p) for g in gs[:-1]])
    uv = None if any(g.uv is None for g in gs) else np.concatenate([g.uv for g in gs])
    return Geo(np.concatenate([g.p for g in gs]), np.concatenate([g.n for g in gs]), np.concatenate([g.t + b for g, b in zip(gs, base)]), uv)


def oriented(p, n, t, uv=None):
    """Turn each triangle so that it faces the way its normals point, and drop empty ones."""
    p, n, t = np.asarray(p, float).reshape(-1, 3), np.asarray(n, float).reshape(-1, 3), np.asarray(t, int).reshape(-1, 3)
    f = np.cross(p[t[:, 1]] - p[t[:, 0]], p[t[:, 2]] - p[t[:, 0]])
    keep = np.linalg.norm(f, axis=1) > 1e-12
    t, f = t[keep], f[keep]
    back = np.sum(f * (n[t[:, 0]] + n[t[:, 1]] + n[t[:, 2]]), 1) < 0
    t = t.copy()
    t[back] = t[back][:, ::-1]
    return Geo(p, n, t, uv)


def quads(rows, cols, wrap_r=False, wrap_c=False, first=0):
    """Triangles for a rows x cols grid of points."""
    r = np.arange(rows if wrap_r else rows - 1)
    c = np.arange(cols if wrap_c else cols - 1)
    R, C = np.meshgrid(r, c, indexing="ij")
    R1, C1 = (R + 1) % rows, (C + 1) % cols
    a, b, d, e = R * cols + C, R * cols + C1, R1 * cols + C, R1 * cols + C1
    return np.concatenate([np.stack([a, b, e], -1).reshape(-1, 3), np.stack([a, e, d], -1).reshape(-1, 3)]) + first


# ---------------------------------------------------------------- boxes and plates
def box(w, h, d, r=0.004, seg=0):
    """Box with bevelled edges, centred on the origin. seg 0: one bevel shaded round (44 triangles). seg 1 and up: truly round edges."""
    half = np.array([w, h, d]) / 2.0
    r = 0 if LIGHT else min(r, 0.49 * min(w, h, d))
    P, N, T = [], [], []
    if r <= 0:
        for ax in range(3):
            u, v = (ax + 1) % 3, (ax + 2) % 3
            for s in (1, -1):
                k = len(P)
                for su, sv in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                    q = np.zeros(3)
                    q[ax], q[u], q[v] = s * half[ax], su * half[u], sv * half[v]
                    m = np.zeros(3)
                    m[ax] = s
                    P.append(q)
                    N.append(m)
                T += [(k, k + 1, k + 2), (k, k + 2, k + 3)]
        return oriented(P, N, T)
    if seg == 0:
        ix = {}
        for ax in range(3):
            u, v = (ax + 1) % 3, (ax + 2) % 3
            for s in (1, -1):
                for su in (1, -1):
                    for sv in (1, -1):
                        q = np.zeros(3)
                        q[ax], q[u], q[v] = s * half[ax], su * (half[u] - r), sv * (half[v] - r)
                        m = np.zeros(3)
                        m[ax] = s
                        sg = [0, 0, 0]
                        sg[ax], sg[u], sg[v] = s, su, sv
                        ix[(ax, tuple(sg))] = len(P)
                        P.append(q)
                        N.append(m)
                a = [ix[(ax, tuple(s if i == ax else (su if i == u else sv) for i in range(3)))] for su, sv in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
                T += [(a[0], a[1], a[2]), (a[0], a[2], a[3])]
        for ax in range(3):  # the strip between two faces, then the corners
            u, v = (ax + 1) % 3, (ax + 2) % 3
            for su in (1, -1):
                for sv in (1, -1):
                    c = []
                    for s in (1, -1):
                        sg = [0, 0, 0]
                        sg[ax], sg[u], sg[v] = s, su, sv
                        c += [ix[(u, tuple(sg))], ix[(v, tuple(sg))]]
                    T += [(c[0], c[1], c[3]), (c[0], c[3], c[2])]
        for sx in (1, -1):
            for sy in (1, -1):
                for sz in (1, -1):
                    T.append([ix[(ax, (sx, sy, sz))] for ax in range(3)])
        return oriented(P, N, T)
    ang = np.radians(np.linspace(0, 45, seg + 1))
    a = np.concatenate([-ang[::-1], ang])
    side = np.concatenate([-np.ones(seg + 1), np.ones(seg + 1)])
    k = len(a)
    gs = []
    for ax in range(3):
        u, v = (ax + 1) % 3, (ax + 2) % 3
        for s in (1, -1):
            A, B = np.meshgrid(a, a, indexing="ij")
            SA, SB = np.meshgrid(side, side, indexing="ij")
            n = np.zeros((k, k, 3))
            n[..., ax] = s
            n[..., u] = np.tan(A)
            n[..., v] = np.tan(B)
            n = unit(n)
            c = np.zeros((k, k, 3))
            c[..., ax] = s * (half[ax] - r)
            c[..., u] = SA * (half[u] - r)
            c[..., v] = SB * (half[v] - r)
            gs.append(oriented(c + n * r, n, quads(k, k)))
    return join(gs)


def area2(poly):
    x, y = np.asarray(poly, float).T
    return 0.5 * np.sum(x * np.roll(y, -1) - np.roll(x, -1) * y)


def ccw(poly):
    poly = np.asarray(poly, float)
    return poly if area2(poly) > 0 else poly[::-1]


def offset(poly, d):
    """Grow (d > 0) or shrink a counter-clockwise outline. d can be one number or one per edge (edge i runs from point i to i+1)."""
    p = np.asarray(poly, float)
    e = np.roll(p, -1, 0) - p
    L = np.linalg.norm(e, axis=1, keepdims=True)
    e = e / np.maximum(L, 1e-12)
    n = np.stack([e[:, 1], -e[:, 0]], -1)
    d = np.broadcast_to(np.asarray(d, float), (len(p),))
    n0, d0 = np.roll(n, 1, 0), np.roll(d, 1)
    cr = n0[:, 0] * n[:, 1] - n0[:, 1] * n[:, 0]
    out = np.zeros_like(p)
    par = np.abs(cr) < 0.02
    k = np.where(par, 1, cr)  # nearly straight corners just slide along the average normal
    out[:, 0] = (d0 * n[:, 1] - d * n0[:, 1]) / k
    out[:, 1] = (d * n0[:, 0] - d0 * n[:, 0]) / k
    m = unit(n0 + n)
    out[par] = (m * ((d0 + d) / 2)[:, None])[par]
    ln = np.linalg.norm(out, axis=1, keepdims=True)
    lim = 3 * np.maximum(np.maximum(np.abs(d0), np.abs(d))[:, None], 1e-9)
    return p + out * np.minimum(1, lim / np.maximum(ln, 1e-12))


def rounded(pts, seg=4):
    """Outline from corner points (x, y) or (x, y, radius): each corner with a radius becomes an arc. Always returned counter-clockwise."""
    p = [(q[0], q[1], q[2] if len(q) > 2 else 0) for q in pts]
    out = []
    for i in range(len(p)):
        a, b, c = np.array(p[i - 1][:2], float), np.array(p[i][:2], float), np.array(p[(i + 1) % len(p)][:2], float)
        r = p[i][2]
        if r <= 0 or (LIGHT and r < 0.03):
            out.append(b)
            continue
        u, v = unit(a - b), unit(c - b)
        th = np.arccos(np.clip(np.dot(u, v), -1, 1))
        if th > 3.1:
            out.append(b)
            continue
        t = min(r / np.tan(th / 2), 0.49 * np.linalg.norm(a - b), 0.49 * np.linalg.norm(c - b))
        rr = t * np.tan(th / 2)
        o = b + unit(u + v) * rr / np.sin(th / 2)
        s, e = b + u * t - o, b + v * t - o
        a0, a1 = np.arctan2(s[1], s[0]), np.arctan2(e[1], e[0])
        da = (a1 - a0 + np.pi) % (2 * np.pi) - np.pi
        n = max(1, int(np.ceil((1 if LIGHT else seg) * abs(da) / (np.pi / 2))))
        for k in range(n + 1):
            w = a0 + da * k / n
            out.append(o + rr * np.array([np.cos(w), np.sin(w)]))
    out = np.array(out)
    keep = np.linalg.norm(out - np.roll(out, 1, 0), axis=1) > 1e-6
    return ccw(out[keep])


def rect(w, h, r=0.0, seg=4, x=0, y=0):
    a, b = w / 2, h / 2
    return rounded([(x - a, y - b, r), (x + a, y - b, r), (x + a, y + b, r), (x - a, y + b, r)], seg)


def circle(r, n=24, x=0, y=0):
    n = fewer(n, 6)
    a = np.arange(n) * 2 * np.pi / n
    return np.stack([x + r * np.cos(a), y + r * np.sin(a)], -1)


def inside(pts, poly):
    x, y = np.asarray(pts, float).T
    a = np.asarray(poly, float)
    b = np.roll(a, -1, 0)
    r = np.zeros(len(x), bool)
    for (x0, y0), (x1, y1) in zip(a, b):
        if y0 == y1:
            continue
        r ^= ((y0 > y) != (y1 > y)) & (x < (x1 - x0) * (y - y0) / (y1 - y0) + x0)
    return r


def edge_distance(pts, poly):
    p = np.asarray(pts, float)[:, None]
    a = np.asarray(poly, float)[None]
    b = np.roll(a, -1, 1)
    e = b - a
    t = np.clip(np.sum((p - a) * e, -1) / np.maximum(np.sum(e * e, -1), 1e-12), 0, 1)
    return np.sqrt(np.min(np.sum((p - a - e * t[..., None]) ** 2, -1), 1))


def fill(outline, holes=(), extra=None):
    """Triangles filling an outline (with holes), using extra inner points. Returns (points, triangles)."""
    loops = [np.asarray(outline, float)] + [np.asarray(h, float) for h in holes]
    pts = np.concatenate(loops)
    edges, k = [], 0
    for l in loops:
        edges += [(k + i, k + (i + 1) % len(l)) for i in range(len(l))]
        k += len(l)
    if extra is not None and len(extra):
        pts = np.concatenate([pts, extra])
    v, _, f, _, _, _ = delaunay_2d_cdt([tuple(q) for q in pts.tolist()], edges, [], 0, 1e-7)
    v = np.array([(q[0], q[1]) for q in v])
    f = np.array([t for t in f if len(t) == 3], int).reshape(-1, 3)
    c = v[f].mean(1)
    ok = inside(c, loops[0])
    for h in loops[1:]:
        ok &= ~inside(c, h)
    return v, f[ok]


def wall_normals(poly, soft=38):
    """For each edge of an outline: the normal at its start and its end, shared across gentle corners."""
    p = np.asarray(poly, float)
    e = unit(np.roll(p, -1, 0) - p)
    n = np.stack([e[:, 1], -e[:, 0]], -1)
    prev, nxt = np.roll(n, 1, 0), np.roll(n, -1, 0)
    lim = np.cos(np.radians(soft))
    a = np.where(np.sum(n * prev, 1, keepdims=True) > lim, unit(n + prev), n)
    b = np.where(np.sum(n * nxt, 1, keepdims=True) > lim, unit(n + nxt), n)
    return a, b


def plate(outline, h, r=0.003, holes=(), back=True, soft=38, both=True, extra=None):
    """Outline in the XY plane given thickness h along Z (centred), with bevelled rims. Good for brackets, letters, boards, panels.
    extra: points inside the faces, for plates that will be bent."""
    o = ccw(outline)
    r = 0 if LIGHT else min(r, h * 0.45)
    hs = [ccw(q) for q in holes if not LIGHT or abs(area2(q)) > 0.003]
    gs = []

    def cap(z, nz, inset):
        v, f = fill(offset(o, -inset), [offset(q, inset) for q in hs], extra)
        gs.append(oriented(np.c_[v, np.full(len(v), z)], np.tile([0, 0, nz], (len(v), 1)), f))

    cap(h / 2, 1.0, r)
    if back:
        cap(-h / 2, -1.0, r if both else 0)
    for poly, sgn in [(o, 1)] + [(q, -1) for q in hs]:
        q = np.roll(poly, -1, 0)
        na, nb = wall_normals(poly, soft)
        na, nb = na * sgn, nb * sgn
        m = len(poly)
        c = offset(poly, -r * sgn)
        cq = np.roll(c, -1, 0)
        z1, z0 = h / 2 - r, (-h / 2 + r if both else -h / 2)
        up, dn = np.tile([0, 0, 1.0], (m, 1)), np.tile([0, 0, -1.0], (m, 1))
        P = [
            np.c_[c, np.full(m, h / 2)],
            np.c_[cq, np.full(m, h / 2)],
            np.c_[poly, np.full(m, z1)],
            np.c_[q, np.full(m, z1)],
            np.c_[poly, np.full(m, z0)],
            np.c_[q, np.full(m, z0)],
        ]
        N = [up, up, np.c_[na, np.zeros(m)], np.c_[nb, np.zeros(m)], np.c_[na, np.zeros(m)], np.c_[nb, np.zeros(m)]]
        strips = [(0, 1, 3, 2), (2, 3, 5, 4)]
        if LIGHT:
            strips = strips[1:]
        elif both and back:
            P += [np.c_[c, np.full(m, -h / 2)], np.c_[cq, np.full(m, -h / 2)]]
            N += [dn, dn]
            strips.append((4, 5, 7, 6))
        i = np.arange(m)
        T = []
        for a, b, d, e in strips:
            T += [np.stack([a * m + i, b * m + i, d * m + i], -1), np.stack([a * m + i, d * m + i, e * m + i], -1)]
        gs.append(oriented(np.concatenate(P), np.concatenate(N), np.concatenate(T)))
    return join(gs)


def card(w, h, uv=(0, 0, 1, 1), nx=1, ny=1):
    """Flat picture facing +Z, for signs, plates, stickers and leaves."""
    x = np.linspace(-w / 2, w / 2, nx + 1)
    y = np.linspace(h / 2, -h / 2, ny + 1)
    Y, X = np.meshgrid(y, x, indexing="ij")
    p = np.stack([X, Y, np.zeros_like(X)], -1).reshape(-1, 3)
    U, V = np.meshgrid(np.linspace(uv[1], uv[3], ny + 1), np.linspace(uv[0], uv[2], nx + 1), indexing="ij")
    return oriented(p, np.tile([0, 0, 1.0], (len(p), 1)), quads(ny + 1, nx + 1), np.stack([V, U], -1).reshape(-1, 2))


# ---------------------------------------------------------------- things made by moving a shape along a line
def curve(pts, r=0.05, seg=4):
    """A path through points with every inner corner rounded to radius r (r can be a list)."""
    seg = 1 if LIGHT else seg
    p = np.asarray(pts, float)
    out = [p[0]]
    rs = np.broadcast_to(np.asarray(r, float), (len(p),))
    for i in range(1, len(p) - 1):
        u, v = unit(p[i - 1] - p[i]), unit(p[i + 1] - p[i])
        th = np.arccos(np.clip(np.dot(u, v), -1, 1))
        if th > 3.05 or rs[i] <= 0:
            out.append(p[i])
            continue
        t = min(rs[i] / np.tan(th / 2), 0.49 * np.linalg.norm(p[i - 1] - p[i]), 0.49 * np.linalg.norm(p[i + 1] - p[i]))
        rr = t * np.tan(th / 2)
        o = p[i] + unit(u + v) * rr / np.sin(th / 2)
        s, e = unit(p[i] + u * t - o), unit(p[i] + v * t - o)
        w = np.arccos(np.clip(np.dot(s, e), -1, 1))
        for k in range(seg + 1):
            f = k / seg
            out.append(o + rr * (np.sin((1 - f) * w) * s + np.sin(f * w) * e) / max(np.sin(w), 1e-9))
    out.append(p[-1])
    return np.array(out)


def frames(path, closed=False, up=None):
    """Tangent, side and up along a path. With `up` given the section never rolls; without, it follows the bend smoothly."""
    p = np.asarray(path, float)
    t = np.roll(p, -1, 0) - np.roll(p, 1, 0) if closed else np.gradient(p, axis=0)
    t = unit(t)
    if up is not None:
        u = np.broadcast_to(np.asarray(up, float), t.shape)
        s = unit(np.cross(u, t))
        return t, s, np.cross(t, s)
    a = np.array([0, 1.0, 0]) if abs(t[0][1]) < 0.9 else np.array([1.0, 0, 0])
    s0 = unit(np.cross(a, t[0]))
    S = [s0]
    for i in range(1, len(p)):
        b = np.cross(t[i - 1], t[i])
        c = np.dot(t[i - 1], t[i])
        v = S[-1]
        v = v if np.linalg.norm(b) < 1e-9 else v * c + np.cross(b, v) + b * np.dot(b, v) / (1 + c)
        S.append(unit(v - t[i] * np.dot(v, t[i])))
    s = np.array(S)
    return t, s, np.cross(t, s)


def tube(path, r=0.01, n=8, closed=False, caps=True, up=None):
    """Round bar or pipe along a path. r can vary along it."""
    p = np.asarray(path, float) if closed or np.ndim(r) else thinned(path, 5)
    m = len(p)
    r = np.broadcast_to(np.asarray(r, float), (m,))
    n, caps = fewer(n, 3 if r.max() < 0.012 else 4 if r.max() < 0.03 else 6), caps and not (LIGHT and r.max() < 0.02)
    t, s, u = frames(p, closed, up)
    a = np.arange(n) * 2 * np.pi / n
    d = np.cos(a)[None, :, None] * s[:, None] + np.sin(a)[None, :, None] * u[:, None]
    P = p[:, None] + d * r[:, None, None]
    g = [oriented(P.reshape(-1, 3), d.reshape(-1, 3), quads(m, n, closed, True))]
    if caps and not closed:
        for i, sg in ((0, -1), (m - 1, 1)):
            g.append(oriented(P[i], np.tile(t[i] * sg, (n, 1)), [(0, k, k + 1) for k in range(1, n - 1)]))
    return join(g)


def sweep(section, path, up=(0, 1, 0), closed_section=True, closed_path=False, caps=True, soft=38, scale=None):
    """Move a 2D section (x = to the side, y = up) along a path. Bumpers, trim, gutters, rails."""
    p = np.asarray(path, float) if closed_path or scale is not None else thinned(path, 5)
    m = len(p)
    t, s, u = frames(p, closed_path, up)
    sec = np.asarray(section, float)
    sec = ccw(sec) if closed_section else sec
    k = len(sec)
    na, nb = wall_normals(sec, soft)
    q = np.roll(sec, -1, 0)
    edges = k if closed_section else k - 1
    if not closed_section:
        na[0] = _edge_n(sec, 0)
        nb[k - 2] = _edge_n(sec, k - 2)
    sc = np.ones(m) if scale is None else np.broadcast_to(np.asarray(scale, float), (m,))
    gs = []
    # Mitred corners: stretch the section where the path bends so parallel edges stay parallel.
    e = unit(np.diff(np.vstack([p, p[:1]]) if closed_path else p, axis=0))
    st = np.ones(m)
    for i in range(m):
        if closed_path or 0 < i < m - 1:
            st[i] = 1 / max(np.sqrt((1 + np.dot(e[i - 1], e[i % len(e)])) / 2), 0.35)
    for i in range(edges):
        a, b, n0, n1 = sec[i], q[i], na[i], nb[i]
        P = np.stack([p + s * (a[0] * sc * st)[:, None] + u * (a[1] * sc)[:, None], p + s * (b[0] * sc * st)[:, None] + u * (b[1] * sc)[:, None]], 1)
        N = np.stack([unit(s * n0[0] + u * n0[1]), unit(s * n1[0] + u * n1[1])], 1)
        gs.append(oriented(P.reshape(-1, 3), N.reshape(-1, 3), quads(m, 2, closed_path)))
    g = join(gs)
    if caps and closed_section and not closed_path:
        v, f = fill(sec)
        for i, sg in ((0, -1), (m - 1, 1)):
            g = join([g, oriented(p[i] + s[i] * (v[:, :1] * sc[i]) + u[i] * (v[:, 1:] * sc[i]), np.tile(t[i] * sg, (len(v), 1)), f)])
    return g


def _edge_n(sec, i):
    e = unit(sec[i + 1] - sec[i])
    return np.array([e[1], -e[0]])


def lathe(profile, n=32, soft=38, arc=360, uv=None):
    """Spin a profile of (radius, y) points around the Y axis. Points run bottom to top on the outside. uv: (repeats around, v0, v1)."""
    q, n = np.asarray(profile, float), fewer(n, 8)
    d = unit(np.diff(q, axis=0))
    en = np.stack([d[:, 1], -d[:, 0]], -1)
    lim = np.cos(np.radians(soft))
    full = arc >= 360
    m = n if full and uv is None else n + 1
    a = np.radians(arc) * np.arange(m) / n
    ln = np.r_[0, np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]
    ln /= ln[-1]
    gs = []
    for i in range(len(q) - 1):
        n0 = unit(en[i] + en[i - 1]) if i > 0 and np.dot(en[i], en[i - 1]) > lim else en[i]
        n1 = unit(en[i] + en[i + 1]) if i < len(q) - 2 and np.dot(en[i], en[i + 1]) > lim else en[i]
        P, N, U = [], [], []
        for (r, y), nn, v in ((q[i], n0, ln[i]), (q[i + 1], n1, ln[i + 1])):
            P.append(np.stack([r * np.sin(a), np.full(m, y), r * np.cos(a)], -1))
            N.append(np.stack([nn[0] * np.sin(a), np.full(m, nn[1]), nn[0] * np.cos(a)], -1))
            if uv:
                U.append(np.stack([uv[0] * np.arange(m) / n, np.full(m, lerp(uv[1], uv[2], v))], -1))
        gs.append(oriented(np.concatenate(P), np.concatenate(N), quads(2, m, False, full and uv is None), np.concatenate(U) if uv else None))
    return join(gs)


def rod(a, b, r=0.01, n=8):
    return tube([a, b], r, n)


def disc(r, n=24, uv=None):
    n = fewer(n, 7)
    a = np.arange(n) * 2 * np.pi / n
    p = np.stack([r * np.cos(a), r * np.sin(a), np.zeros(n)], -1)
    c = np.stack([0.5 + 0.5 * np.cos(a), 0.5 - 0.5 * np.sin(a)], -1)
    return oriented(
        p,
        np.tile([0, 0, 1.0], (n, 1)),
        [(0, k, k + 1) for k in range(1, n - 1)],
        c if uv is None else np.array(uv)[None, :2] + c * (np.array(uv[2:]) - np.array(uv[:2])),
    )


def wire(a, b, sag=0.3, r=0.006, n=4, seg=14):
    seg = fewer(seg)
    t = np.linspace(0, 1, seg + 1)
    a, b = np.asarray(a, float), np.asarray(b, float)
    p = a + (b - a) * t[:, None]
    p[:, 1] -= sag * 4 * t * (1 - t)
    return tube(p, r, n, caps=False)


# ---------------------------------------------------------------- curved sheet metal
def surf_normals(fn, a, b, out=None):
    e = 1e-3
    n = unit(np.cross(fn(a + e, b) - fn(a - e, b), fn(a, b + e) - fn(a, b - e)))
    if out is not None:
        n = np.where(np.sum(n * out, -1, keepdims=True) < 0, -n, n)
    return n


def grid(fn, us, vs, out=None, uv=False):
    """A curved surface fn(u, v) sampled on a grid. out: a direction the visible side roughly faces."""
    us, vs = thinned(us), thinned(vs)
    U, V = np.meshgrid(us, vs, indexing="ij")
    a, b = U.ravel(), V.ravel()
    uvs = np.stack([(a - a.min()) / max(np.ptp(a), 1e-9), (b - b.min()) / max(np.ptp(b), 1e-9)], -1) if uv else None
    return oriented(fn(a, b), surf_normals(fn, a, b, None if out is None else np.asarray(out, float)), quads(len(us), len(vs)), uvs)


def resample(poly, step, rows=(), cols=()):
    """Add points along an outline: at least every `step`, and wherever it crosses one of the given lines."""
    p = np.asarray(poly, float)
    q = np.roll(p, -1, 0)
    out = []
    for a, b in zip(p, q):
        n = max(1, int(np.ceil(np.linalg.norm(b - a) / step)))
        t = set(np.round(np.arange(n) / n, 6))
        for vals, k in ((cols, 0), (rows, 1)):
            if abs(b[k] - a[k]) > 1e-6:
                t |= {round(float(x), 6) for x in (np.asarray(vals, float) - a[k]) / (b[k] - a[k]) if 0.01 < x < 0.99}
        t = sorted(t)
        t = [x for i, x in enumerate(t) if i == 0 or x - t[i - 1] > 1e-4]
        out += [a + (b - a) * x for x in t]
    return np.array(out)


def hem(p, n, d, r=0.005, depth=0.02, seg=1, closed=False):
    """The rolled edge of a sheet: from points p with normals n it turns over by radius r toward d and runs `depth` inward."""
    p, n, d = (np.asarray(x, float) for x in (p, n, d))
    if LIGHT:  # only the deep ones, which hide what lies under the hood and give the window frames their thickness
        return oriented(np.concatenate([p, p - n * depth]), np.concatenate([d, d]), quads(2, len(p), False, closed)) if depth >= 0.03 else join([])
    rings, norms = [], []
    for k in range(seg + 1):
        w = np.pi / 2 * k / seg
        rings.append(p + d * r * np.sin(w) - n * r * (1 - np.cos(w)))
        norms.append(unit(n * np.cos(w) + d * np.sin(w)))
    if depth > 0:
        rings.append(rings[-1] - n * depth)
        norms.append(d)
    return oriented(np.concatenate(rings), np.concatenate(norms), quads(len(rings), len(p), False, closed))


def hem_line(p, n, side=1, r=0.005, depth=0.02):
    """hem() along an open line, turning to the left (1) or the right (-1) of the way it runs."""
    p, n = np.asarray(p, float), np.asarray(n, float)
    return hem(p, n, unit(np.cross(np.gradient(p, axis=0), n)) * side, r, depth)


def panel(outline, fn, out, holes=(), step=0.12, r=0.006, depth=0.02, seg=1, gap=0.0, rows=(), cols=(), open=None):
    """A sheet-metal panel: an outline (with holes) cut from the surface fn(a, b), its rim rolled over by radius r and turned in by `depth`.
    out: rough direction the outside faces. gap: how much to pull the outline in, so neighbours leave a real seam.
    rows, cols: extra b and a values where the surface bends quickly, so the triangles follow it.
    open: function(a, b) -> True for edges that carry on into another surface and get neither gap nor rim."""
    out = np.asarray(out, float)
    step, r = (step * 2.5, 0) if LIGHT else (step, r)
    free = lambda o: np.zeros(len(o), bool) if open is None else open(*((o + np.roll(o, -1, 0)) / 2).T)
    o = ccw(outline)
    o = resample(offset(o, np.where(free(o), 0, -gap)), step, rows, cols)
    hs = [resample(offset(ccw(h), gap), step, rows, cols) for h in holes]
    loose = free(o)
    inner, hin = offset(o, np.where(loose, 0, -r)), [offset(h, r) for h in hs]
    lo, hi = o.min(0), o.max(0)

    def lines(k, extra):
        e = np.array([x for x in extra if lo[k] < x < hi[k]])
        g = np.linspace(lo[k], hi[k], max(2, int(np.ceil((hi[k] - lo[k]) / step)) + 1))
        g = g if not len(e) else g[np.min(np.abs(g[:, None] - e[None]), 1) > step * 0.3]
        v = np.sort(np.r_[g, e])
        d = np.diff(v)
        return v, np.minimum(np.r_[d[:1], d], np.r_[d, d[-1:]])

    (av, ad), (bv, bd) = lines(0, cols), lines(1, rows)
    X, Y = np.meshgrid(av, bv, indexing="ij")
    DX, DY = np.meshgrid(ad, bd, indexing="ij")
    ex = np.stack([X.ravel(), Y.ravel()], -1)
    near = np.maximum(0.33 * np.minimum(DX, DY).ravel(), 0.003)
    ok = inside(ex, inner) & (edge_distance(ex, inner) > near)
    for h in hin:
        ok &= ~inside(ex, h) & (edge_distance(ex, h) > near)
    v, f = fill(inner, hin, ex[ok])
    gs = [oriented(fn(v[:, 0], v[:, 1]), surf_normals(fn, v[:, 0], v[:, 1], out), f)]

    for loop, start, sg in [(o, inner, 1)] + [(h, i, -1) for h, i in zip(hs, hin)]:
        na, nb = wall_normals(loop, 60)
        d2 = unit(na + np.roll(nb, 1, 0)) * sg
        n = surf_normals(fn, start[:, 0], start[:, 1], out)
        base, e = fn(start[:, 0], start[:, 1]), 1e-3
        d = fn(start[:, 0] + d2[:, 0] * e, start[:, 1] + d2[:, 1] * e) - base
        d = unit(d - n * np.sum(d * n, 1, keepdims=True))
        if loop is not o or not loose.any():
            gs.append(hem(base, n, d, r, depth, seg, closed=True))
            continue
        first = int(np.flatnonzero(loose & ~np.roll(loose, -1))[0]) + 1  # walk each run of edges that does get a rim
        run = []
        for k in range(len(o) + 1):
            i = (first + k) % len(o)
            run.append(i)
            if loose[i] or k == len(o):
                if len(run) > 1:
                    gs.append(hem(base[run], n[run], d[run], r, depth, seg))
                run = []
    return join(gs)


def lined(sheet):
    """A sheet that is seen from behind as well. The console draws both sides of everything; the phone draws only fronts, so there it needs two."""
    return join([sheet, sheet.inside_out()]) if LIGHT else sheet


# ---------------------------------------------------------------- free-form meshes from Blender
def soft_normals(p, t, angle=40):
    """Split and smooth normals for a plain mesh: edges sharper than `angle` stay sharp."""
    p, t = np.asarray(p, float), np.asarray(t, int)
    fn = np.cross(p[t[:, 1]] - p[t[:, 0]], p[t[:, 2]] - p[t[:, 0]])
    fu = unit(fn)
    lim = np.cos(np.radians(angle))
    faces = [[] for _ in range(len(p))]
    for i, tri in enumerate(t):
        for c in tri:
            faces[c].append(i)
    P, N, T, seen = [], [], np.zeros_like(t), {}
    for i, tri in enumerate(t):
        for c in range(3):
            fs = [j for j in faces[tri[c]] if np.dot(fu[i], fu[j]) > lim]
            n = unit(np.sum(fn[fs], 0))
            k = (int(tri[c]),) + tuple(np.round(n, 3))
            if k not in seen:
                seen[k] = len(P)
                P.append(p[tri[c]])
                N.append(n)
            T[i, c] = seen[k]
    return Geo(P, N, T)


def melt(g, voxel, smooth=3, tris=900):
    """Blends overlapping parts into one skin with about `tris` triangles, for gloves and other things without edges."""
    me = bpy.data.meshes.new("melt")
    me.from_pydata(g.p.tolist(), [], g.t.tolist())
    ob = bpy.data.objects.new("melt", me)
    bpy.context.collection.objects.link(ob)
    a = ob.modifiers.new("skin", "REMESH")
    a.mode, a.voxel_size = "VOXEL", voxel
    b = ob.modifiers.new("soft", "SMOOTH")
    b.factor, b.iterations = 0.5, smooth

    def result():
        ev = ob.evaluated_get(bpy.context.evaluated_depsgraph_get())
        out = ev.to_mesh()
        out.calc_loop_triangles()
        return np.array([v.co for v in out.vertices]), np.array([q.vertices for q in out.loop_triangles])

    c = ob.modifiers.new("thin", "DECIMATE")
    c.ratio = 1.0
    c.ratio = min(1.0, tris / len(result()[1]))
    p, t = result()
    bpy.data.objects.remove(ob)
    bpy.data.meshes.remove(me)
    return soft_normals(p, t, 75)


# ---------------------------------------------------------------- a finished model
CLEAR = ("glass",)  # materials light passes through: they cast no baked shade
SHARED = {}  # material -> (the material that is saved instead, how its parts move onto the shared picture): see trucks/sheet.py


class Model:
    """Parts sorted by material. bake() works out the baked shade and the dust, save() writes the .dfm."""

    def __init__(self, name):
        self.name = name
        self.parts = {}
        self.shade = None

    def add(self, material, *geos, both=False):
        """both: add the mirror image too (the other side of the truck)."""
        for g in geos:
            if g is None or not len(g.t):
                continue
            self.parts.setdefault(material, []).append(g)
            if both:
                self.parts[material].append(g.mirrored())
        return self

    def merge(self, other, x=0, y=0, z=0, yaw=0):
        for m, gs in other.parts.items():
            for g in gs:
                self.add(m, g.turned("y", yaw).at(x, y, z))
        return self

    def tris(self):
        return sum(len(g.t) for gs in self.parts.values() for g in gs)

    def build(self, layouts, rays=48, reach=1.0, ground=0.5, dust=None, gamma=1.0, tint=None, shade=None):
        """layouts: {material: function(points, normals) -> uv} for parts without their own texture layout.
        dust: function(points, normals, shade) -> 0 clean .. 1 caked. ground: how much a ray that meets the ground counts as blocked.
        shade: function(points, normals, shade) -> shade, to correct the baked result."""
        occl = [g for m, gs in self.parts.items() if not any(c in m for c in CLEAR) for g in gs]
        if rays:
            P = np.concatenate([g.p for g in occl])
            k = np.cumsum([0] + [len(g.p) for g in occl[:-1]])
            T = np.concatenate([g.t + b for g, b in zip(occl, k)])
            bvh = BVHTree.FromPolygons(P.tolist(), T.tolist())
        mesh = dfio.Mesh()
        V, I = [], []
        base = first = 0
        saved = lambda mat: SHARED[mat][0] if mat in SHARED else mat
        order = list(dict.fromkeys(saved(mat) for mat in self.parts))
        for mat, gs in sorted(self.parts.items(), key=lambda q: order.index(saved(q[0]))):
            g = join([_layout(x, layouts, mat) for x in gs])
            g = SHARED[mat][1](g) if mat in SHARED else g
            v = dfio.make_verts(g.p, g.n, g.uv)
            v, t = _weld(v, g.t)
            sh = np.ones(len(v))
            if rays and not any(c in mat for c in CLEAR):
                sh, buried = _shade(bvh, v["pos"], v["normal"], rays, reach, ground)
                sh = _spread(t, sh, buried) ** gamma
            sh = sh if shade is None else shade(v["pos"], v["normal"], sh)
            du = np.zeros(len(v)) if dust is None else np.clip(dust(v["pos"], v["normal"], sh, mat), 0, 1)
            v["color"][:, 0] = np.round(np.clip(sh, 0.03, 1) * 255)
            v["color"][:, 1] = np.round((1 - du) * 255)
            v["color"][:, 2] = 255 if tint is None else np.round(255 * np.clip(tint(v["pos"], v["normal"], mat), 0, 1))
            v["color"][:, 3] = 255
            if mesh.subs and mesh.subs[-1][0] == saved(mat):
                mesh.subs[-1][2] += t.size
            else:
                mesh.subs.append([saved(mat), first, t.size])
            V.append(v)
            I.append(t.ravel() + base)
            base += len(v)
            first += t.size
        mesh.verts = np.concatenate(V)
        mesh.indices = np.concatenate(I).astype("<u4")
        dfio.fix_tangents(mesh)
        self.mesh = mesh
        return self

    def trim(self, eyes, keep=0.01):
        """After build(): drop the triangles that none of these eyes can see, such as the backs of things that stand against others.
        Glass hides nothing. keep: triangles larger than this many square metres stay in any case, so walls keep throwing their shadows."""
        m = self.mesh
        t = m.indices.reshape(-1, 3).astype(int)
        p = m.verts["pos"].astype(float)
        clear = np.concatenate([np.full(count // 3, any(c in material for c in CLEAR)) for material, _, count in m.subs])
        cross = np.cross(p[t[:, 1]] - p[t[:, 0]], p[t[:, 2]] - p[t[:, 0]])
        area = np.linalg.norm(cross, axis=1) / 2
        normal = cross / np.maximum(2 * area, 1e-12)[:, None]
        solid = BVHTree.FromPolygons(p.tolist(), t[~clear].tolist())
        seen = clear | (area > keep)

        # Each eye looks at one of seven spots on the triangle, in a random order, until one of them sees it.
        spots = [(1, 1, 1), (18, 1, 1), (1, 18, 1), (1, 1, 18), (12, 12, 1), (1, 12, 12), (12, 1, 12)]
        spots = np.array(spots) / np.sum(spots, 1, keepdims=True)
        eyes = np.random.default_rng(3).permutation(np.asarray(eyes, float))
        which = np.arange(len(eyes)) % len(spots)
        for i in np.flatnonzero(~seen):
            spot = (spots @ p[t[i]])[which]
            ray = eyes - spot
            far = np.linalg.norm(ray, axis=1)
            ray /= far[:, None]
            slant = ray @ normal[i]
            start = spot + normal[i] * (np.sign(slant) * 0.0008)[:, None]
            for k in np.flatnonzero((slant if LIGHT else np.abs(slant)) > 0.03):  # the phone draws no backs
                if solid.ray_cast(start[k].tolist(), ray[k].tolist(), float(far[k]))[0] is None:
                    seen[i] = True
                    break

        V, I, subs, base = [], [], [], 0
        for material, first, count in m.subs:
            part = slice(first // 3, (first + count) // 3)
            used, q = np.unique(t[part][seen[part]], return_inverse=True)
            if len(used):
                subs.append([material, sum(len(k) for k in I), q.size])
                V.append(m.verts[used])
                I.append(q.ravel() + base)
                base += len(used)
        m.verts, m.indices, m.subs = np.concatenate(V), np.concatenate(I).astype("<u4"), subs
        return self

    def save(self, folder=OUT):
        os.makedirs(folder, exist_ok=True)
        path = os.path.join(folder, self.name + ".dfm")
        self.mesh.save(path + ".tmp")
        os.replace(path + ".tmp", path)
        p = self.mesh.verts["pos"]
        size = p.max(0) - p.min(0)
        print(
            "%-18s %6d triangles %6d points  %.2f x %.2f x %.2f m  %s"
            % (self.name, len(self.mesh.indices) // 3, len(p), *size, " ".join("%s:%d" % (s[0], s[2] // 3) for s in self.mesh.subs))
        )
        return path


def around(m, gaps=(0.6, 2.0, 6.0), heights=(0.35, 1.2, 2.2, 4.5), ways=24):
    """Eyes all round a finished model, at these distances from its sides: for Model.trim."""
    p = m.mesh.verts["pos"]
    lo, hi = p.min(0), p.max(0)
    c, h = (lo + hi) / 2, (hi - lo) / 2
    a = np.arange(ways) * 2 * np.pi / ways
    k = np.maximum(np.abs(np.sin(a)), np.abs(np.cos(a)))  # round the corners of a box, not of a circle
    return [
        (c[0] + np.sin(q) / w * h[0] + np.sin(q) * g, y, c[2] + np.cos(q) / w * h[2] + np.cos(q) * g)
        for q, w in zip(a, k)
        for g in gaps
        for y in heights
    ]


def gather(name, things):
    """One mesh out of many finished ones, so that they are drawn in one go. things: (model, place, yaw, up), up being the ground's normal."""
    out, sets, base = Model(name), {}, 0
    for model, place, yaw, up in things:
        y = unit(np.asarray(up, float))
        ahead = turn("y", yaw) @ np.array([0, 0, 1.0])
        x = unit(np.cross(y, ahead))
        m = np.stack([x, y, np.cross(x, y)], -1)  # its columns are where the model's own axes point
        v = model.mesh.verts.copy()
        v["pos"] = v["pos"] @ m.T + np.asarray(place, float)
        v["normal"], v["tangent"][:, :3] = v["normal"] @ m.T, v["tangent"][:, :3] @ m.T
        for material, first, count in model.mesh.subs:
            sets.setdefault(material, []).append((v, model.mesh.indices[first : first + count]))
    mesh, V, I = dfio.Mesh(), [], []
    for material, parts in sets.items():
        first = sum(len(i) for i in I)
        for v, i in parts:
            used, i = np.unique(i, return_inverse=True)
            V.append(v[used])
            I.append(i.ravel() + base)
            base += len(used)
        mesh.subs.append([material, first, sum(len(i) for i in I) - first])
    mesh.verts, mesh.indices = np.concatenate(V), np.concatenate(I).astype("<u4")
    out.mesh = mesh
    return out


def _layout(g, layouts, mat):
    if g.uv is not None:
        return g
    fn = layouts.get(mat) or layouts.get("*") or box_layout(1.0)
    return fn(g)


def by_axis(g, choose, place):
    """Split a shape by which way its triangles face, then lay each part out with place(points, axis)."""
    fn = g.n[g.t].mean(1)
    ax = choose(fn)
    key = (g.t * 8 + ax[:, None]).ravel()
    u, inv = np.unique(key, return_inverse=True)
    vi, a = u // 8, u % 8
    p, n = g.p[vi], g.n[vi]
    uv = np.zeros((len(vi), 2))
    for k in np.unique(a):
        uv[a == k] = place(p[a == k], int(k))
    return Geo(p, n, inv.reshape(-1, 3), uv)


def box_layout(size, shift=(0.0, 0.0)):
    """Texture projected straight onto each side; the picture covers `size` metres. v runs down the picture."""

    def place(p, k):
        u, v = [(p[:, 2], -p[:, 1]), (p[:, 0], p[:, 2]), (p[:, 0], -p[:, 1])][k]
        return np.stack([u / size + shift[0], v / size + shift[1]], -1)

    return lambda g: by_axis(g, lambda n: np.argmax(np.abs(n), 1), place)


def _weld(v, t):
    raw = np.round(np.concatenate([v["pos"], v["normal"], v["uv"]], 1), 5).astype("<f4") + 0.0
    _, idx, inv = np.unique(raw.view(np.dtype((np.void, raw.dtype.itemsize * raw.shape[1]))).ravel(), return_index=True, return_inverse=True)
    order = np.argsort(idx)
    rank = np.empty_like(order)
    rank[order] = np.arange(len(order))
    t = rank[inv.ravel()][t]
    ok = (t[:, 0] != t[:, 1]) & (t[:, 1] != t[:, 2]) & (t[:, 0] != t[:, 2])
    return v[idx[order]], t[ok]


def _dirs(n):
    """n directions spread over a hemisphere around +Z, denser toward the middle."""
    i = np.arange(n) + 0.5
    r = np.sqrt(i / n)
    a = np.pi * (1 + 5**0.5) * i
    return np.stack([r * np.cos(a), r * np.sin(a), np.sqrt(1 - r * r)], -1)


def _shade(bvh, p, n, rays, reach, ground):
    """How open to the sky and to the lot each point is, 0 to 1, and which points are buried inside another part."""
    d = _dirs(rays)
    key = np.round(np.concatenate([p, n], 1), 3)
    _, first, inv = np.unique(key, axis=0, return_index=True, return_inverse=True)
    P, N = p[first].astype(float), unit(n[first].astype(float))
    a = unit(np.cross(N, np.where(np.abs(N[:, :1]) < 0.9, [[1.0, 0, 0]], [[0, 1.0, 0]])))
    b = np.cross(N, a)
    out = np.ones(len(P))
    buried = np.zeros(len(P), bool)
    cast = bvh.ray_cast
    rng = np.random.default_rng(1)
    spin = rng.random(len(P)) * 2 * np.pi
    O = P + N * 0.004
    for i in range(len(P)):
        c, s = np.cos(spin[i]), np.sin(spin[i])
        x, y = d[:, 0] * c - d[:, 1] * s, d[:, 0] * s + d[:, 1] * c
        D = x[:, None] * a[i] + y[:, None] * b[i] + d[:, 2:] * N[i]
        o = O[i].tolist()
        tot = 0.0
        oy = max(o[1], 0.0)
        for q in D.tolist():
            h = cast(o, q, reach)[3]
            w = 0.0 if h is None else (1 - h / reach) ** 2
            if q[1] < -1e-4 and ground:
                g = -oy / q[1]
                w = max(w, ground * (1 - g / reach) ** 2) if g < reach else w
            tot += w
        out[i] = 1 - tot / rays
        over = cast(o, N[i].tolist(), 0.06)[1]
        buried[i] = over is not None and over.dot(N[i].tolist()) > 0  # what lies over it is seen from behind
    return out[inv.ravel()], buried[inv.ravel()]


def _spread(t, sh, buried):
    """Points under a strip or a lamp would be black, and pull a dark smear into the open metal around them: they take their neighbours' shade."""
    sh, open_ = sh.copy(), ~buried
    a, b = np.concatenate([t[:, [0, 1]], t[:, [1, 2]], t[:, [2, 0]], t[:, [1, 0]], t[:, [2, 1]], t[:, [0, 2]]]).T
    for _ in range(6):
        k = ~open_[a] & open_[b]
        if not k.any():
            break
        total, count = np.bincount(a[k], sh[b[k]], len(sh)), np.bincount(a[k], minlength=len(sh))
        new = count > 0
        sh[new] = np.maximum(sh[new], total[new] / count[new])
        open_ = open_ | new
    return sh
