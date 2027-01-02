"""Helpers for the models of the plaza, on top of the lot's kit."""

import os

import numpy as np

import dfio
import kit
from atlas import PROPS
from kit import *

PLAZA = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), *[".."] * 5, "assets", "env", "plaza"))


class Sheet:
    """Loose faces that bring their own shade and texture layout: paving, leaves, cut paper, confetti."""

    def __init__(self, name):
        self.name, self.parts = name, {}

    def add(self, material, p, n, uv, color=(1, 1, 0), t=None, hold=1.0):
        """p: corners (quads, 4, 3), or (points, 3) together with the triangles t. color: shade, cleanness, share of the put's tint.
        hold: 1 is nailed down, 0 flutters up to 12 cm in the wind."""
        p = np.asarray(p, float)
        if t is None:
            k = np.arange(len(p))[:, None, None] * 4
            t = (k + np.array([[0, 1, 2], [0, 2, 3]])).reshape(-1, 3)
        shape = p.shape[:-1]
        fill = lambda a, w: np.broadcast_to(np.asarray(a, float), shape + (w,)).reshape(-1, w)
        self.parts.setdefault(material, []).append((p.reshape(-1, 3), fill(n, 3), fill(uv, 2), np.c_[fill(color, 3), fill(np.asarray(hold, float)[..., None], 1)], np.asarray(t)))

    def made(self):
        """All of it as one mesh."""
        mesh, V, I, base = dfio.Mesh(), [], [], 0
        for material, parts in self.parts.items():
            first = sum(len(i) for i in I)
            for p, n, uv, color, t in parts:
                n = n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)
                cross = np.cross(p[t[:, 1]] - p[t[:, 0]], p[t[:, 2]] - p[t[:, 0]])
                t = np.where((np.sum(cross * n[t].sum(1), 1) < 0)[:, None], t[:, [0, 2, 1]], t)
                v = dfio.make_verts(p, n, uv)
                v["color"] = np.round(np.clip(color, 0, 1) * 255)
                V.append(v)
                I.append(t.ravel() + base)
                base += len(p)
            mesh.subs.append([material, first, sum(len(i) for i in I) - first])
        mesh.verts, mesh.indices = np.concatenate(V), np.concatenate(I).astype("<u4")
        dfio.fix_tangents(mesh)
        return mesh

    def save(self, folder=PLAZA):
        out = Model(self.name)
        out.mesh = self.made()
        return out.save(folder)


def joined(model, *sheets):
    """Loose faces put into a model that is baked already: same materials become one."""
    meshes = [model.mesh] + [s.made() for s in sheets]
    names, V, I, base, mesh = [], [], {}, 0, dfio.Mesh()
    for m in meshes:
        V.append(m.verts)
        for name, first, count in m.subs:
            if name not in I:
                names.append(name)
            I.setdefault(name, []).append(np.asarray(m.indices[first : first + count], int) + base)
        base += len(m.verts)
    at = 0
    for name in names:
        I[name] = np.concatenate(I[name])
        mesh.subs.append([name, at, len(I[name])])
        at += len(I[name])
    mesh.verts, mesh.indices = np.concatenate(V), np.concatenate([I[k] for k in names]).astype("<u4")
    model.mesh = mesh
    return model


# ---------------------------------------------------------------- shade on large walls
# A wall has few corners. One that lies under a corner stone or close below a ledge is black, and would pull a dark smear over metres of plaster.
_shade, _spread, _corners = kit._shade, kit._spread, []


def _shade_walls(bvh, p, n, rays, reach, ground):
    shade, buried = _shade(bvh, p, n, rays, reach, ground)
    for i in np.flatnonzero((shade < 0.5) & ~buried):  # the kit looks 6 cm deep, corner stones stand out further
        over = bvh.ray_cast((p[i] + n[i] * 0.004).tolist(), n[i].tolist(), 0.35)[1]
        buried[i] = over is not None and over.dot(n[i].tolist()) > 0
    _corners[:] = [np.asarray(p, float)]
    return shade, buried


def _spread_walls(t, shade, buried):
    shade = _spread(t, shade, buried)
    a, b = np.concatenate([t[:, [0, 1]], t[:, [1, 2]], t[:, [2, 0]], t[:, [1, 0]], t[:, [2, 1]], t[:, [0, 2]]]).T
    far = np.linalg.norm(_corners[0][a] - _corners[0][b], axis=1) > 0.5
    a, b = a[far], b[far]
    for _ in range(3):
        count = np.bincount(a, minlength=len(shade))
        mean = np.bincount(a, shade[b], len(shade)) / np.maximum(count, 1)
        shade = np.where(count > 0, np.maximum(shade, 0.84 * mean), shade)
    return shade


