"""Helpers for the models of the Twelve, on top of the lot's kit."""

import os

import numpy as np

import dfio
from kit import *
from sizes import *

HOME = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), *[".."] * 5, "assets", "env", "twelve"))


class Sheet:
    """Loose faces that bring their own shade and picture layout: canvas, people, boards, lights."""

    def __init__(self, name):
        self.name, self.parts = name, {}

    def add(self, material, p, n, uv, color=(1, 1, 1), hold=1.0, t=None):
        """p: corners (quads, 4, 3), or (points, 3) together with the triangles t. color: shade, cleanness, share of the put's tint.
        hold: 1 is nailed down, 0 sways up to 12 cm."""
        p = np.asarray(p, float)
        if t is None:
            k = np.arange(len(p))[:, None, None] * 4
            t = (k + np.array([[0, 1, 2], [0, 2, 3]])).reshape(-1, 3)
        shape = p.shape[:-1]
        fill_ = lambda a, w: np.broadcast_to(np.asarray(a, float), shape + (w,)).reshape(-1, w)
        self.parts.setdefault(material, []).append((p.reshape(-1, 3), fill_(n, 3), fill_(uv, 2), np.c_[fill_(color, 3), fill_(np.asarray(hold, float)[..., None], 1)], np.asarray(t)))

    def made(self):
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

    def save(self, folder=HOME):
        out = Model(self.name)
        out.mesh = self.made()
        return out.save(folder)


def joined(model, *sheets):
    """Loose faces put into a model that is baked already: same materials become one."""
    V, parts, base, mesh = [], {}, 0, dfio.Mesh()
    for m in [model.mesh] + [s.made() for s in sheets]:
        V.append(m.verts)
        for name, first, count in m.subs:
            parts.setdefault(name, []).append(np.asarray(m.indices[first : first + count], int) + base)
        base += len(m.verts)
    at_ = 0
    for name in parts:
        parts[name] = np.concatenate(parts[name])
        mesh.subs.append([name, at_, len(parts[name])])
        at_ += len(parts[name])
    mesh.verts, mesh.indices = np.concatenate(V), np.concatenate(list(parts.values())).astype("<u4")
    model.mesh = mesh
    return model


def finish(model, sizes, rays=32, reach=1.2, **options):
    """Bake and save. sizes: {material: metres its picture covers, or a layout of its own}."""
    layouts = {k: v if callable(v) else box_layout(v, (0.13, 0.29)) for k, v in sizes.items()}
    options.setdefault("tint", lambda p, n, material: np.zeros(len(p)))
    return model.build(layouts, rays=rays, reach=reach, **options)


def bar(a, b, w=0.012, d=None):
    """A bar with four flat sides and no ends: eight triangles."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    f = unit(b - a)
    s = unit(np.cross(f, (0, 0, 1.0) if abs(f[2]) < 0.9 else (1.0, 0, 0)))
    t, h, k = np.cross(f, s), w / 2, (d or w) / 2
    p, n = [], []
    for c0, c1, q in (((h, -k), (h, k), s), ((h, k), (-h, k), t), ((-h, k), (-h, -k), -s), ((-h, -k), (h, -k), -t)):
        e = [s * c[0] + t * c[1] for c in (c0, c1)]
        p += [a + e[0], a + e[1], b + e[1], b + e[0]]
        n += [q] * 4
    k_ = np.arange(4)[:, None, None] * 4
    return oriented(np.array(p), np.array(n), (k_ + np.array([[0, 1, 2], [0, 2, 3]])).reshape(-1, 3))


def spoiled(amount, scale, seed):
    """Smooth random numbers from -amount to amount all over the place: takes the ruler out of long lines."""
    rng = np.random.default_rng(seed)
    w, ph, d = rng.uniform(0.6, 1.7, (6, 1)) / scale, rng.uniform(0, 6.28, 6), rng.normal(0, 1, (6, 3))
    d = d / np.linalg.norm(d, axis=1, keepdims=True) * w * 2 * np.pi
    return lambda p: amount * np.sin(np.asarray(p, float) @ d.T + ph).sum(-1) / 2.6


def side(azimuth, *geos):
    """Shapes built with +Z pointing outward and the middle of the side at z = 0, moved to where that side of the ring stands."""
    return [g.at(0, 0, FLAT).turned("y", azimuth) for g in geos]


def ringed(radii, ys, azimuths, normal_out=False):
    """Points of a surface of revolution: (len(radii), len(azimuths), 3)."""
    a = np.radians(np.asarray(azimuths, float))
    r, y = np.asarray(radii, float)[:, None], np.asarray(ys, float)[:, None]
    return np.stack([r * np.sin(a), 0 * a + y, r * np.cos(a)], -1)
