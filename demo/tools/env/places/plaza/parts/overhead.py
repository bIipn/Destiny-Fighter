"""Everything that hangs on strings: cut paper, warm bulbs, and the poles that carry them.

The paper comes in rows a few metres long that the scene puts up many times. All of it flutters (see Sheet.add: hold).
A row throws the shadow of a second, coarse sheet nobody sees, with the holes of its pattern cut out: shadows do not know cut-outs.
"""

from PIL import Image

from atlas import LIT, PAPER, PAPER_PX
from parts.tools import *
from sizes import *

W, H = 0.42, 0.40  # one sheet of paper
GHOST = (0.5, 0.789)  # a spot of the picture where there is no paper
KINDS = ("flower", "birds", "bricks", "pig")


def holes(name, nx=8, ny=7):
    """Which cells of a sheet are paper, for its shadow."""
    a = np.asarray(Image.open(os.path.join(PLAZA, "paper.png")).convert("RGBA"))[..., 3] / 255.0
    x, y, w, h = PAPER_PX[name]
    ys, xs = np.linspace(y, y + h, ny + 1).astype(int), np.linspace(x, x + w, nx + 1).astype(int)
    return np.array([[a[ys[j] : ys[j + 1], xs[i] : xs[i + 1]].mean() > 0.60 for i in range(nx)] for j in range(ny)])


def string(a, b, sag, t):
    a, b, t = np.asarray(a, float), np.asarray(b, float), np.asarray(t, float)
    p = a + (b - a) * t[..., None]
    p[..., 1] -= sag * 4 * t * (1 - t)
    return p


def row(name, a, b, sag, span=(0.0, 1.0), seed=1, gap=0.045):
    """The sheets that hang on the part `span` of a string from a to b."""
    s, rng = Sheet(name), np.random.default_rng(seed)
    total = np.linalg.norm(np.subtract(b, a))
    length = (span[1] - span[0]) * total
    n = int((length - 0.16) / (W + gap))
    way = unit(np.subtract(b, a) * (1, 0, 1))
    side = np.array([-way[2], 0, way[0]])
    first = rng.integers(20)
    for i in range(n):
        mid = span[0] + (span[1] - span[0]) * (i + 0.5 + rng.uniform(-0.03, 0.03)) / n
        kind = "%s_%d" % (KINDS[(first + i) % 4], (first + i * 3) % 5)
        tilt, twist, curl = rng.normal(0, 0.13), rng.normal(0, 0.10), rng.normal(0, 0.05)

        def at(u, v):
            """u across, -1 to 1; v down, 0 to 1."""
            p = string(a, b, sag, mid + u * W / 2 / total)
            lean = tilt * v + twist * u * v + curl * np.sin(v * np.pi)
            p = p + side * (lean * H)[..., None]
            p[..., 1] -= v * H * (1 - 0.35 * tilt**2) + 0.006
            return p

        u, v = np.meshgrid(np.linspace(-1, 1, 4), np.linspace(0, 1, 4))
        u0, v0, u1, v1 = PAPER[kind]
        face = side * rng.choice([-1, 1]) * 0.28 + way * rng.uniform(-0.15, 0.15) + np.array([0, 1.0, 0])
        shade = np.stack([0.80 + 0.20 * v, 0 * v + rng.uniform(0.90, 1.0), 0 * v], -1)
        s.add("pl_paper", at(u, v).reshape(-1, 3), face, np.stack([lerp(u0, u1, u / 2 + 0.5), lerp(v0, v1, v)], -1).reshape(-1, 2), shade.reshape(-1, 3), quads(4, 4), hold=1 - v.ravel() ** 1.3)
        solid = holes(kind)
        ny, nx = solid.shape
        j, k = np.nonzero(solid)
        corner = lambda dx, dy: at((k + dx) / nx * 2 - 1, (j + dy) / ny)
        s.add("pl_paper_shadow", np.stack([corner(0, 0), corner(1, 0), corner(1, 1), corner(0, 1)], 1), side, GHOST)
    t = np.linspace(span[0], span[1], max(4, int(length / 0.45)))
    p = string(a, b, sag, t)
    d = np.array([0, 0.004, 0])
    for off in (side * 0.004, d):  # the string, two thin ribbons crossed
        s.add("pl_twine", np.stack([p[:-1] - off, p[1:] - off, p[1:] + off, p[:-1] + off], 1), side, (0, 0))
    return s


def papel(name, length, sag, seed, span=(0.0, 1.0)):
    row(name, (-length / 2, 0, 0), (length / 2, 0, 0), sag, span, seed).save()


BULB = lathe([(0.0, -0.090), (0.033, -0.060), (0.031, -0.035), (0.013, 0.0)], 6)
SOCKET = lathe([(0.019, -0.004), (0.018, 0.045), (0.0, 0.054)], 5)
FAR = lathe([(0.0, -0.095), (0.036, -0.048), (0.0, 0.012)], 5)  # for the strings nobody stands under