kit._shade, kit._spread = _shade_walls, _spread_walls

SHINES = ("pl_lit", "pl_room", "pl_fire")


def finish(model, sizes, rays=40, reach=1.5, **options):
    """Bake and save. sizes: {material: metres its picture covers, or a layout of its own}."""
    layouts = {k: v if callable(v) else box_layout(v, (0.13, 0.29)) for k, v in sizes.items()}
    options.setdefault("tint", lambda p, n, material: float(material in SHINES))  # so that scene.txt can turn the lamps down by day without darkening the house
    return model.build(layouts, rays=rays, reach=reach, **options)


def of(cell, *geos, size=0.5):
    """Shapes made of one cell of the shared picture of small things. size: metres the cell covers; it runs back and forth, so there is no seam."""
    u0, v0, u1, v1 = PROPS[cell]
    g = join(geos)
    k = np.argmax(np.abs(g.n), 1)
    u = np.choose(k, [g.p[:, 2], g.p[:, 0], g.p[:, 0]])
    v = np.choose(k, [g.p[:, 1], g.p[:, 2], g.p[:, 1]])
    back = lambda a: np.abs((a / size) % 2 - 1)
    return g.mapped(np.stack([lerp(u0, u1, back(u)), lerp(v1, v0, back(v))], -1))


def props(m, cell, *geos, size=0.5):
    """The same, added to a model."""
    m.add("pl_props", of(cell, *geos, size=size))


