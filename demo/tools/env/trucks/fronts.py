"""The faces of the trucks. Each is drawn flat (X across, Y up, Z outward), then bent onto the nose by Body.on_nose."""

from kit import *
from trucks.atlas import *

C, T, G, P, L, TL = "truck_chrome", "truck_trim", "truck_grey", "truck_paint", "truck_lens", "truck_marker"


# ---------------------------------------------------------------- pieces
def move(o, x, y):
    return np.asarray(o) + (x, y)


def mirror(o):
    return ccw(np.asarray(o) * (-1, 1))


def lens(outline, uv, dome=0.012, z=0.0):
    """A bulging lamp face cut to an outline, using one tile of a lamp picture."""
    o = ccw(outline)
    lo, hi = o.min(0), o.max(0)
    c, h = (lo + hi) / 2, (hi - lo) / 2
    xs, ys = np.linspace(lo[0], hi[0], 7)[1:-1], np.linspace(lo[1], hi[1], 7)[1:-1]
    p = np.stack(np.meshgrid(xs, ys, indexing="ij"), -1).reshape(-1, 2)
    v, f = fill(o, (), p[inside(p, o) & (edge_distance(p, o) > min(h) * 0.12)])
    q = (v - c) / h
    fn = lambda a, b: np.stack([a, b, z + dome * (1 - np.clip(((a - c[0]) / h[0]) ** 2, 0, 1)) * (1 - np.clip(((b - c[1]) / h[1]) ** 2, 0, 1))], -1)
    return oriented(
        fn(v[:, 0], v[:, 1]),
        surf_normals(fn, v[:, 0], v[:, 1], np.array([0, 0, 1.0])),
        f,
        np.stack([lerp(uv[0], uv[2], q[:, 0] / 2 + 0.5), lerp(uv[3], uv[1], q[:, 1] / 2 + 0.5)], -1),
    )


def well(outline, depth, inset=0.0, z=0.0):
    """The hole a lamp or a grille sits in: walls running back from an outline."""
    o = offset(ccw(outline), -0.0015)  # clear of the painted edge around it
    back = offset(o, -inset) if inset else o
    q, qb = np.roll(o, -1, 0), np.roll(back, -1, 0)
    na, nb = wall_normals(o)
    m = len(o)
    flat = lambda a, d: np.c_[a, np.full(m, d)]
    n = np.concatenate([flat(-na, inset / depth), flat(-nb, inset / depth), flat(-na, inset / depth), flat(-nb, inset / depth)])
    i = np.arange(m)
    t = np.concatenate([np.stack([i, m + i, 3 * m + i], -1), np.stack([i, 3 * m + i, 2 * m + i], -1)])
    return oriented(np.concatenate([flat(o, z), flat(q, z), flat(back, z - depth), flat(qb, z - depth)]), unit(n), t)


def floor(outline, z):
    """The flat bottom of a well."""
    v, f = fill(ccw(outline))
    return oriented(np.c_[v, np.full(len(v), z)], np.tile([0, 0, 1.0], (len(v), 1)), f)


def ring(outline, w, z=0.0, h=0.014):
    """A raised frame along an outline, w wide."""
    o = ccw(outline)
    return plate(offset(o, w / 2), h, min(0.004, h * 0.4), [offset(o, -w / 2)], back=False, both=False).at(0, 0, z + h / 2)


def bars(outline, count, thick, deep, upright, z=0.0, r=0.0):
    """Evenly spaced straight bars across an outline's box."""
    lo, hi = np.min(outline, 0), np.max(outline, 0)
    c, (w, h) = (lo + hi) / 2, hi - lo
    at = (np.arange(count) + 0.5) / count - 0.5
    if upright:
        return join([box(thick, h, deep, r).at(c[0] + k * w, c[1], z - deep / 2) for k in at])
    return join([box(w, thick, deep, r).at(c[0], c[1] + k * h, z - deep / 2) for k in at])


def louvres(outline, count, tall, deep, lean=20, z=0.0):
    """Horizontal slats that lean like a shutter."""
    lo, hi = np.min(outline, 0), np.max(outline, 0)
    c, (w, h) = (lo + hi) / 2, hi - lo
    return join([box(w, tall, deep, 0.003).turned("x", -lean).at(c[0], c[1] + ((k + 0.5) / count - 0.5) * h, z) for k in range(count)])


