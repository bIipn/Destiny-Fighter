"""Things people hold, and what they leave on the ground.

In a hand the origin is where the thing touches the middle of the palm: +Z points out of the palm, +Y toward the finger tips.
"""

from scipy.ndimage import gaussian_filter, map_coordinates, maximum_filter

from kit import *
from place.atlas import cash, piece
from place.props import P, paint

CASH = "cash"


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


# ---------------------------------------------------------------- cash
# A note's long side runs along X and its face looks to +Z. It is two sheets a hair apart, because the phone draws only the fronts of things.
NOTE = 0.155, 0.066


def _points(us, vs):
    """Where the points of a sheet lie on it, from -1 to 1 along its long and its short side."""
    return np.meshgrid(np.linspace(-1, 1, us), np.linspace(-1, 1, vs), indexing="ij")


def _sheet(p, back=False, lift=0.00012):
    """One side of a note with these points."""
    us, vs = p.shape[:2]
    n = unit(np.cross(np.gradient(p, axis=0), np.gradient(p, axis=1)))
    side = -1 if back else 1
    x0, y0, x1, y1 = cash("back" if back else "front")
    u, v = np.meshgrid(np.linspace(0, 1, us), np.linspace(1, 0, vs), indexing="ij")
    return oriented(p + n * lift * side, n * side, quads(us, vs), np.stack([lerp(x0, x1, 1 - u if back else u), lerp(y0, y1, v)], -1))


def _note(p):
    return _sheet(p) + _sheet(p, True)


def _upside(p, face=True):
    """A note whose underside nobody will see: lying on its back, or on its face."""
    return _sheet(p) if face else _sheet(p[::-1], True)


def _tired(seed, us=7, vs=4, fold=0.004, corners=0.009, wave=0.0011):
    """A note that has been through many pockets: it was folded in the middle (fold > 0: the ends still stand up, < 0: the middle does),
    a corner or two is up, and nothing about it is flat."""
    k = np.random.default_rng(seed).uniform(0, 1, 6)
    a, b = _points(us, vs)
    z = fold * (np.sqrt(a * a + 0.012) - 0.11) + wave * np.sin(4.2 * a + 6.3 * k[0]) * np.cos(2.1 * b + 6.3 * k[1])
    for i, (p, q) in enumerate(((1, 1), (1, -1), (-1, 1), (-1, -1))):
        z = z + corners * k[2 + i] * np.clip((a * p + b * q - 0.75) / 1.25, 0, 1) ** 1.6
    return np.stack([a * NOTE[0] / 2, b * NOTE[1] / 2, z - z.min()], -1)


def _stack(t, seed, bend=lambda p: p, us=7, vs=4, rings=3, loose=3, under=True):
    """Many notes, t high altogether: the top one, the bottom one (under), the edges of all the others, which are never quite in line, and a few on top that have slid."""
    rng = np.random.default_rng(seed)
    half, count, level = (NOTE[0] / 2, NOTE[1] / 2), (us, vs), np.linspace(0, 1, rings + 1)
    out = rng.normal(0, 0.0009, (2, 2, rings + 1)) * (np.minimum(level, 1 - level) > 0)  # how far each layer sticks out: of which side, at which end
    a, b = _points(us, vs)
    whole = lambda z: bend(np.stack([a * half[0], b * half[1], np.full_like(a, z)], -1))
    gs = [_sheet(whole(t), lift=0)] + [_sheet(whole(0), True, 0)] * under
    x0, y0, x1, y1 = cash("side", 3)
    for k in (0, 1):  # the sides that look along X, then the two that look along Y
        j = 1 - k
        for e in (0, 1):
            along, up = np.meshgrid(np.linspace(-1, 1, count[j]), level, indexing="ij")
            p = np.zeros((*along.shape, 3))
            p[..., k] = (2 * e - 1) * (half[k] + out[k, e])
            p[..., j] = along * (half[j] + np.where(along > 0, out[j, 1], out[j, 0]) * np.abs(along) ** 6)
            p[..., 2] = up * t
            n = np.zeros_like(p)
            n[..., k] = 2 * e - 1
            far = bend(p + n * 0.001) - bend(p)
            u = 0.5 + 0.5 * along * half[j] / half[0]
            gs.append(oriented(bend(p), unit(far), quads(*along.shape), np.stack([lerp(x0, x1, u), lerp(y1, lerp(y1, y0, min(t / 0.012, 1)), up)], -1)))
    top = t
    for i in range(loose):
        p = _tired(seed + 7 * i, us, vs, 0.0016 * rng.uniform(-1, 1), 0.004, 0.0003)
        q, x, y = np.radians(rng.normal(0, 1.4 + 0.7 * i)), *rng.normal(0, 0.0012 + 0.0006 * i, 2)
        top = np.maximum(top + 0.0005, t + p[..., 2])  # none goes through the one below
        p = np.stack([p[..., 0] * np.cos(q) - p[..., 1] * np.sin(q) + x, p[..., 0] * np.sin(q) + p[..., 1] * np.cos(q) + y, top], -1)
        gs.append(_upside(bend(p), i != 1))
    return join(gs)


def _lying(m, worn=None):
    """Turns what was made face up along +Z so that it lies on y = 0. worn: how dark each note is, for those that are not all alike."""
    gs = m.parts[CASH]
    m.parts[CASH] = [g.turned("x", -90) for g in gs]
    each = 1 if worn is None else np.repeat(worn, [len(g.p) for g in gs])
    return m.build({}, rays=48, reach=0.07, ground=0.45, shade=lambda p, n, s: s * each)


def cash_note(name, seed, fold):
    """A single twenty that lies there."""
    m = Model(name)
    m.add(CASH, _note(_tired(seed, 7, 4, fold, 0.014)))
    return _lying(m)


