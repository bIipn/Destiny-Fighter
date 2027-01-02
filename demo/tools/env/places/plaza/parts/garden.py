"""The side of the trees: laurels cut into round boxes, iron benches under them, a balloon seller's bunch."""

from atlas import LIT
from parts.plants import Leaves, grow
from parts.tools import *


def superbox(d, half, k=3.2):
    """Where a ray in the direction d leaves a box with very round corners."""
    return d / (np.sum(np.abs(d / half) ** k, -1, keepdims=True) ** (1 / k))


def laurel():
    """Three metres high and clipped twice a year: a whitewashed trunk, a dark heart, and a skin of leaves with young shoots on top."""
    m, L = Model("laurel"), Leaves(5)
    rng = np.random.default_rng(6)
    half, mid = np.array([1.42, 1.18, 1.42]), np.array([0.0, 3.35, 0.0])
    y = np.array([0.0, 0.10, 0.45, 1.0, 1.55, 2.2, 2.6])
    r = np.array([0.24, 0.19, 0.150, 0.135, 0.14, 0.17, 0.20])
    p = np.stack([0.04 * np.sin(y * 1.7), y, 0.05 * np.sin(y * 1.3 + 1)], -1)
    m.add("pl_white", tube(p[:5], r[:5], 11))
    m.add("pl_reed", tube(p[4:], r[4:] * 0.98, 9), *[tube(curve([(0.02, 1.9, 0), (0.35 * np.cos(a), 2.3, 0.35 * np.sin(a)), (0.8 * np.cos(a), 2.9, 0.8 * np.sin(a))], 0.2, 2), 0.06, 6) for a in (0.3, 1.9, 3.3, 5.0)])
    m.add("pl_cut", *[box(0.62, 0.20, 0.16, 0.03, 1).at(0, 0.09, 0.66).turned("y", a) for a in range(0, 360, 45)])  # a ring of kerb stones
    props(m, "soil", disc(0.64, 12).turned("x", -90).at(0, 0.10, 0))
    u, v = np.meshgrid(np.linspace(0, 2 * np.pi, 15), np.linspace(-np.pi / 2, np.pi / 2, 8))
    d = np.stack([np.cos(u) * np.cos(v), np.sin(v), np.sin(u) * np.cos(v)], -1)
    heart = superbox(d.reshape(-1, 3), half * 0.90)
    m.add("pl_green", oriented(heart + mid, unit(d.reshape(-1, 3)), quads(8, 15)))
    finish(m, {"pl_white": 4.0, "pl_reed": 0.8, "pl_cut": 2.0, "pl_green": 1.0}, rays=20, reach=1.2, dust=weather(0.5, 0.5))
    m.mesh.verts["color"][m.mesh.verts["pos"][:, 1] > 2.1, 0] = 40  # it is dark in there
    n = 250
    for i in range(n):
        h = 1 - 2 * (i + 0.5) / n
        a = i * 2.39996
        d = np.array([np.sqrt(1 - h * h) * np.cos(a), h, np.sqrt(1 - h * h) * np.sin(a)])
        at = superbox(d, half)
        out = unit(np.sign(at) * np.abs(at / half) ** 2.2 / half + rng.normal(0, 0.20, 3))
        L.card(("laurel_a", "hedge", "laurel_c", "hedge")[i % 4], mid + at * rng.uniform(0.93, 1.02), out, rng.uniform(0.62, 0.84), np.clip(0.55 + 0.45 * (at[1] / half[1] * 0.5 + 0.5) + rng.normal(0, 0.06), 0.3, 1), swing=0.10)
    lights = Sheet("lights")
    u0, v0, u1, v1 = LIT["bulb"]
    dot = lathe([(0.0, -0.032), (0.026, 0.0), (0.0, 0.032)], 5)
    for i in range(34):  # a string of small bulbs wound round it
        a = i * 0.62
        d = unit(np.array([np.cos(a), lerp(-0.55, 0.75, i / 33), np.sin(a)]))
        lights.add("pl_lit", dot.p + mid + superbox(d, half) * 1.045, dot.n, ((u0 + u1) / 2, (v0 + v1) / 2), (1, 1, 1), dot.t)
    L.into(lights)
    joined(m, lights).save(PLAZA)


def bench():
    """Cast iron sides with curls, painted green more often than anybody can remember, slats of wood."""
    m = Model("bench")
    side = []
    for x in (-0.78, 0.78):
        side.append(tube(curve([(x, 0.0, 0.26), (x, 0.22, 0.20), (x, 0.42, 0.24), (x, 0.62, 0.28), (x, 0.66, 0.20), (x, 0.63, 0.02), (x, 0.60, -0.16)], 0.08, 3), 0.018, 6))
        side.append(tube(curve([(x, 0.0, -0.30), (x, 0.20, -0.20), (x, 0.42, -0.18), (x, 0.70, -0.25), (x, 0.90, -0.34)], 0.1, 3), 0.020, 6))
        side.append(tube(curve([(x, 0.42, 0.24), (x, 0.40, 0.0), (x, 0.42, -0.18)], 0.1, 3), 0.017, 6))
        a = np.linspace(0, 2.3 * np.pi, 15)
        side.append(tube(np.stack([0 * a + x, 0.20 + (0.085 - 0.022 * a / np.pi) * np.sin(a), 0.01 + (0.085 - 0.022 * a / np.pi) * np.cos(a)], -1), 0.009, 5))
    props(m, "green", *side)
    slats = [box(1.66, 0.026, 0.066, 0.006).turned("x", t).at(0, y, z) for y, z, t in ((0.445, 0.20, 4), (0.437, 0.11, 2), (0.435, 0.02, 0), (0.438, -0.07, -2))]
    slats += [box(1.66, 0.026, 0.070, 0.006).turned("x", t).at(0, y, z) for y, z, t in ((0.56, -0.19, 70), (0.67, -0.22, 72), (0.78, -0.265, 74))]
    m.add("pl_green", *slats)
    finish(m, {"pl_green": 1.1}, rays=20, reach=0.5, dust=weather(0.3, 0.3)).save(PLAZA)


def balloons():
    """A bunch on strings, as it floats over the seller's hand at 1.25 m. It sways as one."""
    m, rng = Model("balloons"), np.random.default_rng(12)
    hand, done_ = np.array([0.0, 1.25, 0.0]), []
    shape_ = [(0.0, -0.205), (0.028, -0.20), (0.050, -0.165), (0.118, -0.06), (0.145, 0.03), (0.138, 0.10), (0.095, 0.165), (0.045, 0.19), (0.0, 0.195)]
    for i in range(19):
        for _ in range(60):
            at = np.array([rng.normal(0, 0.30), rng.uniform(2.35, 3.55), rng.normal(0, 0.30)])
            if all(np.linalg.norm((at - q) * (1, 0.8, 1)) > 0.27 for q in done_):
                break
        done_.append(at)
        cell = ("red", "yellow", "blue", "orange", "teal", "pink", "lilac", "cream")[i % 8]
        g = lathe(shape_, 11).scaled(*[rng.uniform(0.92, 1.1)] * 3).turned("x", rng.uniform(-14, 14)).turned("z", rng.uniform(-14, 14))
        props(m, cell, g.at(*at))
        props(m, "string", wire(at - (0, 0.20, 0), hand, 0.03, 0.0025, 3, 5))
    finish(m, {}, rays=12, reach=0.4, ground=0.2).save(PLAZA)


MODELS = {"laurel": laurel, "bench": bench, "balloons": balloons}