def dense(path, step):
    """The same open line with a point at least every `step`."""
    out = [path[0]]
    for a, b in zip(path[:-1], path[1:]):
        n = max(1, int(np.ceil(np.linalg.norm(b - a) / step)))
        out += [lerp(a, b, k / n) for k in range(1, n + 1)]
    return np.array(out)


def star(r, x, y):
    """The outline of a five-pointed star, point up: the maker's badge."""
    a = np.radians(np.arange(10) * 36)
    k = r * np.where(np.arange(10) % 2, 0.44, 1.0)
    return np.stack([x + k * np.sin(a), y + k * np.cos(a)], -1)


def screws(points, z):
    return [lathe([(0.0065, 0), (0.0055, 0.004), (0, 0.005)], 6).turned("x", 90).at(x, y, z) for x, y in points]


# ---------------------------------------------------------------- the space each face has to fill
class Face:
    """The front between the hood and the bumper. add() bends parts onto it."""

    def __init__(self, b):
        s = b.s
        self.b, self.low, self.high = b, s.fender_lo, s.hood_f - s.lip_h - 0.008
        self.mid, self.h = (self.low + self.high) / 2, self.high - self.low
        self.w = b.flat + s.wrap * np.pi / 2 - 0.003  # half its width, measured round the corner

    def add(self, *parts, both=False):
        for material, g in parts:
            if both:
                self.b.m.add(material, g.mirrored().bent(self._bend))
            self.b.m.add(material, g.bent(self._bend))

    def _bend(self, p):
        return self.b.on_nose(p, self.low, self.high)

    def shell(self, holes, thick=0.022, r=0.009):
        """The painted front panel with openings, with enough points to follow the bend."""
        o = resample(rect(2 * self.w, self.h, 0.022, y=self.mid), 0.05)
        xs = np.r_[np.linspace(self.b.flat, self.w, 6)[1:-1], np.linspace(0, self.b.flat, 6)]
        p = np.stack(np.meshgrid(np.r_[-xs, xs], np.linspace(self.low, self.high, 6)[1:-1], indexing="ij"), -1).reshape(-1, 2)
        ok = np.ones(len(p), bool)
        for h in holes:
            ok &= ~inside(p, h) & (edge_distance(p, ccw(h)) > 0.02)
        return P, plate(o, thick, r, holes, back=False, both=False, extra=p[ok]).at(0, 0, -thick / 2)


# ---------------------------------------------------------------- bumpers and what hangs on them
def bumper(b, section, z, w, back, material, corner=0.10):
    """A pressed-steel bumper that carries on round the corners. section: outline with x pointing forward."""
    y = b.s.bumper_y
    path = curve([(w, y, z - back), (w - 0.015, y, z - 0.05), (0, y, z), (-w + 0.015, y, z - 0.05), (-w, y, z - back)], [0, corner, 3, corner, 0], 6)
    b.m.add(material, sweep(section, path))
    return path


def pad(b, path, reach, section, up, material=T):
    """A strip that follows the bumper, up to `reach` metres from the middle."""
    b.m.add(material, sweep(section, path[np.abs(path[:, 0]) <= reach] + (0, up, 0)))


def tow_hook(x, y, z):
    return tube(curve([(x, y, z - 0.10), (x, y, z + 0.035), (x, y - 0.075, z + 0.045), (x, y - 0.085, z - 0.01)], 0.03, 4), 0.011, 7)


def shackle(b, x, y, z):
    """A welded tab with a bow shackle hanging in it."""
    b.m.add(T, box(0.022, 0.09, 0.08, 0.008).at(x, y, z))
    b.m.add(
        C,
        tube(
            curve(
                [
                    (x - 0.032, y + 0.005, z + 0.01),
                    (x - 0.034, y - 0.07, z + 0.02),
                    (x + 0.034, y - 0.07, z + 0.02),
                    (x + 0.032, y + 0.005, z + 0.01),
                ],
                0.032,
                4,
            ),
            0.010,
            6,
        ),
        rod((x - 0.045, y + 0.005, z + 0.01), (x + 0.045, y + 0.005, z + 0.01), 0.011, 6),
    )