def cash_heap(name, count=20, wide=1.0, rise=0.020, seed=12):
    """A night's bets, as they came out of many hands: an untidy heap that somebody has pushed together. It comes in two sizes, for before and after."""
    m, rng = Model(name), np.random.default_rng(seed)
    size, cells = 0.66, 165
    line = np.linspace(-size / 2, size / 2, cells)
    X, Y = np.meshgrid(line, line, indexing="ij")
    high = rise * np.exp(-((X / 0.085 / wide) ** 2) - (Y / 0.055 / wide) ** 2)  # the notes nobody sees hold up the others
    on = lambda field, p: map_coordinates(field, ((p + size / 2) / size * (cells - 1)).T, order=1, mode="nearest")
    for i in range(count):
        r, w = np.sqrt(1 - (i + 0.5) / count), 2.399963 * i + rng.normal(0, 0.35)
        x, y, turn_ = 0.115 * wide * r * np.cos(w), 0.070 * wide * r * np.sin(w), rng.uniform(0, 2 * np.pi)
        top = i >= count - 5
        p = _tired(200 + i, *((6, 4) if top else (5, 3)), rng.uniform(-0.007, 0.007), 0.012 if top else 0.005, rng.choice((0.0012, 0.0022, 0.0040)))
        c, s = np.cos(turn_), np.sin(turn_)
        q = np.stack([x + p[..., 0] * c - p[..., 1] * s, y + p[..., 0] * s + p[..., 1] * c], -1)
        under = gaussian_filter(maximum_filter(high, 5), 2.6)
        z = on(under, q.reshape(-1, 2)).reshape(q.shape[:2]) + p[..., 2] + 0.0012
        # Which cells it covers, and how high it is there. Wherever one below would still come through, the whole note goes up a little.
        u, v = ((X - x) * c + (Y - y) * s) / (NOTE[0] / 2), (-(X - x) * s + (Y - y) * c) / (NOTE[1] / 2)
        over = (np.abs(u) < 1) & (np.abs(v) < 1)
        at = np.stack([(u[over] + 1) / 2 * (z.shape[0] - 1), (v[over] + 1) / 2 * (z.shape[1] - 1)])
        z += np.clip(np.quantile(high[over] - map_coordinates(z, at, order=1), 0.96), 0, 0.006)
        high[over] = np.maximum(high[over], map_coordinates(z, at, order=1) + 0.0005)
        p = np.concatenate([q, z[..., None]], -1)
        m.add(CASH, _upside(p, i % 5 not in (1, 3)))
    return _lying(m, rng.uniform(0.72, 1.0, count))


def cash_stack(name):
    """A hundred of them or so, squared up, with a rubber band round."""
    m = Model(name)
    t, pinch = 0.0135, lambda p: np.stack([p[..., 0], p[..., 1], p[..., 2] * (1 - 0.16 * np.exp(-(((p[..., 0] - 0.012) / 0.022) ** 2)))], -1)
    m.add(CASH, _stack(t, 31, pinch, 7, 3, 3, 1, under=False))
    rim = [(-0.0335, -0.0002), (0.0335, -0.0002), (0.0335, t * 0.84 + 0.0022), (-0.0335, t * 0.84 + 0.0022)]
    for x0, x1 in ((0.0098, 0.0142),):
        p = [(x, y, z) for y, z in rim for x in (x0, x1)]
        n = [(0, y / 0.0335, (1 if z > 0 else -1)) for y, z in rim for _ in (x0, x1)]
        m.add(CASH, oriented(p, unit(n), quads(4, 2, True)).mapped_flat(*[(a + b) / 2 for a, b in zip(cash("band")[:2], cash("band")[2:])]))
    return _lying(m)


def _cupped(deep, droop, start=0.0):
    """Notes in a hand: their long edges come up with the fingers, and the end that sticks out hangs down a little."""
    return lambda p: np.stack([p[..., 0], p[..., 1], p[..., 2] + deep * (p[..., 1] / 0.033) ** 2 - droop * np.clip((p[..., 0] - start) / 0.078, 0, None) ** 2], -1)


def cash_500(name):
    """Twenty-five twenties in a hand. They lie along it, like a phone."""
    m = Model(name)
    m.add(CASH, _stack(0.0058, 51, _cupped(0.0050, 0.007), 8, 4, 3, 3).turned("z", 90))
    return _held(m)


def cash_wad(name):
    """What is still to be counted, in the hand that does not count: the free end sticks out past the finger tips."""
    m = Model(name)
    m.add(CASH, _stack(0.0095, 71, _cupped(0.0035, 0.012), 7, 4, 3, 2).turned("z", 90))
    return _held(m)


def cash_folded(name):
    """Two notes folded over once, held by their open end: the origin is between thumb and finger, they run out along +Y, and the fold goes into the pocket first."""
    m = Model(name)
    s = np.array([-1, -0.5, -0.12, -0.03, 0, 0.03, 0.12, 0.5, 1])
    for k, (wide, slip) in enumerate(((0.0013, 0.0), (0.0005, 0.004))):
        leg = np.abs(s) * NOTE[0] / 2
        y = 0.062 - 0.0016 * k - leg + slip * (s > 0) * np.abs(s)
        z = np.sign(s) * (wide * np.sqrt(np.clip(1 - (1 - np.clip(leg / 0.003, 0, 1)) ** 2, 0, 1)) + 0.0042 * np.abs(s) ** 1.4)
        b = np.linspace(-1, 1, 3)
        p = np.stack([np.broadcast_to(b * NOTE[1] / 2 + 0.0018 * k, (len(s), 3)), np.broadcast_to(y[:, None], (len(s), 3)), z[:, None] + 0.0008 * b * b], -1)
        m.add(CASH, _note(p) if k else _sheet(p))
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
