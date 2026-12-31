"""Things people hold, and what they leave on the ground.

In a hand the origin is where the thing touches the middle of the palm: +Z points out of the palm, +Y toward the finger tips.
"""

from kit import *
from place.atlas import piece
from place.props import P, paint


def _held(m, turn=0, x=0.0, y=0.0):
    """Nothing here touches the ground, so no dust and no shade from below. turn, x, y: how it sits in the hand. In the scenes both
    the ice and the phone are in a left hand against the head, where +X is the front of the face: that is where they must show."""
    for gs in m.parts.values():
        gs[:] = [g.turned("z", turn).at(x, y, 0) for g in gs]
    return m.build({}, rays=32, reach=0.05, ground=0)


def ice_bag(name):
    """A clear bag half full of ice, wrung shut and knotted: it hangs from its neck and bulges where the cubes push."""
    m = Model(name)
    rng = np.random.default_rng(8)
    lumps = []
    for i in range(34):  # the cubes lie against the plastic
        a, y = 2.399963 * i, lerp(-0.048, 0.022, (i + 0.5) / 34)
        wide = np.sqrt(1 - ((y + 0.012) / 0.058) ** 2) * rng.uniform(0.80, 1.0)
        q = box(*rng.uniform(0.023, 0.034, 3), 0.003).turned("x", rng.uniform(0, 90)).turned("y", rng.uniform(0, 90)).turned("z", rng.uniform(0, 90))
        lumps.append(q.at(0.058 * wide * np.cos(a), y, 0.035 + 0.019 * wide * np.sin(a)))
    skin = [
        (0, -0.058),
        (0.034, -0.050),
        (0.054, -0.028),
        (0.057, -0.004),
        (0.046, 0.016),
        (0.030, 0.032),
        (0.017, 0.050),
        (0.0085, 0.066),
        (0, 0.072),
    ]
    lumps.append(lathe(skin, 22).scaled(1, 1, 0.42).at(0, 0, 0.035))
    body = melt(join(lumps), 0.0040, 2, 1000)
    p = body.p
    body = body.mapped(np.stack([0.5 + p[:, 0] / 0.16 + (p[:, 2] - 0.035) * 1.6 * np.sign(p[:, 0]), 0.5 - p[:, 1] / 0.16], -1))
    # Above the knot the plastic opens into a ruffled tail.
    turns, rows = 30, 5
    a = np.linspace(0, 2 * np.pi, turns + 1)
    grid_p, uv = [], []
    for j in range(rows):
        t = j / (rows - 1)
        r = lerp(0.0055, 0.021, t**0.8) * (1 + 0.42 * t * np.sin(a * 7) + 0.18 * t * np.sin(a * 3 + 1))
        grid_p.append(np.stack([r * np.cos(a), 0.0725 + 0.034 * t + 0.004 * t * np.sin(a * 5 + 2), 0.035 + 0.62 * r * np.sin(a)], -1))
        uv.append(np.stack([a / 6.3, np.full(turns + 1, 0.10 * (1 - t))], -1))
    p, t = np.concatenate(grid_p), quads(rows, turns + 1)
    n = np.zeros_like(p)
    f = np.cross(p[t[:, 1]] - p[t[:, 0]], p[t[:, 2]] - p[t[:, 0]])
    for i in range(3):
        np.add.at(n, t[:, i], f)
    tail = Geo(p, unit(n), t, np.concatenate(uv))
    knot = [
        lathe([(0.004, -0.004), (0.0105, -0.002), (0.0110, 0.002), (0.004, 0.004)], 12, 80).turned("x", k).at(0, 0.0725 + 0.004 * i, 0.035)
        for i, k in enumerate((14, -18))
    ]
    flat = lambda g: g.mapped(np.stack([0.5 + g.p[:, 0] * 6, 0.05 + 0 * g.p[:, 1]], -1))
    m.add("ice_bag", body, tail, *[flat(k) for k in knot])
    return _held(m, -32, 0.036, -0.018)


def phone(name):
    """A smartphone in a scuffed case. The back lies in the palm, the screen looks out of it: toward the ear. The lower end leans to the mouth."""
    m = Model(name)
    w, h, d = 0.077, 0.158, 0.0115
    body = box(w, h, d, 0.0035, 2).at(0, 0, d / 2)
    m.add(P, paint(body, "black"))
    x0, y0, x1, y1 = piece("case_back")
    m.add(P, card(w - 0.010, h - 0.010).uv_to(x0, y0, x1, y1).turned("y", 180).at(0, 0, -0.0002))
    m.add(P, paint(plate(rect(0.026, 0.030, 0.006), 0.0016, 0.0006).turned("y", 180).at(0.018, 0.056, -0.0002), "black"))
    m.add("phone_dim", card(w - 0.009, h - 0.010).uv_to(*piece("call")).at(0, 0, d + 0.0003))
    return _held(m, 24, 0.018, -0.042)


NOTE = 0.155, 0.066