def number_plate(b):
    """The holder. The plate itself is a small model of its own (plate_0 and so on), so that no two neighbours wear the same number."""
    x, y, z = b.s.plate[0], b.s.bumper_y + b.s.plate[1], b.s.bumper_f + b.s.plate[2]
    b.m.add(T, plate(rect(0.325, 0.172, 0.012), 0.008, 0.003).at(x, y, z - 0.003))
    b.m.add(C, *screws([(x - 0.09, y + 0.062), (x + 0.09, y + 0.062)], z + 0.004))


def marker(b, x, y, z, w=0.165, h=0.048):
    """An amber lamp let into the bumper, on both sides."""
    b.m.add(TL, plate(rect(w, h, 0.012), 0.012, 0.004).mapped_box(TAIL_AMBER).at(x, y, z), both=True)
    b.m.add(T, plate(rect(w + 0.020, h + 0.020, 0.016), 0.010, 0.003).at(x, y, z - 0.002), both=True)


def light_bar(b, w, x, y, z):
    """A strip of LED cells in a finned housing."""
    b.m.add(
        T,
        box(w + 0.02, 0.078, 0.070, 0.008).at(x, y, z - 0.036),
        *[box(0.012, 0.09, 0.06, 0).at(x + k * (w / 2 + 0.012), y, z - 0.03) for k in (1, -1)]
    )
    b.m.add(T, *[box(0.02, 0.10, 0.02, 0).at(x + k * w * 0.36, y - 0.07, z - 0.04) for k in (1, -1)])
    b.m.add(L, card(w - 0.012, 0.058, LED_ROW, max(1, int(w / 0.27))).at(x, y, z + 0.001))


# ---------------------------------------------------------------- the square-shouldered one
def square(b):
    s, f = b.s, Face(b)
    lx, ly = s.lamp
    frame = rect(0.250, f.h - 0.045, 0.022, x=lx, y=f.mid)
    grille = rect(2 * (lx - 0.150), f.h - 0.060, 0.018, y=f.mid)
    f.add(f.shell([frame, mirror(frame), grille]))
    f.add((C, ring(offset(grille, 0.004), 0.018, -0.002)), (T, well(grille, 0.10)), (T, floor(grille, -0.10)))
    f.add((G, bars(grille, 24, 0.005, 0.030, True, -0.024)), (G, bars(grille, 6, 0.006, 0.034, False, -0.020)))
    f.add((C, plate(rect(np.ptp(grille[:, 0]), 0.030, 0.006, y=f.mid), 0.022, 0.006).at(0, 0, -0.006)))
    r = 0.089
    hole = circle(r + 0.025, 28, lx, ly)
    f.add(
        (C, ring(offset(frame, 0.003), 0.015)),
        (C, plate(frame, 0.012, 0.003, [hole], back=False, both=False).at(0, 0, -0.022)),
        (C, ring(offset(hole, 0.004), 0.007, -0.019, 0.007)),
        (C, well(hole, 0.030, 0.019, -0.018)),  # a dish, wider in front
        (T, well(circle(r + 0.006, 28, lx, ly), 0.03, 0.0, -0.046)),
        both=True,
    )
    f.add((C, ring(circle(r + 0.003, 28, lx, ly), 0.010, -0.050, 0.013)), (L, lens(circle(r, 28, lx, ly), LENS_ROUND, 0.022, -0.046)), both=True)
    f.add(*[(C, g) for g in screws([(lx + 0.100, ly + 0.082), (lx - 0.095, ly - 0.082)], -0.016)], both=True)

    y, z = s.bumper_y, s.bumper_f - 0.052
    section = rounded(
        [(-0.05, -0.095), (0.030, -0.100, 0.018), (0.052, -0.035, 0.05), (0.052, 0.040, 0.04), (0.028, 0.090, 0.022), (-0.05, 0.096)], 4
    )
    path = bumper(b, section, z, b.flat + s.wrap + 0.012, 0.32, C, 0.11)
    pad(b, path, 1.0, rounded([(0.048, -0.004), (0.062, 0.000, 0.004), (0.062, 0.022, 0.004), (0.048, 0.026)], 2), 0.012)  # rubber strip
    b.m.add(T, box(0.055, 0.185, 0.040, 0.016, 1).at(0.30, y + 0.005, z + 0.060), both=True)
    marker(b, 0.58, y - 0.036, z + 0.047, 0.17, 0.042)
    number_plate(b)
    b.m.add(T, tow_hook(0.40, y - 0.10, z - 0.01), both=True)
    b.m.add(P, box(1.62, 0.13, 0.02, 0.008).turned("x", 18).at(0, s.fender_lo - 0.055, s.nose - 0.055))
    b.m.add(T, box(1.5, 0.12, 0.02, 0).turned("x", 25).at(0, y - 0.15, z - 0.12))