def bar(a, b, w=0.012, d=None):
    """A bar of iron, as light as it gets: four soft edges and no ends, eight triangles."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    f = unit(b - a)
    s = unit(np.cross(f, (0, 0, 1.0) if abs(f[2]) < 0.9 else (1.0, 0, 0)))
    t = np.cross(f, s)
    c = np.array([s * x * w / 2 + t * y * (d or w) / 2 for x, y in ((1, 1), (-1, 1), (-1, -1), (1, -1))])
    return oriented(np.vstack([a + c, b + c]), unit(np.vstack([c, c])), quads(2, 4, wrap_c=True))


def raised(w, h, out=0.02, edge=0.02):
    """The raised panel of a door or a lid, seen from the front only."""
    o, i = rect(w, h, 0, 1), rect(w - 2 * edge, h - 2 * edge, 0, 1)
    p = np.vstack([np.c_[o, np.zeros(4)], np.c_[i, np.full(4, out)]])
    n = np.vstack([unit(np.c_[np.sign(o), np.full(4, 0.7)]), unit(np.c_[np.sign(i) * 0.25, np.ones(4)])])
    return oriented(p, n, np.vstack([quads(2, 4, wrap_c=True), [[4, 5, 6], [4, 6, 7]]]))


def slats(w, h, step=0.10, deep=0.02):
    """The slanting boards of a shutter."""
    y = np.arange(step * 0.6, h - step * 0.3, step)
    q = np.array([(-w / 2, 0.026, 0), (w / 2, 0.026, 0), (w / 2, -0.030, deep), (-w / 2, -0.030, deep)])
    return oriented((q + np.c_[0 * y, y, 0 * y][:, None]).reshape(-1, 3), np.tile([0, 0.5, 0.85], (len(y) * 4, 1)), (np.arange(len(y))[:, None, None] * 4 + np.array([[0, 1, 2], [0, 2, 3]])).reshape(-1, 3))


def spoiled(amount, scale, seed):
    """Smooth random numbers from -amount to amount all over the place: takes the ruler out of long lines."""
    rng = np.random.default_rng(seed)
    w, ph, d = rng.uniform(0.6, 1.7, (6, 1)) / scale, rng.uniform(0, 6.28, 6), rng.normal(0, 1, (6, 3))
    d = d / np.linalg.norm(d, axis=1, keepdims=True) * w * 2 * np.pi
    return lambda p: amount * np.sin(np.asarray(p) @ d.T + ph).sum(-1) / 2.6


def warped(g, amount=0.01, scale=2.0, seed=1):
    """A wall that an old mason built by eye."""
    fx, fy, fz = (spoiled(amount, scale, seed * 10 + k) for k in range(3))
    return g.bent(lambda p: np.stack([p[:, 0] + fx(p), p[:, 1] + fy(p) * 0.6, p[:, 2] + fz(p)], -1))


def weather(low=0.5, lift=0.8, top=0.0, amount=1.0):
    """Dust for Model.build: caked at the foot of things, settled on ledges."""
    cloud = spoiled(0.22, 1.1, 77)

    def dust(p, n, shade, material):
        foot = np.exp(-np.maximum(p[:, 1] - top, 0) / lift) * low
        ledge = np.clip(n[:, 1], 0, 1) ** 2 * 0.28 * (p[:, 1] > 0.3)
        return np.clip((foot + ledge + (1 - shade) * 0.15) * (1 + cloud(p) * 2) * amount, 0, 0.85)

    return dust


# ---------------------------------------------------------------- masonry
def arch(w, h, n=14, x=0.0, y=0.0, rise=1.0):
    """Outline of an arched opening, foot at y. rise: 1 for a half circle, less for a flat arch."""
    t = np.linspace(0, np.pi, n)
    r = w / 2
    spring = y + h - r * rise
    return np.array([(x - r, y), (x + r, y)] + [(x + r * np.cos(a), spring + r * rise * np.sin(a)) for a in t])


def ring(w, h, band, n=18, rise=1.0):
    """The moulded frame round an arched opening, as an outline; it stands on the ground."""
    a, b = arch(w + 2 * band, h + band, n, rise=rise), arch(w, h, n, rise=rise)
    return np.concatenate([a[1:], a[:1], b[:1], b[1:][::-1]])


def lattice(x0, x1, y0, y1, step=1.1):
    """Points for the middle of large faces: the phone lights corners only."""
    x, y = np.meshgrid(np.linspace(x0, x1, max(2, int((x1 - x0) / step) + 1)), np.linspace(y0, y1, max(2, int((y1 - y0) / step) + 1)))
    return np.stack([x.ravel(), y.ravel()], -1)


CORNICE = [(-0.06, 0), (0.03, 0), (0.05, 0.05), (0.05, 0.10), (0.09, 0.12), (0.15, 0.18), (0.22, 0.21), (0.22, 0.28), (0.25, 0.30), (0.25, 0.34), (-0.06, 0.38)]
BAND_ = [(-0.05, 0), (0.05, 0), (0.07, 0.03), (0.07, 0.10), (0.04, 0.13), (-0.05, 0.14)]
FOOT = [(-0.05, 0), (0.10, 0), (0.10, 0.22), (0.05, 0.27), (-0.05, 0.28)]


def moulding(section, w, d, x=0.0, y=0.0, z=0.0, scale=1.0):
    """A moulding round a block w wide and d deep, its lower edge at y."""
    q = rect(w, d, 0.02, 1, x, z)
    return sweep(np.asarray(section) * scale, np.c_[q[:, 0], np.full(len(q), y), q[:, 1]], closed_path=True)


def ledge(section, x0, x1, y, z=0.0, scale=1.0):
    """A straight moulding on a wall that looks toward +Z."""
    return sweep(np.asarray(section) * scale, [(x1, y, z), ((x0 + x1) / 2, y, z), (x0, y, z)])


def blocks(w, h, d, course=0.34, r=0.014, seed=1, off=0.008):
    """A pier of cut stones, one or two to a course, none quite in line. Stands on y = 0."""
    rng = np.random.default_rng(seed)
    n = max(1, int(round(h / course)))
    cuts = np.linspace(0, h, n + 1) + np.r_[0, rng.uniform(-0.03, 0.03, n - 1), 0]
    out = []
    for i in range(n):
        y, k = (cuts[i] + cuts[i + 1]) / 2, cuts[i + 1] - cuts[i] - 0.006
        q = rng.uniform(-off, off, 2)
        if w > 0.9 and i % 2:
            s = rng.uniform(0.35, 0.65) * w
            out += [box(s - 0.005, k, d, r).at(-w / 2 + s / 2 + q[0], y, q[1]), box(w - s - 0.005, k, d, r).at(w / 2 - (w - s) / 2 + q[0], y, -q[1])]
        else:
            out.append(box(w + rng.uniform(-off, off), k, d + rng.uniform(-off, off), r).at(q[0], y, q[1]))
    return join(out)


def steps(width, count, rise, tread, back, seed=1, stone_=(1.1, 1.9)):
    """Stairs toward +Z, worn hollow where people walk. The top step is `back` deep and ends at z = 0 behind; y = 0 is the ground."""
    rng = np.random.default_rng(seed)
    out = []
    for i in range(count):
        x, z0 = -width / 2, 0.0
        deep = back + (count - 1 - i) * tread
        front = deep
        while x < width / 2 - 0.05:
            long = min(rng.uniform(*stone_), width / 2 - x)
            if width / 2 - x - long < 0.5:
                long = width / 2 - x
            g = box(long - 0.006, rise, min(deep, 0.9), 0.020).at(x + long / 2, rise * (i + 0.5) + rng.uniform(-0.006, 0.004), front - min(deep, 0.9) / 2 + rng.uniform(-0.008, 0.008))
            out.append(g)
            x += long
    return join(out)
