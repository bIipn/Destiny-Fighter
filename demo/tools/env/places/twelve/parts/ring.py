"""The cage of twelve sides: canvas, fence, rail, posts with their pads, gates, steps, and the skirt round the platform."""

from parts.tools import *

# ---------------------------------------------------------------- the floor
def canvas():
    """A round piece with the mark, and twelve gores sewn to it, one for every post. Two pictures of two gores each; the ones without a word also lie mirrored."""
    s = Sheet("canvas")
    round_ = np.array([spot(a, MIDDLE) for a in range(0, 360, 15)])
    lay(s, "tw_mark", round_, lambda q: np.stack([0.5 + q[:, 1] / 4, 0.5 - q[:, 0] / 4], -1))
    names, plain = {45: 0, 165: 1, 285: 0}, [(0, 1), (1, 1), (0, -1), (1, -1)]
    order = iter([0, 3, 1, 2, 0, 1, 3, 2, 0])
    for az in POSTS:
        out, side_ = spot(az, 1), np.array([-np.cos(np.radians(az)), np.sin(np.radians(az))])  # side_: to the right of somebody who looks out from the middle
        piece, flip = (names[az], 1) if az in names else plain[next(order)]
        outline = np.array([spot(az - 15, MIDDLE), spot(az, MIDDLE), spot(az + 15, MIDDLE), spot(az + 15, CANVAS * np.cos(np.radians(15))), spot(az, CANVAS), spot(az - 15, CANVAS * np.cos(np.radians(15)))])

        def uv(q):
            u, v = (q @ side_ * flip) / GORE + 0.25, (GORE_TOP - q @ out) / GORE
            return np.stack([u, v] if piece == 0 else [1 - u, 1 - v], -1)

        lay(s, "tw_names" if az in names else "tw_canvas", outline, uv)
    return s.save()


def lay(s, material, outline, uv, step=0.5):
    """A flat piece with enough points for the lamps of the phone."""
    o = ccw(resample(outline, step))
    lo, hi = o.min(0), o.max(0)
    g = np.stack(np.meshgrid(np.arange(lo[0] + step, hi[0] - 0.1, step), np.arange(lo[1] + step, hi[1] - 0.1, step)), -1).reshape(-1, 2)
    g = g[inside(g, o) & (edge_distance(g, o) > step * 0.35)] if len(g) else None
    p, t = fill(o, extra=g)
    r = np.hypot(p[:, 0], p[:, 1])
    edge = flat_radius(np.degrees(np.arctan2(p[:, 0], p[:, 1])), POST_R)
    shade = 1 - 0.34 * np.exp(-np.abs(r - edge) / 0.10)  # dark where the fence stands on it
    s.add(material, np.c_[p[:, 0], 0 * r, p[:, 1]], (0, 1, 0), uv(p), np.c_[shade, 0 * r + 1, 0 * r], t=t)


# ---------------------------------------------------------------- the fence
def fence():
    """One side of woven wire: a picture of it on a sheet that bulges out a little where men have been thrown against it. With real wires it flickered."""
    s = Sheet("fence")
    x, y = np.linspace(-SIDE / 2 + 0.05, SIDE / 2 - 0.05, 9), np.linspace(0.05, FENCE - 0.04, 6)
    X, Y = np.meshgrid(x, y)
    Z = 0.030 * np.cos(np.pi * X / SIDE) * np.sin(np.pi * np.clip(Y / FENCE, 0, 1))
    shade = 0.72 + 0.28 * smooth(0.0, 0.5, Y)
    s.add("tw_wire", np.stack([X, Y, Z], -1).reshape(-1, 3), (0, 0, 1), np.stack([X / WIRE, -Y / WIRE], -1).reshape(-1, 2), np.stack([shade, 0 * shade + 1, 0 * shade], -1).reshape(-1, 3), t=quads(len(y), len(x)))
    return s.save()