# ---------------------------------------------------------------- the tired nineties work truck
def work(b):
    s, f = b.s, Face(b)
    lx, ly = s.lamp
    lamp = rect(0.275, 0.150, 0.016, x=lx - 0.010, y=ly)
    blinker = rounded(
        [(lx + 0.138, ly - 0.075, 0.012), (f.w - 0.020, ly - 0.060, 0.014), (f.w - 0.020, ly + 0.060, 0.014), (lx + 0.138, ly + 0.075, 0.012)]
    )
    nest = offset(
        rounded(
            [(lx - 0.150, ly - 0.075, 0.016), (f.w - 0.018, ly - 0.062, 0.014), (f.w - 0.018, ly + 0.062, 0.014), (lx - 0.150, ly + 0.075, 0.016)]
        ),
        0.006,
    )
    grille = rect(2 * (lx - 0.180), f.h * 0.74, 0.030, y=f.mid)
    f.add(f.shell([nest, mirror(nest), grille]))
    f.add((T, well(grille, 0.09)), (T, floor(grille, -0.09)), (G, ring(offset(grille, -0.004), 0.020, -0.004)))
    f.add((G, louvres(grille, 5, 0.018, 0.040, 24, -0.026)), (T, bars(grille, 3, 0.012, 0.030, True, -0.030)))
    f.add((T, plate(rect(0.21, 0.030, 0.012, y=f.mid), 0.014, 0.004)), (C, plate(star(0.046, 0, f.mid), 0.020, 0.004).at(0, 0, 0.004)))
    f.add(
        (T, well(nest, 0.05)),
        (T, floor(nest, -0.045)),
        (C, well(offset(lamp, -0.004), 0.045, 0.014, -0.004)),
        (L, lens(lamp, LENS_RECT, 0.010, -0.006)),
        (TL, lens(blinker, TAIL_AMBER, 0.008, -0.004)),
        both=True,
    )

    y, z = s.bumper_y, s.bumper_f - 0.05
    section = rounded(
        [
            (-0.05, -0.105),
            (0.040, -0.110, 0.02),
            (0.050, -0.03, 0.03),
            (0.044, 0.02, 0.02),
            (0.050, 0.055, 0.02),
            (0.036, 0.100, 0.02),
            (-0.05, 0.104),
        ],
        4,
    )
    path = bumper(b, section, z, b.flat + s.wrap + 0.010, 0.32, C if s.chrome else T, 0.16)
    pad(b, path, 0.72, rounded([(-0.045, 0.100), (0.032, 0.100), (0.030, 0.114, 0.006), (-0.045, 0.114, 0.006)], 2), 0.0)  # step pad
    number_plate(b)
    b.m.add(T, plate(rect(0.20, 0.042, 0.018), 0.008, 0.003).at(0.42, y - 0.055, z + 0.046), tow_hook(0.44, y - 0.11, z - 0.02), both=True)
    b.m.add(T, box(1.62, 0.15, 0.02, 0).turned("x", 28).at(0, y - 0.17, z - 0.10))


