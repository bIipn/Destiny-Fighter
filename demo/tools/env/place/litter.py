"""What twenty truckloads of people drop in an evening. Each function returns a finished little model lying on the ground;
scene.py spreads them over the lot and gathers them into one mesh."""

from kit import *
from place.props import P, bottle_shape, can_shape, finish, label, paint


def small(*parts, up=0.0, **k):
    m = Model("")
    m.add(P, *[g.at(0, up, 0) for g in parts])
    return finish(m, rays=24, reach=0.06, dust=k.get("dust", 0.25))


def cigarette_end(seed):
    """Stubbed out: the filter, a bent bit of white and a black end."""
    rng = np.random.default_rng(seed)
    left = rng.uniform(0.004, 0.014)
    bend = rng.uniform(-0.5, 0.5)
    x = [0, 0.021, 0.021 + left, 0.024 + left]
    p = [np.array([q, 0, bend * max(q - 0.018, 0)]) for q in x]
    return small(
        paint(tube(p[:2], 0.0040, 6), "cork"),
        paint(tube(p[1:3], [0.0041, 0.0036], 6), "tape"),
        paint(tube(p[2:], [0.0036, 0.0022], 6), "black"),
        up=0.0035,
        dust=0.12,
    )


def bottle_cap(colour, upside=False):
    """A crown cap: the skirt has twelve little pleats."""

    def pleats(p):
        k = 1 + 0.07 * (p[:, 1] < 0.002) * np.cos(np.arctan2(p[:, 2], p[:, 0]) * 12)
        return p * np.stack([k, np.ones(len(p)), k], -1)

    top = lathe([(0.0158, 0.0), (0.0142, 0.0054), (0.0, 0.0062)], 24, 60).bent(pleats)
    inside = lathe([(0.0, 0.0050), (0.0150, 0.0003)], 24, 60).inside_out().bent(pleats)
    parts = paint(top, colour), paint(inside, "alu")
    return small(*[g.turned("x", 172).at(0, 0.0062, 0) for g in parts] if upside else parts, dust=0.15)


def flat_can(art, seed):
    """Stamped on: the rims lie at the ends, the wall is folded over itself between them."""
    side, top, _ = can_shape(14, 8)
    rng = np.random.default_rng(seed)
    f = rng.uniform(0, 6.3, 4)

    def stamp(p):
        y = (p[:, 1] - 0.06) / 0.06  # -1 and 1 at the ends
        wide = 1 + 0.22 * (1 - y**4)
        crease = 0.0035 * np.sin(y * 5 + f[0]) * np.cos(p[:, 0] * 90 + f[1]) + 0.002 * np.sin(y * 13 + p[:, 0] * 60 + f[2])
        z = p[:, 2] * lerp(0.10, 0.30, np.abs(y) ** 6) + crease * (1 - y**6)
        return np.stack([p[:, 0] * wide + 0.004 * np.sin(y * 3 + f[3]), 0.06 + 0.052 * y + 0.10 * p[:, 0] * y, z], -1)

    base = lathe([(0.0, 0.004), (0.020, 0.003), (0.0245, 0.0)], 18, 40).inside_out()
    parts = [label(side, art), paint(top, "alu"), paint(base, "alu")]
    return small(*[g.bent(stamp).turned("x", 90).at(0, 0, -0.06) for g in parts], up=0.0085)


def tape_strip(seed, long=0.16, wide=0.038):
    """Torn off a hand and thrown down: a strip that curls up at one end and folds over at the other."""
    rng = np.random.default_rng(seed)
    t = np.linspace(0, 1, 13)
    turn_by = np.cumsum(rng.normal(0, 0.16, 13)) + 2.4 * smooth(0.70, 1.0, t)
    z, y = np.cumsum(np.cos(turn_by)) * long / 12, np.maximum(np.cumsum(np.sin(turn_by)) * long / 12, 0) + 0.003
    skew = rng.uniform(-0.25, 0.25)
    p = np.stack([np.stack([k * wide / 2 + skew * z, y + 0.0012 * k, z], -1) for k in (-1, 1)], 1).reshape(-1, 3)
    g = soft_normals(p, quads(13, 2), 80)
    return small(paint(g, "tape"), paint(g.inside_out().at(0, -0.0006, 0), "tape"), dust=0.30)


def paper(seed, w=0.075, h=0.14, swatch="bone"):
    """A receipt or a napkin that has been walked on."""
    rng = np.random.default_rng(seed)
    f = rng.uniform(0, 6.3, 6)
    lift = lambda a, b: 0.003 + 0.007 * np.clip(np.sin(a * 60 + f[0]) * np.cos(b * 45 + f[1]) + 0.6 * np.sin((a + b) * 90 + f[2]) + 0.35, 0, 2)
    g = grid(lambda a, b: np.stack([a + 0.06 * b, lift(a, b), b], -1), np.linspace(-w / 2, w / 2, 7), np.linspace(-h / 2, h / 2, 11), (0, 1, 0))
    return small(paint(g, swatch), dust=0.35)


def cup_lying(crushed):
    cup = lathe([(0.030, 0.0), (0.046, 0.115), (0.0485, 0.117), (0.0485, 0.121), (0.0455, 0.121), (0.029, 0.004), (0, 0.004)], 14, 35)
    base = lathe([(0.0, 0.0), (0.030, 0.0)], 14, 35).inside_out()
    dent = lambda p: np.stack([p[:, 0] * (1 + 0.25 * crushed), p[:, 1], p[:, 2] * (1 - crushed * smooth(0.0, 0.10, p[:, 1]))], -1)
    tilt = np.degrees(np.arctan2(0.0485 * (1 - crushed) - 0.030, 0.121))  # it rests on its rim and on the edge of its foot
    lay = lambda g: g.bent(dent).turned("x", 90 - tilt)
    down = lay(cup).p[:, 1].min()
    return small(*[paint(lay(g).at(0, -down, -0.06), "cup") for g in (cup, base)], dust=0.30)


def snuff_tin(colour):
    body = lathe([(0.033, 0.0), (0.0335, 0.012)], 18, 40)
    lid = lathe([(0.0335, 0.012), (0.0345, 0.0125), (0.0345, 0.022), (0.033, 0.024), (0.0, 0.0245)], 18, 40)
    return small(paint(body, colour), paint(lid, "alu"), dust=0.25)


def nut(size=0.011):
    ring = lathe([(size, 0.0), (size, size * 0.85), (size * 0.55, size * 0.85), (size * 0.55, 0.0)], 6, 20)
    return small(paint(ring, "rust"))


def broken_bottle(seed=5):
    """Shards round a bottom that is still standing. Only where nobody fights."""
    rng = np.random.default_rng(seed)
    glass = bottle_shape()[0]
    low = glass.bent(lambda p: np.stack([p[:, 0], np.minimum(p[:, 1], 0.032 + 0.020 * np.sin(np.arctan2(p[:, 0], p[:, 2]) * 3 + 1)), p[:, 2]], -1))
    parts = [paint(low, "brown_glass")]
    for i in range(14):
        a, r = rng.uniform(0, 6.3), 0.05 + 0.32 * rng.random() ** 1.5
        s = rng.uniform(0.010, 0.032)
        shard = plate(ccw(np.stack([np.cos(q := np.sort(rng.uniform(0, 6.3, 4))), np.sin(q)], -1) * s), 0.003, 0)
        parts.append(
            paint(
                shard.turned("x", -90 + rng.uniform(-22, 22)).turned("y", rng.uniform(0, 360)).at(r * np.sin(a), 0.004, r * np.cos(a)), "brown_glass"
            )
        )
    return small(*parts, dust=0.1)
