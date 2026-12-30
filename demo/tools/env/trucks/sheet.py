"""Everything on a truck that is not paint, glass or a lamp shares one picture, truck_parts, so that the console draws it in one go.

The parts are modelled as if each kind of surface still had a picture of its own. pack() then moves them onto their strip of the
shared one: shifted, turned, squeezed a little, and where something is far wider than the strip, cut and folded back on itself.
"""

import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components

import kit
from trucks.atlas import PARTS, STRIPS, SWATCH_HIGH, SWATCH_STRIP, SWATCHES

# How much of a surface's own picture its strip shows across, and how much of it fits downward.
SHOWS = {
    "truck_chrome": (0.25, 1.0),
    "truck_grey": (0.125, 1.0),
    "truck_bed": (0.8333, 1.6667),
    "truck_interior": (0.1875, 1.0),
    "truck_trim": (0.25, 1.0),
}
SQUEEZE = 3.0  # up to this much narrower than life. Not for the bed, whose rust would show it


def cut(tri):
    """Splits triangles wherever their first value passes a whole number. tri: (triangles, 3 corners, values)."""
    whole = np.round(tri[..., 0])
    tri[..., 0] = np.where(np.abs(tri[..., 0] - whole) < 1e-4, whole, tri[..., 0])
    for level in range(int(np.floor(tri[..., 0].min())) + 1, int(np.ceil(tri[..., 0].max()))):
        across = (tri[..., 0].min(1) < level) & (tri[..., 0].max(1) > level)
        new = []
        for q in tri[across]:
            for side in (1, -1):
                over, ring = (q[:, 0] - level) * side, []
                for i in range(3):
                    j = (i + 1) % 3
                    if over[i] >= 0:
                        ring.append(q[i])
                    if over[i] * over[j] < 0:
                        ring.append(q[i] + (q[j] - q[i]) * over[i] / (over[i] - over[j]))
                        ring[-1][0] = level
                new += [np.stack([ring[0], ring[k], ring[k + 1]]) for k in range(1, len(ring) - 1)]
        tri = np.concatenate([tri[~across], np.array(new).reshape(-1, *tri.shape[1:])])
    return tri


def pack(kind):
    first, wide = STRIPS[kind]

    def fn(g):
        if kind == "truck_rubber":  # its picture is round the wheel one way and across the tyre the other: only turned
            x, y = g.uv[:, 1], g.uv[:, 0]
            return g.mapped(np.stack([(first + wide * x) / PARTS[0], y], -1))
        shows = SHOWS[kind]
        same = np.unique(np.round(np.concatenate([g.p, g.n, g.uv], 1), 5) + 0.0, axis=0, return_inverse=True)[1].ravel()
        i = same[g.t[:, [0, 1, 1, 2]].reshape(-1, 2)]
        island = connected_components(coo_matrix((np.ones(len(i)), i.T), shape=(len(g.p),) * 2), directed=False)[1][same]
        n = island.max() + 1
        rnd = np.random.default_rng(7)

        def reach(a):
            lo, hi = np.full(n, 9e9), np.full(n, -9e9)
            np.minimum.at(lo, island, a)
            np.maximum.at(hi, island, a)
            return lo, hi - lo

        (_, w), (_, h) = reach(g.uv[:, 0]), reach(g.uv[:, 1])
        turn = (w > shows[0]) & (h < w * 0.6)  # long things run down the strip
        uv = np.where(turn[island][:, None], g.uv[:, ::-1], g.uv)
        lo, w = reach(uv[:, 0])
        w = w / shows[0]
        scale = np.where((w > 1) & (w < SQUEEZE) & (kind != "truck_bed"), 1 / np.maximum(w, 1e-9), 1)
        spare = np.where(w < 1, rnd.random(n) * np.maximum(1 - w, 0), 0)
        uv = np.stack([(uv[:, 0] - lo[island]) / shows[0] * scale[island] + spare[island], uv[:, 1] / shows[1] + rnd.random(n)[island]], -1)
        tri = cut(np.concatenate([uv, g.p, g.n], -1)[g.t])
        k = np.floor(tri[..., 0].mean(1))[:, None]
        f = tri[..., 0] - k
        f = np.where(k % 2 == 1, 1 - f - 3e-4, f)  # a hair off, so that both sides of a fold keep their own points
        tri = tri.reshape(-1, tri.shape[-1])
        uv = np.stack([(first + wide * f.ravel()) / PARTS[0], tri[:, 1]], -1)
        return kit.Geo(tri[:, 2:5], kit.unit(tri[:, 5:8]), np.arange(len(tri)).reshape(-1, 3), uv)

    return fn


def swatch(kind):
    x = (SWATCH_STRIP[0] + SWATCH_STRIP[1] / 2) / PARTS[0]
    y = (SWATCHES.index(kind) + 0.5) * SWATCH_HIGH / PARTS[1]

    def fn(g):
        size = g.p.max(0) - g.p.min(0)
        q = (g.p - g.p.min(0)) / max(size.max(), 1e-6) - 0.5
        return g.mapped(np.stack([x + (q[:, 0] + q[:, 2] * 0.3) * 0.02, y + (q[:, 1] - q[:, 2] * 0.3) * 0.05], -1))

    return fn


kit.SHARED.update({k: ("truck_parts", pack(k)) for k in STRIPS})
kit.SHARED.update({k: ("truck_parts", swatch(k)) for k in SWATCHES})
kit.SHARED.update({k: ("truck_lamps", lambda g: g) for k in ("truck_lens", "truck_tail", "truck_marker")})