# ---------------------------------------------------------------- the modern crew cab
def modern(b):
    s, f = b.s, Face(b)
    lx, ly = s.lamp
    out = f.w - 0.035
    lamp = rounded(
        [
            (lx - 0.165, ly - 0.120, 0.02),
            (lx + 0.10, ly - 0.145, 0.03),
            (out, ly - 0.040, 0.03),
            (out, ly + 0.095, 0.03),
            (lx - 0.165, ly + 0.110, 0.02),
        ]
    )
    nest = offset(lamp, 0.004)
    gx = lx - 0.200
    grille = rounded([(-gx + 0.05, f.low + 0.03, 0.05), (gx - 0.05, f.low + 0.03, 0.05), (gx, f.high - 0.050, 0.04), (-gx, f.high - 0.050, 0.04)])
    f.add(f.shell([nest, mirror(nest), grille]))
    f.add((C if s.chrome else T, ring(offset(grille, -0.004), 0.032, -0.006, 0.028)), (T, well(grille, 0.12)), (T, floor(grille, -0.12)))
    f.add((T, bars(grille, 9, 0.007, 0.022, False, -0.030)), (T, bars(grille, 22, 0.006, 0.022, True, -0.032)))
    f.add(
        (C if s.chrome else T, plate(rect(2 * gx - 0.05, 0.054, 0.012, y=f.mid + 0.02), 0.030, 0.008).at(0, 0, 0.004)),
        (T, plate(rect(0.26, 0.085, 0.025, y=f.mid + 0.02), 0.014, 0.005).at(0, 0, 0.024)),  # no badge here: any small wide one on a bar like this looks like a real maker's
    )
    signature = curve([(lx - 0.148, ly - 0.100, 0), (lx - 0.148, ly + 0.092, 0), (out - 0.03, ly + 0.078, 0)], 0.02, 3)
    f.add(
        (T, well(nest, 0.06)),
        (T, floor(nest, -0.055)),
        (L, sweep(rect(0.012, 0.014, 0.003, 1), dense(signature, 0.03), up=(0, 0, 1)).mapped_flat(*LIGHT_GUIDE).at(0, 0, -0.012)),
        both=True,
    )
    for q, lit in (((lx - 0.075, ly - 0.012), L), ((lx + 0.050, ly - 0.022), L)):
        f.add(
            (C, well(circle(0.052, 20, *q), 0.035, 0.012, -0.010)),
            (C, ring(circle(0.052, 20, *q), 0.008, -0.014, 0.010)),
            (lit, lens(circle(0.039, 20, *q), LENS_PROJECTOR, 0.018, -0.040)),
            both=True,
        )
    f.add(
        (
            TL,
            lens(
                rounded(
                    [(lx + 0.120, ly - 0.060, 0.01), (out - 0.02, ly - 0.020, 0.01), (out - 0.02, ly + 0.055, 0.01), (lx + 0.120, ly + 0.055, 0.01)]
                ),
                TAIL_AMBER,
                0.006,
                -0.026,
            ),
        ),
        both=True,
    )

    y, z = s.bumper_y, s.bumper_f - 0.05
    section = rounded([(-0.05, -0.12), (0.030, -0.125, 0.03), (0.050, -0.02, 0.05), (0.046, 0.085, 0.03), (0.020, 0.125, 0.02), (-0.05, 0.128)], 4)
    bumper(b, section, z, b.flat + s.wrap + 0.014, 0.36, C if s.chrome else P, 0.20)
    b.m.add(
        T,
        plate(rounded([(-0.46, -0.05, 0.02), (0.46, -0.05, 0.02), (0.40, 0.045, 0.02), (-0.40, 0.045, 0.02)]), 0.02, 0.006).at(
            0, y - 0.045, z + 0.044
        ),
    )
    number_plate(b)
    b.m.add(
        T,
        tow_hook(0.53, y - 0.03, z + 0.05),
        plate(rounded([(-0.09, -0.045, 0.015), (0.09, -0.055, 0.015), (0.08, 0.05, 0.015), (-0.09, 0.05, 0.015)]), 0.014, 0.005).at(
            0.74, y - 0.01, z + 0.026
        ),
        both=True,
    )
    b.m.add(L, lens(circle(0.034, 14), LENS_PROJECTOR, 0.008).at(0.74, y - 0.01, z + 0.036), both=True)
    b.m.add(T, box(1.70, 0.16, 0.03, 0.01).turned("x", 22).at(0, y - 0.18, z - 0.06))