def _note(seed, back=False, curl=0.004, bend=0.0):
    """One tired banknote, long side along X, its middle at the origin. bend: how far the ends hang down."""
    rng = np.random.default_rng(seed)
    u, v = np.linspace(-0.5, 0.5, 11), np.linspace(0.5, -0.5, 5)
    k = rng.uniform(0, 6.3, 4)

    def f(a, b):
        z = 0.0011 * np.sin(a * 9 + k[0]) * np.cos(b * 5 + k[1]) + curl * np.maximum(np.abs(a + b * 0.5) - 0.55, 0) * 4 - bend * (2 * a) ** 2
        return np.stack([a * NOTE[0], b * NOTE[1], z], -1)

    A, B = np.meshgrid(u, v, indexing="ij")
    p, n = f(A.ravel(), B.ravel()), surf_normals(f, A.ravel(), B.ravel())
    x0, y0, x1, y1 = piece("note_back" if back else "note")
    g = Geo(p, n, quads(len(u), len(v)), np.stack([lerp(x0, x1, A.ravel() + 0.5), lerp(y0, y1, 0.5 - B.ravel())], -1))
    return g if g.n[:, 2].mean() > 0 else g.flipped_winding()


def bills(name):
    """A thick stack folded once and worn round, the top notes sliding off it."""
    m = Model(name)
    rng = np.random.default_rng(3)
    t = 0.0095
    side = box(NOTE[0] - 0.002, NOTE[1] - 0.001, t, 0.0016, 1).at(0, 0, t / 2)
    x0, y0, x1, y1 = piece("note_edge")
    q = side.p
    m.add(P, side.mapped(np.stack([lerp(x0, x1, np.clip(0.5 + (q[:, 0] + q[:, 1]) / 0.23, 0, 1)), lerp(y1, y0, np.clip(q[:, 2] / t, 0, 1))], -1)))
    m.add(P, _note(1, True, 0.0).turned("y", 180).at(0, 0, -0.0004))
    for i in range(5):
        a = rng.normal(0, 1.2 + 0.8 * i)
        g = (
            _note(10 + i, i == 2, 0.0012 * i)
            .turned("z", a)
            .at(rng.normal(0, 0.0015 + 0.0012 * i), rng.normal(0, 0.001 + 0.0009 * i), t + 0.0006 + 0.0005 * i)
        )
        m.add(P, g)
    return _held(m)


def bills_two(name):
    """Two notes lying in a hand, sagging over its edges, so both their sides show."""
    m = Model(name)
    for back in (False, True):
        under = (lambda g: g.inside_out().at(0, 0, -0.0002)) if back else (lambda g: g)
        m.add(P, under(_note(31, back, 0.002, 0.010)).turned("z", -9).at(0.004, -0.002, 0.0032))
        m.add(P, under(_note(32, not back, 0.003, 0.009)).turned("z", 14).at(-0.003, 0.004, 0.0046))
    return _held(m)


# ---------------------------------------------------------------- on the ground
def _shell(k, L=0.0135, W=0.0066):
    """One cracked half shell, a little boat seen from outside or from inside."""
    u, v = np.array([-1.0, -0.62, 0.0, 0.62, 1.0]), np.array([-1.0, 0.0, 1.0])
    up = -1 if k >= 6 else 1  # 6 and 7 lie on their backs
    U, V = np.meshgrid(u, v, indexing="ij")
    half = np.clip(1 - np.abs(U) ** 2.2, 0, 1) ** 0.62 * (0.8 + 0.2 * U)
    p = np.stack([V * half * W / 2, up * 0.0020 * (1 - V * V) * (1 - U * U * 0.8), U * L / 2], -1).reshape(-1, 3)
    n = unit(np.stack([V * 0.55, np.full_like(V, 1.0) * 1.0, U * 0.25], -1).reshape(-1, 3))
    uv = np.stack([(k + 0.5 + V * half * 0.5 * 44 / 64) / 8, (48 - U * 40) / 512], -1).reshape(-1, 2)
    return oriented(p, n, quads(5, 3), uv)


def seed_shells(name):
    """What an evening of sunflower seeds leaves between a careful man's boots: a neat heap and a few strays."""
    m = Model(name)
    M, R, H = "seed_shells", 0.125, 0.034
    rise = lambda r: H * np.clip(1 - (r / R) ** 1.7, 0, 1) ** 1.25
    rng = np.random.default_rng(5)
    rows, ways = 7, 20
    a = np.linspace(0, 2 * np.pi, ways + 1)[:-1]
    ring = lambda r: r * (1 + 0.10 * np.sin(a * 2 + 1) + 0.06 * np.sin(a * 5))
    p = [np.array([[0, H, 0]])]
    for j in range(1, rows + 1):
        r = R * j / rows
        p.append(np.stack([ring(r) * np.sin(a), rise(r) + rng.normal(0, 0.0012, ways) * (j < rows) - 0.002 * (j == rows), ring(r) * np.cos(a)], -1))
    p = np.concatenate(p)
    t = [(0, 1 + i, 1 + (i + 1) % ways) for i in range(ways)] + (quads(rows, ways, wrap_c=True) + 1).tolist()
    heap = soft_normals(p, t, 80)
    if heap.n[:, 1].mean() < 0:
        heap = heap.inside_out()
    m.add(M, heap.mapped(np.stack([0.5 + heap.p[:, 0] / 0.31, 0.594 + heap.p[:, 2] / 0.33], -1)))
    for i in range(200):
        far = i >= 172
        r = rng.uniform(0.14, 0.26) if far else R * rng.random() ** 0.4 * 1.12
        b = rng.uniform(0, 2 * np.pi)
        g = (
            _shell(rng.integers(0, 8))
            .turned("x", rng.normal(0, 7 if far else 20))
            .turned("z", rng.normal(0, 8 if far else 22))
            .turned("y", rng.uniform(0, 360))
        )
        m.add(M, g.at(r * np.sin(b), rise(r) + (0.0012 if far else 0.0024), r * np.cos(b)))
    return m.build({}, rays=32, reach=0.03, ground=0.4)