def rail():
    """The rail on top, one side: a thick round pad of dark vinyl, laced below, with a thin copper welt toward the ring; and the pipe at the foot."""
    m, rng = Model("rail"), np.random.default_rng(2)
    long = SIDE - 0.16
    cuts = np.linspace(-long / 2, long / 2, 3)
    top = FENCE - 0.056
    for a, b in zip(cuts[:-1], cuts[1:]):
        x = np.array([a + 0.003, a + 0.012, a + 0.045, lerp(a, b, 0.3), lerp(a, b, 0.7), b - 0.045, b - 0.012, b - 0.003])
        r = np.array([0.036, 0.049, 0.0555, 0.0565, 0.0560, 0.0555, 0.049, 0.036]) * rng.uniform(0.985, 1.02)
        m.add("tw_vinyl", tube(np.stack([x, 0 * x + top, 0 * x + 0.004], -1), r, 14))
        m.add("tw_welt", tube([(a + 0.05, top - 0.012, -0.0520), ((a + b) / 2, top - 0.012, -0.0535), (b - 0.05, top - 0.012, -0.0520)], 0.0050, 6))
    m.add("tw_steel", tube([(-long / 2, 0.055, 0.006), (long / 2, 0.055, 0.006)], 0.021, 8, caps=False))
    m.add("tw_vinyl", box(long, 0.030, 0.075, 0.008).at(0, 0.014, 0.010))  # the lip that holds the canvas down
    for x in np.linspace(-long / 2 + 0.2, long / 2 - 0.2, 7):  # what ties the wire to the pipe
        m.add("tw_steel", tube([(x + 0.006 * np.cos(q), 0.055 + 0.026 * np.sin(q), 0.006 + 0.026 * np.cos(q)) for q in np.linspace(0, 2 * np.pi, 7)], 0.0035, 4, caps=False))
    return finish(m, {"tw_vinyl": 0.6, "tw_steel": 0.5, "tw_welt": 0.3}, ground=0.7).save(HOME)


def post(marked):
    """A post in its pad: one smooth wrap of vinyl, pulled in where the two straps hold it. +Z is outward; the second one carries our ring."""

    def make():
        m = Model("post_mark" if marked else "post")
        wrap = rounded([(-0.112, -0.090, 0.060), (0.112, -0.090, 0.060), (0.112, 0.045, 0.035), (-0.112, 0.045, 0.035)], 5)
        y = np.array([0.030, 0.038, 0.062, 0.22, 0.385, 0.420, 0.440, 0.460, 0.495, 0.70, 0.95, 1.20, 1.345, 1.380, 1.400, 1.420, 1.455, 1.65, 1.825, 1.848, 1.856])
        k = np.array([0.80, 0.93, 1.0, 1.03, 1.005, 0.950, 0.935, 0.950, 1.005, 1.035, 1.045, 1.035, 1.005, 0.950, 0.935, 0.950, 1.005, 1.025, 1.0, 0.93, 0.80])
        m.add("tw_pad", sweep(wrap * (1, -1), np.stack([0 * y, y, 0 * y], -1), up=(0, 0, 1), scale=k, soft=60))
        m.add("tw_steel", tube([(0, -0.06, 0.055), (0, 1.90, 0.055)], 0.038, 10))
        m.add("tw_steel", box(0.20, 0.012, 0.20, 0.003).at(0, 0.006, 0.05))
        for x in (-0.07, 0.07):
            for z in (-0.02, 0.12):
                m.add("tw_steel", tube([(x, 0.010, z), (x, 0.024, z)], 0.011, 6))
        return finish(m, {"tw_pad": lambda g: unrolled(g, marked), "tw_steel": 0.5}, ground=0.6).save(HOME)

    return make


def unrolled(g, marked, height=1.86):
    """A pad's picture goes once round it and from its foot to its top; the one with our ring is the right half of the picture."""
    a = np.arctan2(g.p[:, 0], -g.p[:, 2] - 0.02)
    u = np.clip(0.5 + a / (2 * np.pi), 0.004, 0.996)
    return g.mapped(np.stack([(u + marked) / 2, 1 - g.p[:, 1] / height], -1))


def gate():
    """A door in one side: its steel frame, two hinges, the latch. It stands on the inner face of the fence."""
    m = Model("gate")
    w, lo, hi = 1.06, 0.10, 1.66
    frame_ = curve([(-w / 2, lo, 0), (w / 2, lo, 0), (w / 2, hi, 0), (-w / 2, hi, 0), (-w / 2, lo + 0.001, 0)], 0.07, 4)
    m.add("tw_steel", tube(frame_[:-1], 0.021, 8, closed=True, caps=False))
    m.add("tw_steel", tube([(-w / 2, 0.86, 0), (w / 2, 0.86, 0)], 0.016, 8, caps=False))
    for x in (-w / 2 - 0.07, w / 2 + 0.07):
        m.add("tw_steel", tube([(x, 0.02, 0.01), (x, FENCE - 0.06, 0.01)], 0.024, 8))
        m.add("tw_vinyl", tube([(x, 0.10, -0.01), (x, 0.14, -0.012), (x, 1.58, -0.012), (x, 1.62, -0.01)], [0.034, 0.045, 0.045, 0.034], 10))
    for y in (0.34, 1.40):
        m.add("tw_steel", box(0.15, 0.05, 0.014, 0.003).at(-w / 2 - 0.02, y, -0.028), tube([(-w / 2 - 0.035, y - 0.045, -0.032), (-w / 2 - 0.035, y + 0.045, -0.032)], 0.011, 8))
    m.add("tw_steel", box(0.20, 0.035, 0.016, 0.004).at(w / 2, 0.98, -0.030), box(0.05, 0.10, 0.022, 0.005).at(w / 2 + 0.06, 0.98, -0.032), tube(curve([(w / 2 - 0.10, 0.98, -0.035), (w / 2 - 0.10, 0.98, -0.085), (w / 2 - 0.02, 0.98, -0.085)], 0.02), 0.008, 6))
    return finish(m, {"tw_steel": 0.5, "tw_vinyl": 0.6}, ground=0.6).save(HOME)