# ---------------------------------------------------------------- the lifted one
def lifted(b):
    s, f = b.s, Face(b)
    lx, ly = s.lamp
    out = f.w - 0.030
    lamp = rounded(
        [(lx - 0.140, f.low + 0.035, 0.018), (out, f.low + 0.035, 0.018), (out, f.high - 0.030, 0.018), (lx - 0.140, f.high - 0.030, 0.018)]
    )
    nest = offset(lamp, 0.004)
    gx = lx - 0.165
    grille = rounded([(-gx, f.low + 0.030, 0.02), (gx, f.low + 0.030, 0.02), (gx, f.high - 0.030, 0.02), (-gx, f.high - 0.030, 0.02)])
    f.add(f.shell([nest, mirror(nest), grille]))
    f.add(
        (T, well(grille, 0.12)),
        (T, floor(grille, -0.12)),
        (G, bars(grille, 9, 0.007, 0.020, False, -0.032)),
        (T, bars(grille, 24, 0.006, 0.020, True, -0.036)),
        (G, ring(offset(grille, -0.003), 0.012, -0.003)),
    )
    f.add(
        (P, plate(rect(2 * gx + 0.02, 0.050, 0.008, y=f.mid), 0.030, 0.008).at(0, 0, -0.006)),
        (P, plate(rect(0.055, f.h - 0.05, 0.008, y=f.mid), 0.030, 0.008).at(0, 0, -0.006)),
    )
    f.add((T, well(nest, 0.06)), (T, floor(nest, -0.055)), both=True)
    tall = f.h - 0.065
    cx = float(np.mean(lamp[:, 0])) - 0.02
    for lit, picture, up, h in ((L, LENS_RECT, 0.70, 0.46), (TL, TAIL_AMBER, 0.25, 0.32)):
        o = rect(0.185, tall * h, 0.012, x=cx, y=f.low + 0.035 + tall * up)
        f.add(
            (C, well(offset(o, 0.010), 0.03, 0.010, -0.008)),
            (C, ring(offset(o, 0.010), 0.008, -0.010, 0.008)),
            (lit, lens(o, picture, 0.006, -0.034)),
            both=True,
        )
    x0, x1 = cx + 0.185 / 2 + 0.022, out - 0.014  # side marker between the lamps and the fender
    o = rect(x1 - x0, tall - 0.012, 0.012, x=(x0 + x1) / 2, y=f.low + 0.035 + tall / 2)
    f.add((T, ring(offset(o, 0.007), 0.007, -0.012, 0.008)), (TL, lens(o, TAIL_AMBER, 0.006, -0.026)), both=True)

    # A bumper folded out of plate steel, with a winch looking out of it, a hoop and a light bar.
    y, z, w = s.bumper_y, s.bumper_f - 0.10, b.flat + s.wrap
    low, high = [(-0.05, -0.135), (0.030, -0.135, 0.008), (0.100, -0.062, 0.010)], [(0.100, 0.072, 0.010), (0.040, 0.140, 0.008), (-0.05, 0.140)]
    wing = [(w + 0.015, y, z - 0.165), (0.605, y, z - 0.014), (0.560, y, z), (0.330, y, z)]
    b.m.add(T, sweep(rounded(low + high, 3), wing), both=True)
    for part in ([*low, (0.100, -0.048, 0.004), (-0.05, -0.048)], [(-0.05, 0.062), (0.100, 0.062, 0.004), *high]):  # above and below the winch
        b.m.add(T, sweep(rounded(part, 3), [(0.330, y, z), (-0.330, y, z)]))
    b.m.add(G, plate(rect(1.10, 0.012, 0.004), 0.010, 0.003).at(0, y + 0.0715, z + 0.099), plate(rect(0.50, 0.030, 0.006), 0.006, 0.002).turned("x", -40).at(0, y + 0.108, z + 0.076))
    bolts = [(0.40, 0.045), (0.40, -0.035), (0.53, 0.045), (0.53, -0.035)]
    b.m.add(G, *[lathe([(0.013, 0), (0.013, 0.006), (0.009, 0.009), (0, 0.009)], 6, 30).turned("x", 90).at(x, y + up, z + 0.099) for x, up in bolts], both=True)
    b.m.add(T, box(0.012, 0.155, 0.075, 0.004).at(0.615, y + 0.005, z + 0.012), both=True)  # a rib where the wing folds back
    drum = [(0.0, -0.17), (0.055, -0.17), (0.055, -0.155), (0.034, -0.150)]
    for k in range(12):  # the turns of the cable
        drum += [(0.040, -0.150 + 0.025 * k + 0.0125), (0.034, -0.150 + 0.025 * (k + 1))]
    drum += [(0.055, 0.155), (0.055, 0.17), (0.0, 0.17)]
    b.m.add(G, lathe(drum, 14, 50).turned("z", 90).at(0, y + 0.007, z + 0.010))
    b.m.add(
        T,
        box(0.62, 0.10, 0.06, 0.006).at(0, y + 0.007, z - 0.05),
        box(0.125, 0.088, 0.10, 0.015, 1).at(0.255, y + 0.007, z + 0.02),
        box(0.085, 0.088, 0.10, 0.015, 1).at(-0.245, y + 0.007, z + 0.02),
    )
    b.m.add(C, plate(rect(0.25, 0.066, 0.02), 0.014, 0.004, [rect(0.17, 0.026, 0.012)]).at(0, y + 0.007, z + 0.108))
    shackle(b, 0.47, y - 0.06, z + 0.125)
    shackle(b, -0.47, y - 0.06, z + 0.125)
    rope = curve([(0.05, y + 0.007, z + 0.085), (0.07, y + 0.004, z + 0.122), (0.30, y - 0.030, z + 0.124), (0.415, y - 0.100, z + 0.142)], 0.03, 4)
    b.m.add(G, tube(rope, 0.0055, 5))  # the cable, hooked into a shackle so that it does not rattle
    b.m.add("truck_flag", tube(curve([(0.408, y - 0.096, z + 0.142), (0.440, y - 0.118, z + 0.146), (0.470, y - 0.150, z + 0.146), (0.488, y - 0.122, z + 0.146)], 0.02, 4), 0.009, 7))
    b.m.add(
        G,
        tube(
            curve([(0.50, y + 0.12, z + 0.03), (0.46, y + 0.40, z + 0.06), (-0.46, y + 0.40, z + 0.06), (-0.50, y + 0.12, z + 0.03)], 0.10, 5),
            0.024,
            8,
        ),
    )
    light_bar(b, 0.62, 0, y + 0.20, z + 0.075)
    number_plate(b)
    b.m.add(T, box(1.3, 0.02, 0.45, 0).turned("x", -20).at(0, y - 0.17, z - 0.22))


