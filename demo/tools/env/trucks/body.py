"""The sheet metal every pickup in the lot shares: a side, a top and a cab described by smooth functions, then cut into panels.

A truck is a Spec (see fleet.py): plain numbers in metres. The nose points along +Z, the driver sits on the +X side, the ground is
y = 0 and z = 0 is halfway between the axles.
"""

from scipy.interpolate import PchipInterpolator
from kit import *
from place.atlas import sign, sign_size

SEAM = 0.003  # half the gap between two panels


class Body:
    def __init__(self, s, model):
        self.s, self.m = s, model
        y, x = np.array(sorted(s.flank)).T
        self._flank = PchipInterpolator(y, x, extrapolate=True)
        self.arch_f, self.arch_r = (s.axle_f, s.arch_y), (s.axle_r, s.arch_y)
        self.flat = float(self.half(s.nose - s.wrap, s.lamp[1])) - s.wrap  # the front runs straight this far from the middle, then turns the corner
        self.turn = s.nose - s.bow - s.wrap  # where along the side that corner starts

    # ------------------------------------------------------------ the surfaces
    def arch_metric(self, z, y, c):
        """1 on the rim of a wheel arch, bigger outside it."""
        s = self.s
        n = s.arch_n
        return (np.abs((z - c[0]) / s.arch_w) ** n + np.abs((y - c[1]) / s.arch_h) ** n) ** (1 / n)

    def half(self, z, y):
        """Half width of the truck at a height and a place along it."""
        s = self.s
        z, y = np.asarray(z, float), np.asarray(y, float)
        x = self._flank(np.clip(y, s.flank_lo, s.flank_hi))
        t = np.clip((z - s.taper_z) / (s.nose - s.taper_z), 0, 1)
        x = x - s.taper * t**s.taper_p
        t = np.clip((s.bed_f - 0.6 - z) / (s.bed_f - 0.6 - s.bed_r), 0, 1)
        x = x - s.tail_taper * t**2
        for c in (self.arch_f, self.arch_r):
            x = x + s.flare * smooth(1 + s.flare_w, 1.0, self.arch_metric(z, y, c)) * smooth(c[1] - 0.12, c[1] + 0.05, y)
        for yc, amp, w in s.lines:
            x = x + amp * np.exp(-np.sqrt(((y - yc) / w) ** 2 + 0.02)) * smooth(s.nose, s.nose - 0.25, z)
        return x + self.dents(z, y)

    def dents(self, z, y):
        s = self.s
        d = np.zeros(np.broadcast(z, y).shape)
        if s.wavy:
            d = d + s.wavy * (
                np.sin(z * 5.1 + 1.3 * np.sin(y * 7)) * np.sin(y * 9.7 + z * 1.7 + s.seed) + 0.6 * np.sin(z * 11.3 + s.seed * 2) * np.sin(y * 6.1)
            )
        for zc, yc, r, depth in s.dents:
            d = d - depth * np.exp(-((z - zc) ** 2 + (y - yc) ** 2) / (r * r))
        return d

    def plan(self, x):
        """How far the front edge lies behind the tip of the nose, x metres from the middle: a slight bow, then a round corner."""
        s, x = self.s, np.abs(x)
        f = np.clip((x - self.flat) / s.wrap, 0, 1)
        return -s.bow * np.minimum(x / self.flat, 1) ** 2 - s.wrap * (1 - np.sqrt(1 - f * f))

    def crown(self, x, z):
        """Height of the hood and the fender tops before their edges roll over."""
        s, x, z = self.s, np.abs(np.asarray(x, float)), np.asarray(z, float)
        t = np.clip((z - s.cowl) / (s.nose - s.cowl), -0.2, 1.2)
        return lerp(s.hood_c, s.hood_f, t) + s.hood_bow * 4 * t * (1 - t) - s.hood_crown * (x / s.hood_half) ** 2 + s.bulge(x, t)

    def top(self, x, z):
        """The same with the front edge rolling down onto the face."""
        s = self.s
        k = np.clip((np.asarray(z, float) - s.nose - self.plan(x)) / s.lip_l + 1, 0, 1)
        return self.crown(x, z) - s.lip_h * (1 - np.sqrt(np.maximum(1 - k * k, 0)))

    def hood(self, a, b):
        """a: across, b: along. Lines of equal b follow the curved front edge."""
        s = self.s
        z = b + self.plan(a) * np.clip((b - s.cowl) / (s.nose - s.cowl), 0, 1)
        return np.stack([np.asarray(a, float), self.top(a, z), z], -1)

    def hood_side(self, b):
        """Half width of the hood."""
        s = self.s
        return lerp(s.hood_half, s.hood_front_half, np.clip((b - s.cowl) / (s.nose - s.cowl), 0, 1) ** 1.5)

    def roll(self, t, f):
        """The edge that rolls the top of the truck over onto its sides and its face, followed from the door to the hood.
        t below 0: metres along the side, up to the corner; 0 to 1: round the corner; above 1: metres in along the front.
        f: 0 where the side or the face starts, 1 where the top starts."""
        s = self.s
        t, f = np.asarray(t, float), np.asarray(f, float)
        a = np.clip(1 - t, 0, 1) * np.pi / 2  # which way it faces: 90 degrees is sideways, 0 forward
        side = smooth(0, np.pi / 2, a)
        reach, drop = lerp(s.lip_l, s.shoulder, side), lerp(s.lip_h, s.shoulder, side)
        front = np.maximum(t - 1, 0)
        z = s.nose - s.bow * np.minimum((self.flat - front) / self.flat, 1) ** 2 - s.wrap * (1 - np.cos(a)) + np.minimum(t, 0)
        y = np.full(t.shape, s.hood_f - s.shoulder)
        for _ in range(3):
            w = self.half(z, y)
            tilt = lerp(0, np.arctan((w - self.half(z, y + 0.02)) / 0.02), side)  # the flank already leans in a little there
            y = self.crown(w - reach, z) - drop * (1 - np.sin(tilt))
        g = lerp(tilt, np.pi / 2, f)
        back = reach * (np.cos(tilt) - np.cos(g))
        x, z = self.flat + (w - self.flat) * np.sin(a) - front - np.sin(a) * back, z - np.cos(a) * back
        return np.stack([x, self.crown(x, z) - drop * (1 - np.sin(g)), z], -1)

    def cut(self, u):
        """Height of the line between the face and the metal above it, u metres round the face from the middle."""
        u = np.asarray(u, float)
        t = np.where(u > self.flat, 1 - (u - self.flat) / (self.s.wrap * np.pi / 2), 1 + self.flat - u)
        return self.roll(np.clip(t, 0, None), np.zeros(u.shape))[..., 1]

    def fender(self, a, b):
        """The side of the truck in front of the door. b runs up to `brim`, which lands exactly on the rolled edge."""
        a, b = np.asarray(a, float), np.asarray(b, float)
        low = self.brim - 0.15
        y = np.where(b > low, low + (b - low) * (self.roll(np.minimum(a - self.turn, 0), np.zeros(a.shape))[..., 1] - low) / (self.brim - low), b)
        return np.stack([self.half(a, y), y, a], -1)

    def on_nose(self, p, y0, y1):
        """Bend a face drawn flat (X across, Y up, Z outward) onto the nose: flush with the fenders, its top edge right under the hood."""
        s, (x, y, z) = self.s, p.T
        sign, u = np.sign(x), np.abs(x)
        arc = np.clip((u - self.flat) / s.wrap, 0, None)
        across = np.where(u > self.flat, self.flat + (s.wrap + z) * np.sin(arc), u)
        back = np.where(u > self.flat, (s.wrap + z) * np.cos(arc) - s.wrap, z) - s.bow * np.minimum(u / self.flat, 1) ** 2
        y = y + np.clip((y - y0) / (y1 - y0), 0, 1.2) ** 2 * (self.cut(u) - 0.007 - y1)
        side = (self.half(s.nose + back, y) - self.flat) / s.wrap
        across = np.where(u > self.flat, self.flat + (across - self.flat) * side, across)
        return np.stack([sign * across, y, s.nose + back + s.rake * (y1 - y) * np.cos(np.minimum(arc, np.pi / 2))], -1)

    def bedside(self, a, b):
        s = self.s
        r = s.rail_r
        a, b = np.asarray(a, float), np.asarray(b, float)
        ys = s.rail - r
        f = np.clip((b - ys) / r, 0, np.pi / 2)
        over = np.maximum(b - ys - r * np.pi / 2, 0)
        return np.stack([self.half(a, np.minimum(b, ys)) - r * (1 - np.cos(f)) - over, np.where(b <= ys, b, ys + r * np.sin(f)), a], -1)

    def flat_side(self, a, b):
        return np.stack([self.half(a, b), np.asarray(b, float), np.asarray(a, float)], -1)

    def glasshouse(self, a, b, out=0.0):
        """The side of the cab above the window sill."""
        s = self.s
        t = (np.asarray(b, float) - s.belt) / (s.roof_edge - s.belt)
        return np.stack(
            [
                lerp(s.half_sill, s.half_roof, t)
                + 0.018 * 4 * t * (1 - t) * (t < 1)
                + out
                - s.cab_plan * ((a - s.door_f) / (s.cab_r - s.door_f)) ** 2,
                np.asarray(b, float),
                np.asarray(a, float),
            ],
            -1,
        )

    def windshield(self, a, b, out=0.0):
        """a: across, in metres at the base; b: 0 at the base to 1 at the roof."""
        s = self.s
        b = np.asarray(b, float)
        u = np.asarray(a, float) / s.half_sill
        w = lerp(s.half_sill, s.half_roof, b)
        z0, z1 = s.cowl - s.ws_gap - s.ws_bow * u * u, s.ws_top - s.ws_bow * 0.75 * u * u
        return np.stack([u * w, lerp(s.ws_base, s.roof_edge, b) + out * 0.6, lerp(z0, z1, b) + 0.02 * 4 * b * (1 - b) + out], -1)

    def roof(self, a, b):
        s = self.s
        u = np.abs(np.asarray(a, float)) / s.half_roof
        mid, hl = (s.ws_top + s.roof_r) / 2, (s.ws_top - s.roof_r) / 2
        v = np.abs(np.asarray(b, float) - mid) / hl
        return np.stack(
            [
                np.asarray(a, float),
                s.roof_edge + (s.roof - s.roof_edge) * np.maximum(1 - u**3, 0) ** 0.8 * np.maximum(1 - 0.75 * v**4, 0),
                np.asarray(b, float),
            ],
            -1,
        )

    def rake(self, z, b):
        """The back of the cab leans forward above the belt line, so that it meets the rear edge of the roof."""
        s = self.s
        k = np.clip((b - s.belt) / (s.roof_edge - s.belt), 0, 1) * (s.roof_r + 0.012 - s.cab_r) / (s.door_end - s.cab_r)
        return z + (s.door_end - z) * k

    def corner(self, a, b):
        """Behind the door and round onto the back of the cab. a: distance from the door backwards; b: height."""
        s = self.s
        r = 0.055
        a, b = np.asarray(a, float), np.asarray(b, float)
        L = s.door_end - s.cab_r - r
        f = np.clip((a - L) / r, 0, np.pi / 2)
        over = np.maximum(a - L - r * np.pi / 2, 0)
        t = smooth(s.belt - 0.05, s.belt + 0.07, b)
        x = lerp(
            self.half(np.full_like(a, s.cab_r + r), np.minimum(b, s.belt)),
            self.glasshouse(np.maximum(s.door_end - a, s.cab_r), np.maximum(b, s.belt))[..., 0],
            t,
        )
        z = np.where(a < L, s.door_end - a, s.cab_r + r - r * np.sin(f))
        return np.stack([x - r * (1 - np.cos(f)) - over, b, self.rake(z, b)], -1)

    def back(self, a, b):
        b = np.asarray(b, float)
        return np.stack([np.asarray(a, float), b, self.rake(np.full(np.shape(b), self.s.cab_r), b)], -1)

    def decal(self, name, w, up=0.0):
        """A sign from signs.jpg on both front doors, following the metal. w: its width; up: how far above the middle of the door."""
        s = self.s
        r, (pw, ph) = sign(name), sign_size(name)
        h = w * ph / pw
        A, B = np.meshgrid(np.linspace(-0.5, 0.5, 7), np.linspace(0.5, -0.5, 4), indexing="ij")
        a, b = A.ravel(), B.ravel()
        uv = np.stack([lerp(r[0], r[2], a + 0.5), lerp(r[1], r[3], 0.5 - b)], -1)
        for side in (1, -1):
            p = self.flat_side((s.door_f + s.door_r) / 2 - side * a * w, (s.rocker + s.belt) / 2 + up + b * h) + (0.003, 0, 0)
            self.m.add("signs", oriented(p * (side, 1, 1), np.tile([side, 0.0, 0.0], (len(p), 1)), quads(7, 4), uv))

    # ------------------------------------------------------------ outlines
    def arch_line(self, c, y0, grow=1.0, n=22):
        """Wheel-arch points from the front foot over the top to the rear foot, starting and ending at height y0."""
        s = self.s
        k = 2 / s.arch_n
        a0 = np.arcsin(np.clip(np.abs((y0 - c[1]) / (s.arch_h * grow)), 0, 1) ** (1 / k)) * np.sign(y0 - c[1])
        a = np.linspace(a0, np.pi - a0, n)
        cs, sn = np.cos(a), np.sin(a)
        return np.stack([c[0] + s.arch_w * grow * np.sign(cs) * np.abs(cs) ** k, c[1] + s.arch_h * grow * np.sign(sn) * np.abs(sn) ** k], -1)

    # ------------------------------------------------------------ building
    def front_clip(self):
        """Two fenders and the hood."""
        s, m = self.s, self.m
        P = "truck_paint"
        # The side of the fender, up to where it starts to roll over.
        self.brim = brim = s.hood_f - s.shoulder
        arch = [tuple(q) for q in self.arch_line(self.arch_f, s.rocker, n=18) if q[1] >= s.fender_low or q[0] < s.axle_f]
        o = [(s.door_f, s.rocker), (s.door_f, brim), (self.turn, brim), (self.turn, s.fender_low)] + arch
        m.add(
            P,
            panel(np.array(o), self.fender, (1, 0.35, 0), step=0.12, r=0.005, depth=0.022, gap=SEAM, rows=s.rows, open=lambda a, b: b > brim - 1e-4),
            both=True,
        )

        # The rolled edge, then the flat top between it and the hood.
        tuck = SEAM + 0.005
        end = 1 + self.flat - s.hood_front_half - tuck
        ts = np.r_[np.linspace(s.door_f + tuck - self.turn, 0, 9), np.linspace(0, 1, 8)[1:], np.linspace(1, end, 3)[1:]]
        fs = np.array([-0.03, 0.2, 0.4, 0.6, 0.8, 1.0])  # starts just behind the edge of the side, so no light gets through
        m.add(P, grid(self.roll, ts, fs, (0.6, 1, 0.5)), both=True)
        top = lambda x, z: np.stack([x, self.crown(x, z), z], -1)
        edge = self.roll(ts, np.ones(len(ts)))[:, [0, 2]]
        zs = np.linspace(edge[-1, 1], edge[0, 1], 9)
        seam = np.stack([[self._hood_edge(z) + tuck for z in zs], zs], -1)
        seam[0] = edge[-1]
        o = np.concatenate([edge, seam[1:]])
        q = np.stack(np.meshgrid(np.arange(0.4, 1.1, 0.07), np.arange(s.door_f, s.nose, 0.13), indexing="ij"), -1).reshape(-1, 2)
        v, f = fill(o, (), q[inside(q, o) & (edge_distance(q, o) > 0.03)])
        up = lambda q: surf_normals(top, q[:, 0], q[:, 1], np.array([0, 1.0, 0]))
        m.add(P, oriented(top(v[:, 0], v[:, 1]), up(v), f), both=True)
        # Hems: along the hood, at the door, and over the headlights.
        lip = lambda t, f: (self.roll(t, f), surf_normals(self.roll, t, f, np.array([0.6, 1, 0.5])))
        back = lambda a, b: tuple(np.concatenate(k) for k in zip(a, b))
        m.add(P, hem_line(*back(lip(np.full(6, ts[-1]), fs), (top(*seam[1:].T), up(seam[1:]))), -1, 0.005, 0.022), both=True)
        m.add(P, hem_line(*back(lip(np.full(6, ts[0]), fs), (top(*seam[-1:].T), up(seam[-1:]))), 1, 0.005, 0.022), both=True)
        t = ts[ts >= 0]
        m.add(P, hem_line(*lip(t, np.full(len(t), fs[0])), 1, 0.004, 0.025), both=True)

        across, along = np.linspace(-1, 1, 11), np.linspace(s.cowl + 0.02, s.nose - 0.003, 9)
        o = [(x * s.hood_front_half, s.nose - 0.003) for x in across] + [(self.hood_side(q), q) for q in along[::-1][1:-1]]
        o += [(x * s.hood_half, s.cowl + 0.02 - s.ws_bow * 0.6 * x * x) for x in across[::-1]] + [(-self.hood_side(q), q) for q in along[1:-1]]
        lips = [s.nose - s.lip_l * f for f in (0.05, 0.15, 0.35, 0.65, 1.0)]
        m.add(
            P,
            panel(
                np.array(o),
                self.hood,
                (0, 1, 0.2),
                step=0.13,
                r=0.005,
                depth=0.03,
                gap=SEAM,
                rows=lips,
                cols=[c * k for c in s.hood_cols for k in (-1, 1)],
            ),
        )
        # A dark liner under the seams. Its edges turn up against the fenders, so that nothing shines through from below.
        edges = np.vectorize(self._hood_edge)

        def liner(a, q):
            x = np.clip(a, -1, 1) * (edges(q) + 0.025) + np.where(np.abs(a) > 1, 0.020 * np.sign(a), 0)
            return np.stack([x, self.crown(x, q) - np.where(np.abs(a) > 1, 0.004, 0.045), q], -1)

        m.add("truck_trim", grid(liner, [-2, -1, -0.6, -0.2, 0.2, 0.6, 1, 2], np.linspace(s.cowl - 0.05, s.nose - 0.10 - s.bow, 6), (0, 1, 0)))

    def _hood_edge(self, z):
        """Half width of the hood at a true place along the truck."""
        s, b = self.s, z
        for _ in range(4):
            b = z - float(self.plan(self.hood_side(b))) * np.clip((b - s.cowl) / (s.nose - s.cowl), 0, 1)
        return float(self.hood_side(b))

    def cab(self):
        s, m = self.s, self.m
        P = "truck_paint"
        doors = [(s.door_f, s.door_r)] + ([(s.door_r, s.door2_r)] if s.door2_r is not None else [])
        for i, (zf, zr) in enumerate(doors):
            o = [(zr, s.rocker, 0.03), (zf, s.rocker, 0.03), (zf, s.belt, 0.015), (zr, s.belt, 0.015)]
            if i:
                a = self.arch_line(self.arch_r, s.rocker, 1.06)
                keep = [tuple(q) + (0,) for q in a if q[0] > zr and q[1] < s.belt]
                o = [(zf, s.rocker, 0.03), (zf, s.belt, 0.015), (zr, s.belt, 0.015)] + (
                    [(zr, keep[-1][1], 0)] + keep[::-1] if keep else [(zr, s.rocker, 0.03)]
                )
            m.add(P, panel(rounded(o), self.flat_side, (1, 0, 0), step=0.15, r=0.009, depth=0.022, gap=SEAM, rows=s.rows), both=True)
            self._window(zf, zr, i)
        for z in [d[0] for d in doors]:
            m.add(
                "truck_trim", box(0.03, 0.07, 0.05, 0.008).at(float(self.half(z - 0.03, s.rocker + 0.2)) - 0.05, s.rocker + 0.2, z - 0.03), both=True
            )
        # Behind the door, round the corner, the back wall and its window.
        L = s.door_end - s.cab_r - 0.055 + 0.055 * np.pi / 2
        o = rounded([(0, s.rocker), (L + 0.09, s.rocker), (L + 0.09, s.roof_edge - 0.012), (0, s.roof_edge - 0.012)])
        m.add(
            P,
            lined(
                panel(
                    o,
                    self.corner,
                    (1, 0, -0.6),
                    step=0.16,
                    r=0.005,
                    depth=0.02,
                    gap=SEAM,
                    cols=[L - 0.0864 + k * 0.0288 for k in range(4)],
                    rows=[s.belt - 0.05 + 0.04 * k for k in range(4)],
                )
            ),
            both=True,
        )
        w = s.half_roof - 0.055
        hole = rounded(
            [
                (-w + 0.10, s.belt + 0.07, 0.05),
                (w - 0.10, s.belt + 0.07, 0.05),
                (w - 0.13, s.roof_edge - 0.10, 0.05),
                (-w + 0.13, s.roof_edge - 0.10, 0.05),
            ]
        )
        # The back wall fits between the two corners and runs up under the roof.
        ys = np.array([s.rocker, *(s.belt + np.array([-0.05, -0.02, 0.01, 0.04, 0.07])), (s.belt + s.roof_edge) / 2, s.roof_edge - 0.012])
        side = np.stack([self.corner(np.full(len(ys), L + 0.088), ys)[:, 0], ys], -1)
        xt = np.linspace(side[-1, 0], -side[-1, 0], 9)[1:-1]
        top = np.stack([xt, self.roof(xt, np.full(len(xt), s.roof_r))[:, 1] - 0.018], -1)
        m.add(
            P,
            lined(
                panel(
                    np.vstack([side, top, (side * (-1, 1))[::-1]]),
                    self.back,
                    (0, 0, -1),
                    holes=[hole],
                    step=0.2,
                    r=0.004,
                    depth=0.03,
                    rows=[s.roof_edge - 0.045, s.roof_edge - 0.015],
                )
            ),
        )
        m.add("truck_trim", self._seal(hole, self.back, (0, 0, -1), 0.012))
        v, f = fill(hole)
        uv = np.stack([v[:, 0] / (2 * w) + 0.5, (s.roof_edge - v[:, 1]) / (s.roof_edge - s.belt)], -1)
        m.add(s.glass, oriented(self.back(v[:, 0], v[:, 1]) + (0, 0, 0.012), np.tile([0, 0, -1.0], (len(v), 1)), f, uv_glass(uv, side=True)))
        # Roof, and the frame around the windshield.
        xs = np.linspace(-1, 1, 11)
        wr = s.half_roof
        o = [(x * wr, s.ws_top - s.ws_bow * 0.75 * x * x) for x in xs] + [(x * wr, s.roof_r + 0.03 * x * x) for x in xs[::-1]]
        m.add(
            P,
            panel(
                np.array(o),
                self.roof,
                (0, 1, 0),
                step=0.18,
                r=0.014,
                depth=0.03,
                cols=[k * wr * q for k in (-1, 1) for q in (0.8, 0.92)],
                rows=[s.ws_top - 0.05, s.roof_r + 0.05],
            ),
        )
        g = s.half_sill
        W = lambda a, b: self.windshield(a, b, 0.006)
        L = np.hypot(s.roof_edge - s.ws_base, s.cowl - s.ws_top)
        e = 0.052
        k = lambda a, b: W(a, b / L)
        outer = rounded([(-g, 0), (g, 0), (g, L), (-g, L)])
        hole = rounded([(-g + e, e * 0.6, 0.06), (g - e, e * 0.6, 0.06), (g - e * 1.15, L - e, 0.07), (-g + e * 1.15, L - e, 0.07)])
        m.add(P, lined(panel(outer, k, (0, 0.5, 1), holes=[hole], step=0.17, r=0.012, depth=0.045)))
        G = lambda a, b: self.windshield(a, b / L, -0.004)
        m.add("truck_trim", self._seal(hole, k, (0, 0.5, 1), 0.017))
        inner = inset_points(hole, 0.19)
        v, f = fill(hole, (), inner)
        uv = np.stack([(v[:, 0] + g) / (2 * g), 1 - v[:, 1] / L], -1)
        m.add(s.glass, oriented(G(v[:, 0], v[:, 1]), surf_normals(G, v[:, 0], v[:, 1], np.array([0, 0.5, 1.0])), f, uv_glass(uv)))
        # Rocker sills and the cowl.
        z0, z1 = s.cab_r + 0.02, s.door_f
        m.add(
            "truck_trim",
            box(0.10, 0.10, z1 - z0, 0.02).at(float(self.half((z0 + z1) / 2, s.rocker)) - 0.075, s.rocker - 0.03, (z0 + z1) / 2),
            both=True,
        )
        m.add(
            "truck_trim",
            grid(
                lambda a, b: np.stack(
                    [a, s.ws_base - 0.02 + 0.012 - 0.01 * (a / g) ** 2 + (b - (s.cowl - s.ws_gap)) * (-0.05), b - s.ws_bow * 0.6 * (a / g) ** 2], -1
                ),
                np.linspace(-g, g, 9),
                np.linspace(s.cowl - s.ws_gap - 0.02, s.cowl + 0.03, 3),
                (0, 1, 0),
            ),
        )
        self._wipers(L, G, g)

    def _window(self, zf, zr, i):
        """Door frame, seal and glass above the sill."""
        s, m = self.s, self.m
        a0, a1 = s.cowl - s.ws_gap - s.ws_bow, s.ws_top - s.ws_bow * 0.75
        top = s.roof_edge - 0.012
        line = lambda y: lerp(a0, a1, (y - s.ws_base) / (s.roof_edge - s.ws_base)) - 0.016
        front = (
            [(line(s.belt - 0.01), s.belt - 0.01, 0), (line(top), top, 0.05)] if i == 0 else [(zf - 0.004, s.belt - 0.01, 0), (zf - 0.004, top, 0.03)]
        )
        back = [(zr + 0.004, top, 0.04), (zr + 0.004, s.belt - 0.01, 0)]
        o = rounded(front + back)
        e = 0.042
        fi = (
            [(line(s.belt + 0.012) - e * 1.25, s.belt + 0.012, 0.02), (line(top - e) - e * 1.1, top - e, 0.05)]
            if i == 0
            else [(zf - e, s.belt + 0.012, 0.02), (zf - e, top - e, 0.04)]
        )
        hole = rounded(fi + [(zr + e + 0.01, top - e, 0.05), (zr + e + 0.01, s.belt + 0.012, 0.02)])
        g = lambda a, b: self.glasshouse(a, b, 0.0)
        m.add("truck_paint", lined(panel(o, g, (1, 0.2, 0), holes=[hole], step=0.18, r=0.007, depth=0.035)), both=True)
        m.add("truck_trim", self._seal(hole, g, (1, 0.2, 0), 0.010), both=True)
        q = lambda a, b: self.glasshouse(a, b, -0.014)
        v, f = fill(hole, (), inset_points(hole, 0.2))
        uv = np.stack([(v[:, 0] - v[:, 0].min()) / 1.2, (v[:, 1].max() - v[:, 1]) / 0.8], -1)
        glass = oriented(q(v[:, 0], v[:, 1]), surf_normals(q, v[:, 0], v[:, 1], np.array([1, 0.2, 0])), f, uv_glass(uv, True))
        m.add(s.glass, glass)
        if i == 0 and s.window:  # the front passenger's glass is a model of its own, so that the game can wind it down
            self.passenger_glass = glass.mirrored()
        else:
            m.add(s.glass, glass.mirrored())
        z = np.linspace(zf - 0.01, zr + 0.01, 9)
        m.add(
            "truck_chrome" if s.chrome else "truck_trim",
            sweep(rect(0.012, 0.016, 0.004, 1), np.stack([self.half(z, np.full(9, s.belt)) - 0.014, np.full(9, s.belt + 0.004), z], -1)),
            both=True,
        )

    def _seal(self, loop, fn, out, r):
        p = fn(loop[:, 0], loop[:, 1]) + unit(np.array(out, float)) * 0.002
        return tube(p, r, 5, closed=True)

    def _wipers(self, L, G, g):
        m = self.m
        for x0, x1 in ((g * 0.72, g * 0.02), (-g * 0.12, -g * 0.80)):
            t = np.linspace(0, 1, 6)
            a = lerp(x0, x1, t)
            b = L * lerp(0.075, 0.13, t)
            p = G(a, b) + (0, 0.012, 0.012)
            m.add("truck_trim", tube(p, 0.005, 5))
            q = G(np.array([lerp(x0, x1, -0.1), lerp(x0, x1, 0.45)]), np.array([0.0, L * 0.10])) + (0, 0.022, 0.022)
            q[0] -= (0, 0.02, 0)
            m.add("truck_trim", tube(q, [0.009, 0.005], 5))


def inset_points(poly, step):
    lo, hi = poly.min(0), poly.max(0)
    X, Y = np.meshgrid(np.arange(lo[0], hi[0] + step, step), np.arange(lo[1], hi[1] + step, step), indexing="ij")
    p = np.stack([X.ravel(), Y.ravel()], -1)
    return p[inside(p, poly) & (edge_distance(p, poly) > step * 0.35)]


def uv_glass(uv, side=False):
    """The glass picture: windshield (with wiper arcs) in the left half, side windows in the right half."""
    uv = np.clip(uv, 0.01, 0.99)
    return np.stack([uv[:, 0] * 0.5 + (0.5 if side else 0), uv[:, 1]], -1)
