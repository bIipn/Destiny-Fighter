"""Leaves: cards with twigs on them, turned every way. They bring their own light and shade, so they go into models with `grow`."""

from atlas import LEAF
from parts.tools import *


class Leaves:
    """Cards of leaves for one model. Their normals point away from the middle of the bush: it is lit like one soft body, not like a pile of cards."""

    def __init__(self, seed=1):
        self.rng, self.p, self.n, self.uv, self.c, self.hold = np.random.default_rng(seed), [], [], [], [], []

    def card(self, kind, at, out, size, shade=1.0, up=None, swing=0.25):
        """One card in the middle of `at`, its face toward `out`."""
        out = unit(np.asarray(out, float))
        up = np.array([0, 1.0, 0]) if up is None else np.asarray(up, float)
        x = np.cross(up, out)
        x = unit(x if np.linalg.norm(x) > 1e-3 else np.array([1.0, 0, 0]))
        y = np.cross(out, x)
        w, h = (size, size) if np.isscalar(size) else size
        u0, v0, u1, v1 = LEAF[kind]
        if self.rng.random() < 0.5:
            u0, u1 = u1, u0
        q = np.array([(-1, 1), (1, 1), (1, -1), (-1, -1)]) / 2
        self.p.append(np.asarray(at, float) + x * (q[:, :1] * w) + y * (q[:, 1:] * h))
        self.n.append(unit(out + np.array([0, 0.25, 0]) + 0.35 * (x * (q[:, :1] * 2) + y * (q[:, 1:] * 2))))
        self.uv.append([(u0, v0), (u1, v0), (u1, v1), (u0, v1)])
        self.c.append(np.full(4, shade))
        self.hold.append(np.array([1 - swing] * 2 + [1 - swing * 0.6] * 2))

    def bush(self, kinds, middle, radius, count, size, flat=1.0, low=0.45):
        """A round plant: cards on its skin and a few inside. Deep down it is darker."""
        middle, radius = np.asarray(middle, float), np.broadcast_to(np.asarray(radius, float), 3)
        for i in range(count):
            y = 1 - 2 * (i + 0.5) / count
            a = i * 2.39996 + self.rng.normal(0, 0.25)
            d = np.array([np.sqrt(1 - y * y) * np.cos(a), y, np.sqrt(1 - y * y) * np.sin(a)])
            k = self.rng.uniform(0.62, 1.0)
            out = unit(d + self.rng.normal(0, 0.35, 3))
            self.card(kinds[i % len(kinds)], middle + d * radius * k, out, size * self.rng.uniform(0.8, 1.2), low + (1 - low) * np.clip(0.25 + 0.5 * k + 0.35 * y, 0, 1))

    def into(self, sheet, material="pl_leaf"):
        if self.p:
            sheet.add(material, np.array(self.p), np.array(self.n), np.array(self.uv), np.stack([np.array(self.c), np.ones_like(self.c), np.zeros_like(self.c)], -1), hold=np.array(self.hold))
        return self


def grow(model, leaves):
    """Put leaves into a model that is already baked. Save it afterwards."""
    sheet = Sheet(model.name + "_leaves")
    leaves.into(sheet)
    return joined(model, sheet)