# ---------------------------------------------------------------- the little old water truck
def small(b):
    s, f = b.s, Face(b)
    lx, ly = s.lamp
    nest, lamp = rect(0.215, 0.150, 0.014, x=lx, y=ly), rect(0.172, 0.112, 0.012, x=lx, y=ly)
    grille = rect(2 * (lx - 0.135), f.h - 0.09, 0.014, y=f.mid)
    f.add(f.shell([nest, mirror(nest), grille], 0.020, 0.007))
    f.add((T, well(grille, 0.08)), (T, floor(grille, -0.08)), (G, ring(offset(grille, -0.003), 0.014, -0.004)))
    f.add((G, louvres(grille, 5, 0.014, 0.032, 18, -0.024)), (T, bars(grille, 9, 0.007, 0.024, True, -0.030)))
    f.add(
        (T, plate(nest, 0.012, 0.003, [lamp], back=False, both=False).at(0, 0, -0.012)),
        (C, well(lamp, 0.03, 0.006, -0.008)),
        (L, lens(offset(lamp, -0.004), LENS_RECT, 0.010, -0.018)),
        both=True,
    )

    y, z, w = s.bumper_y, s.bumper_f - 0.04, b.flat + s.wrap + 0.008
    section = rounded([(-0.03, -0.062), (0.030, -0.062, 0.014), (0.040, 0.0, 0.03), (0.030, 0.062, 0.014), (-0.03, 0.062)], 4)
    bumper(b, section, z, w, 0.22, C, 0.07)
    b.m.add(T, box(0.10, 0.128, 0.10, 0.02, 1).at(w - 0.045, y, z - 0.005), both=True)
    marker(b, 0.50, y, z + 0.036, 0.15, 0.042)
    number_plate(b)
    b.m.add(T, box(1.20, 0.13, 0.02, 0).turned("x", 26).at(0, y - 0.12, z - 0.08))
    b.m.add(P, box(1.3, 0.09, 0.02, 0.008).turned("x", 14).at(0, s.fender_lo - 0.04, s.nose - 0.04))