def strings():
    """All the strings of bulbs: start, end, sag, metres between two bulbs."""
    at = lambda i, y=HOOK_BULBS: (lambda p: (p[0], y, p[1]))(spot(POLES[i % len(POLES)], POLE_R))
    out = [(at(i), at(i + 1), 0.055 * np.linalg.norm(np.subtract(at(i + 1), at(i))), 0.62) for i in range(len(POLES))]
    out += [(at(1), at(7), 0.62, 0.72), (at(4), at(10), 0.78, 0.72)]  # two right over the fight
    far = [(x, OUTER_H - 0.15, z) for x, z in OUTER]
    out += [(at(2, 4.42), far[1], 0.35, 0.66), (at(3, 4.42), far[0], 0.35, 0.66), (far[0], far[1], 0.85, 0.66), (far[2], far[3], 0.70, 0.66), (far[0], far[2], 0.35, 0.66), (far[1], far[3], 0.35, 0.66)]
    top, x = (CHURCH - 0.25, GABLE + 0.55, AXIS), CHURCH - 0.25
    out += [(top, far[2], 0.9, 0.70), (top, far[3], 0.9, 0.70), ((x, EAVES + 0.35, AXIS - 3.9), far[2], 0.7, 0.70), ((x, EAVES + 0.35, AXIS + 3.9), far[3], 0.6, 0.70)]
    wall = ARCADE - 0.12
    out += [(at(0), (4.9, 4.55, wall), 0.30, 0.64), (at(0), (0.4, 4.55, wall), 0.30, 0.64), (at(11), (-4.9, 4.62, wall), 0.30, 0.64), (at(10), (-11.8, 4.55, wall), 0.40, 0.64), (at(1), (9.0, 4.55, wall), 0.40, 0.64)]
    for i, a in ((7, 142), (8, 112), (9, 68), (10, 38)):  # and over to the eave of the bandstand
        q = np.array(KIOSKO) + spot(a, KIOSKO_R + 0.62)
        out.append((at(i), (q[0], KIOSKO_EAVE - 0.06, q[1]), 0.22, 0.60))
    for z, y in ((ROW - 2.4, 4.7), (ROW - 9.0, 4.9), (ROW - 17.0, 5.1)):  # over the street to the kilns
        out.append(((STREET[0], y, z), (STREET[1], y, z + 0.4), 0.55, 0.60))
    out += [(at(5), (4.9, 4.1, -10.8), 0.25, 0.64), (at(6), (-4.3, 4.1, -11.0), 0.25, 0.64)]
    return out


def bulbs():
    """One model for all of them: they throw no shadow, so it may be as big as it likes."""
    s, rng = Sheet("bulbs"), np.random.default_rng(3)
    u0, v0, u1, v1 = LIT["bulb"]
    for k_, (a, b, sag, every) in enumerate(strings()):
        near = k_ < 14 or abs(a[1] - 4.55) < 0.25 and np.hypot(a[0], a[2]) < 12
        length = np.linalg.norm(np.subtract(b, a))
        t = np.linspace(0, 1, max(6, int(length / 0.55)))
        p = string(a, b, sag, t)
        way = unit(np.subtract(b, a) * (1, 0, 1))
        side = np.array([-way[2], 0, way[0]])
        loose = lambda q: 1 - 0.38 * 4 * q * (1 - q)
        for off in (side * 0.0055, np.array([0, 0.0055, 0])):
            s.add("pl_cable", np.stack([p[:-1] - off, p[1:] - off, p[1:] + off, p[:-1] + off], 1), side + (0, 0.6, 0), (0, 0), hold=np.stack([loose(t[:-1]), loose(t[1:]), loose(t[1:]), loose(t[:-1])], 1))
        n = int(length / every)
        for i in range(n):
            q = (i + 0.5 + rng.uniform(-0.10, 0.10)) / n
            m = turn("x", rng.normal(0, 7)) @ turn("z", rng.normal(0, 7))
            c = string(a, b, sag, np.array(q))
            g = BULB if near else FAR
            s.add("pl_lit", g.p @ m.T + c - (0, 0.045, 0), g.n, ((u0 + u1) / 2, (v0 + v1) / 2), (1, 1, 1), g.t, hold=np.full(len(g.p), loose(q)))
            if near:
                s.add("pl_cable", SOCKET.p @ m.T + c - (0, 0.045, 0), SOCKET.n, (0, 0), (0.9, 0.9, 0), SOCKET.t, hold=np.full(len(SOCKET.p), loose(q)))
    s.save()


