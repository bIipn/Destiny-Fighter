"""The cage of twelve sides: canvas, fence, rail, posts with their pads, gates, steps, and the skirt round the platform."""

from parts.tools import *

WIRE, PITCH = 0.0050, 0.058  # the coated wire, and how far the wires lie apart


# ---------------------------------------------------------------- the floor
def clipped(poly, axis, value, keep):
    """A convex outline cut by the line axis = value; keep: 1 the larger side, -1 the smaller."""
    out = []
    for a, b in zip(poly, np.roll(poly, -1, 0)):
        da, db = (a[axis] - value) * keep, (b[axis] - value) * keep
        if da >= 0:
            out.append(a)
        if da * db < 0:
            out.append(a + (b - a) * da / (da - db))
    return np.array(out)


def canvas():
    """The mark in the middle, 4 m wide, and round it pieces of 2 m out of two pictures, turned at random; no seam shows."""
    s, rng = Sheet("canvas"), np.random.default_rng(5)
    outline = corners(APRON - 0.05)
    half = int(np.ceil(APRON / TILE))
    middle = clipped(clipped(clipped(clipped(outline, 0, -2, 1), 0, 2, -1), 1, -2, 1), 1, 2, -1)
    lay(s, "tw_mark", middle, lambda q: np.stack([0.5 - q[:, 1] / 4, 0.5 + q[:, 0] / 4], -1))
    for i in range(-half, half):
        for j in range(-half, half):
            if -1 <= i < 1 and -1 <= j < 1:
                continue
            x0, z0 = i * TILE, j * TILE
            cell = outline
            for axis, value in ((0, x0), (1, z0)):
                cell = clipped(cell, axis, value, 1) if len(cell) else cell
                cell = clipped(cell, axis, value + TILE, -1) if len(cell) else cell
            if len(cell) < 3 or abs(area2(cell)) < 1e-4:
                continue
            k, turn_ = int(rng.integers(8)), int(rng.integers(4))
            spin = np.round(np.array([[np.cos(turn_ * np.pi / 2), -np.sin(turn_ * np.pi / 2)], [np.sin(turn_ * np.pi / 2), np.cos(turn_ * np.pi / 2)]]))
            corner = np.array([(k % 4) % 2, (k % 4) // 2]) * 0.5
            lay(s, "tw_canvas_a" if k < 4 else "tw_canvas_b", cell, lambda q: ((q - (x0 + TILE / 2, z0 + TILE / 2)) @ spin / TILE + 0.5) * 0.498 + 0.001 + corner)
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
def wires(w, y0, y1, pitch=PITCH, d=WIRE):
    """Woven wire between the posts: two layers of slanting wires, each with three sides toward the ring."""
    g, h = [], y1 - y0
    step = pitch * np.sqrt(2)
    for way, z in ((1, 0.0), (-1, d * 0.8)):
        for c in np.arange(-w / 2 - h + step / 2, w / 2, step):
            a, b = np.array([c, y0]), np.array([c + h, y1])
            if a[0] < -w / 2:
                a = np.array([-w / 2, y0 + (-w / 2 - c)])
            if b[0] > w / 2:
                b = np.array([w / 2, y0 + (w / 2 - c)])
            if b[0] - a[0] < 0.01:
                continue
            a, b = np.array([a[0] * way, a[1], z]), np.array([b[0] * way, b[1], z])
            f = unit(b - a)
            s = np.cross(f, (0, 0, 1.0))
            e = [s * d / 2, np.array([0, 0, -d / 2]), -s * d / 2, np.array([0, 0, d / 2])]
            p = np.concatenate([[a + k for k in e], [b + k for k in e]])
            g.append(oriented(p, np.tile([k / (d / 2) for k in e], (2, 1)), quads(2, 4, False, True)))
    return join(g)


def fence():
    """One side. It bulges out a little where men have been thrown against it."""
    m = Model("fence")
    bulge = lambda p: p + np.stack([0 * p[:, 0], 0 * p[:, 0], 0.022 * np.cos(np.pi * p[:, 0] / SIDE) * np.sin(np.pi * np.clip(p[:, 1] / FENCE, 0, 1))], -1)
    w = wires(SIDE - 0.10, 0.07, FENCE - 0.05)
    w.p = bulge(w.p)
    m.add("tw_wire", w)
    m.build({"*": box_layout(0.5)}, rays=0, tint=lambda p, n, k: np.zeros(len(p)))
    return m.save(HOME)


def rail():
    """The padded rail on top and the pipe below, one side: pads laced round a pipe, their joints taped."""
    m, rng = Model("rail"), np.random.default_rng(2)
    long = SIDE - 0.14
    cuts = np.linspace(-long / 2, long / 2, 4)
    for a, b in zip(cuts[:-1], cuts[1:]):
        x = np.array([a + 0.004, a + 0.014, a + 0.05, (a + b) / 2, b - 0.05, b - 0.014, b - 0.004])
        r = np.array([0.030, 0.041, 0.0465, 0.0475, 0.0465, 0.041, 0.030]) * rng.uniform(0.98, 1.03)
        y = FENCE - 0.045 + rng.uniform(-0.003, 0.003, len(x))
        m.add("tw_vinyl", tube(np.stack([x, y, 0 * x + 0.004], -1), r, 12))
    for x in cuts[1:-1]:
        m.add("tw_tape", tube([(x - 0.032, FENCE - 0.045, 0.004), (x - 0.012, FENCE - 0.045, 0.004), (x + 0.03, FENCE - 0.045, 0.004)], [0.0465, 0.0485, 0.0468], 12))
    m.add("tw_steel", tube([(-long / 2, 0.055, 0.006), (long / 2, 0.055, 0.006)], 0.021, 8, caps=False))
    m.add("tw_vinyl", box(long, 0.030, 0.075, 0.008).at(0, 0.014, 0.010))  # the lip that holds the canvas down
    for x in np.linspace(-long / 2 + 0.2, long / 2 - 0.2, 7):  # what ties the wire to the pipes
        m.add("tw_steel", tube([(x + 0.02 * np.cos(q) * 0.3, 0.055 + 0.026 * np.sin(q), 0.006 + 0.026 * np.cos(q)) for q in np.linspace(0, 2 * np.pi, 7)], 0.0035, 4, caps=False))
    return finish(m, {"tw_vinyl": 0.6, "tw_steel": 0.5, "tw_tape": 0.3}, ground=0.7).save(HOME)


def post():
    """A post with its pad: three cushions of copper-coloured hide laced together, green in the seams. +Z is outward."""
    m = Model("post")
    cushion = rounded([(-0.115, -0.085, 0.05), (0.115, -0.085, 0.05), (0.115, 0.045, 0.03), (-0.115, 0.045, 0.03)], 4)
    cuts = [0.03, 0.62, 1.24, 1.86]
    for a, b in zip(cuts[:-1], cuts[1:]):
        y = np.array([a + 0.002, a + 0.010, a + 0.035, (a + b) / 2, b - 0.035, b - 0.010, b - 0.002])
        k = np.array([0.80, 0.93, 1.0, 1.015, 1.0, 0.93, 0.80])
        m.add("tw_copper", sweep(cushion * (1, -1), np.stack([0 * y, y, 0 * y], -1), up=(0, 0, 1), scale=k, soft=60))
    m.add("tw_steel", tube([(0, -0.06, 0.055), (0, 1.90, 0.055)], 0.038, 10))
    m.add("tw_steel", box(0.20, 0.012, 0.20, 0.003).at(0, 0.006, 0.05))
    for x in (-0.07, 0.07):
        for z in (-0.02, 0.12):
            m.add("tw_steel", tube([(x, 0.010, z), (x, 0.024, z)], 0.011, 6))
    return finish(m, {"tw_copper": lambda g: unrolled(g), "tw_steel": 0.5}, ground=0.6).save(HOME)


def unrolled(g, width=0.72, height=1.86):
    """A pad's picture goes once round it and from its foot to its top."""
    a = np.arctan2(g.p[:, 0], -g.p[:, 2] - 0.02)
    u = 0.5 + a / (2 * np.pi)
    return g.mapped(np.stack([u, 1 - g.p[:, 1] / height], -1))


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
    """What lies outside the fence: the rim of the canvas and the printed skirt down to the floor of the hall."""
    m = Model("platform")
    o = corners(APRON)
    rim = [(-0.16, 0.0), (-0.05, 0.0), (-0.014, -0.014), (0.0, -0.05), (0.0, -0.16)]
    m.add("tw_vinyl", sweep([(-x, y) for x, y in rim], np.c_[o[:, 0], 0 * o[:, 0], o[:, 1]], closed_section=False, closed_path=True, soft=70))
    for az in range(0, 360, 30):
        x = 2 * APRON * np.sin(np.pi / 12)
        m.add("tw_skirt", card(x, 1.04, nx=3, ny=2).at(0, -0.68, APRON * np.cos(np.pi / 12) - 0.012).turned("y", az))
    return finish(m, {"tw_vinyl": 0.6}, rays=0).save(HOME)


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


MODELS = {f.__name__: f for f in (canvas, fence, rail, post, gate, platform, steps)}