# ---------------------------------------------------------------- outside
def platform():
    """The walkway round the cage at the height of the canvas: dark carpet, a copper edge, and the printed skirt down to the floor of the hall."""
    s, rng = Sheet("platform"), np.random.default_rng(8)
    a0, a1, rows = corners(CANVAS - 0.01), corners(APRON - 0.02), 3
    for i in range(SIDES):
        j = (i + 1) % SIDES
        u, v = np.linspace(0, 1, 7), np.linspace(0, 1, rows + 1)
        edge = [lerp(a0[i], a0[j], u[:, None]), lerp(a1[i], a1[j], u[:, None])]
        p = np.concatenate([lerp(edge[0], edge[1], k) for k in v])
        shade = np.repeat([0.55, 0.95, 1.0, 0.9], len(u))
        s.add("tw_carpet", np.c_[p[:, 0], 0 * shade, p[:, 1]], (0, 1, 0), p / 2.0 + rng.random(2), np.c_[shade, 0 * shade + 1, 0 * shade], t=quads(rows + 1, len(u)))
    m = Model("platform")
    o = corners(APRON)
    rim = [(-0.045, 0.004), (-0.012, 0.004), (0.0, -0.006), (0.004, -0.05), (0.0, -0.10), (-0.02, -0.12)]
    m.add("tw_trim", sweep([(-x, y) for x, y in rim], np.c_[o[:, 0], 0 * o[:, 0], o[:, 1]], closed_section=False, closed_path=True, soft=70))
    for az in range(0, 360, 30):
        x = 2 * APRON * np.sin(np.pi / 12)
        m.add("tw_skirt", card(x, 1.08, nx=6, ny=2).at(0, -0.66, APRON * np.cos(np.pi / 12) - 0.012).turned("y", az))
    m = finish(m, {"tw_trim": 0.6}, rays=0)
    return joined(m, s).save(HOME)


def steps():
    """Six steel steps up to a gate, with a rail on each side. They lead outward from z = 0, the edge of the platform."""
    m = Model("steps")
    n, rise, tread, w = 6, 0.20, 0.27, 1.50
    for i in range(n):
        y, z = -rise * (i + 0.15), tread * (i + 0.5)
        m.add("tw_tread", box(w, 0.045, tread + 0.02, 0.006).at(0, y - 0.022, z))
        m.add("tw_dark", box(w - 0.06, rise - 0.045, 0.012, 0).at(0, y - 0.045 - (rise - 0.045) / 2, z + tread / 2 - 0.03))
    for x in (-w / 2 - 0.02, w / 2 + 0.02):
        m.add("tw_dark", plate([(x_, y_) for x_, y_ in ((0, -0.03), (n * tread, -rise * n + 0.1), (n * tread, HALL), (0, HALL))], 0.03, 0.004).turned("y", -90).at(x, 0, 0))
        path = curve([(x, -1.05, n * tread + 0.02), (x, -0.20, n * tread + 0.02), (x, 0.92, 0.10), (x, 0.92, -0.35), (x, 0.02, -0.35)], 0.10, 4)
        m.add("tw_steel", tube(path, 0.021, 8), tube([(x, -0.55, 0.9), (x, 0.36, 0.9)], 0.018, 8, caps=False))
    return finish(m, {"tw_tread": 0.6, "tw_dark": 1.0, "tw_steel": 0.5}, ground=0.5).save(HOME)


MODELS = {f.__name__: f for f in (canvas, fence, rail, gate, platform, steps)}
MODELS.update(post=post(0), post_mark=post(1))