def pole():
    """A peeled trunk in a lard tin full of cement, whitewashed at the foot, a fringe of paper round its head. The tall ones are the same, a third larger."""
    m, rng = Model("pole"), np.random.default_rng(4)
    y = np.linspace(0.04, POLE_H, 9)
    bend = spoiled(0.035, 3.2, 5)
    p = np.stack([bend(np.c_[y, y * 0, y * 0]) * y / POLE_H, y, bend(np.c_[y * 0, y, y * 0]) * y / POLE_H], -1)
    r = lerp(0.066, 0.046, y / POLE_H) * (1 + rng.uniform(-0.05, 0.05, 9))
    m.add("pl_white", tube(p[:4], r[:4], 9))
    m.add("pl_reed", tube(p[3:], r[3:] * 0.985, 9))
    props(m, "tin", lathe([(0.17, 0), (0.185, 0.004), (0.188, 0.02), (0.182, 0.03), (0.186, 0.12), (0.182, 0.13), (0.186, 0.14), (0.190, 0.33), (0.197, 0.34), (0.197, 0.352), (0.186, 0.355), (0.184, 0.30)], 18))
    props(m, "ash", lathe([(0.184, 0.315), (0.12, 0.322), (0.06, 0.335), (0.0, 0.34)], 14))
    top = p[-1]
    a = np.linspace(0, 2 * np.pi, 9)
    props(m, "iron", tube(curve([top + (-0.11, -0.16, 0), top + (-0.11, -0.19, 0), top + (0.11, -0.19, 0), top + (0.11, -0.16, 0)], 0.03), 0.007, 5), tube(top + np.stack([0.05 * np.cos(a), np.full(9, -0.19), 0.05 * np.sin(a)], -1), 0.005, 4))
    finish(m, {"pl_white": 4.0, "pl_reed": 1.2}, rays=24, reach=0.5, dust=weather(0.55, 0.5))
    joined(m, fringe(top)).save(PLAZA)


def fringe(top):
    s = Sheet("fringe")
    for i, h in ((3, 0.0), (1, 0.17)):
        u0, v0, u1, v1 = PAPER["fringe_%d" % i]
        a = np.linspace(0, 2 * np.pi, 13)
        c = np.stack([np.cos(a), 0 * a, np.sin(a)], -1)
        ring_ = [top + c * 0.055 + (0, -0.24 - h, 0), top + c * 0.082 + (0, -0.34 - h, 0), top + c * 0.092 + (0, -0.47 - h, 0)]
        u = np.abs((np.arange(13) / 6) % 2 - 1)  # there and back again, so that the ends meet
        u = lerp(u0, u1, u)
        for k in range(2):
            v = (lerp(v0, v1, k / 2), lerp(v0, v1, (k + 1) / 2))
            q = np.stack([ring_[k][:-1], ring_[k][1:], ring_[k + 1][1:], ring_[k + 1][:-1]], 1)
            uv = np.stack([np.stack([x, np.full(12, y_)], -1) for x, y_ in ((u[:-1], v[0]), (u[1:], v[0]), (u[1:], v[1]), (u[:-1], v[1]))], 1)
            s.add("pl_paper", q, c[:-1, None] + (0, 0.5, 0), uv, (1, 0.95, 0), hold=np.array([[1 - 0.35 * k] * 2 + [0.65 - 0.35 * k] * 2] * 12))
    return s


def worklamp():
    """Two work lamps on a bar, borrowed from the brickworks. They hang on a pole."""
    m = Model("worklamp")
    g = [rod((-0.42, 0.16, 0.07), (0.42, 0.16, 0.07), 0.016, 7)]
    for s in (-1, 1):
        q = [plate(rect(0.30, 0.22, 0.02), 0.07, 0.01), plate(rect(0.34, 0.26, 0.03), 0.02, 0.005, holes=[rect(0.27, 0.19, 0.01)]).at(0, 0, 0.045)]
        props(m, "yellow", *[k.turned("x", 24).turned("y", s * 6).at(s * 0.27, 0, 0.15) for k in q])
        m.add("pl_lit", card(0.27, 0.19, LIT["lamp"]).at(0, 0, 0.040).turned("x", 24).turned("y", s * 6).at(s * 0.27, 0, 0.15))
        g += [rod((s * 0.27 + k * 0.165, 0.15, 0.08), (s * 0.27 + k * 0.165, -0.02, 0.15), 0.008, 5) for k in (-1, 1)]
    props(m, "iron", *g)
    finish(m, {}, rays=16, reach=0.3).save(PLAZA)


def papeles():
    papel("papel_b", 5.8, 0.30, 2)
    papel("papel_c", 2 * POLE_R, 0.80, 3, (0.0, 1 / 3))
    papel("papel_d", 2 * POLE_R, 0.80, 4, (1 / 3, 2 / 3))
    papel("papel_e", 2 * POLE_R, 0.80, 5, (2 / 3, 1.0))


MODELS = {"papel": papeles, "bulbs": bulbs, "pole": pole, "worklamp": worklamp}
