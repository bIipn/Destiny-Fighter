"""Desert plants as cut-out cards, and bark. Where each sits on the sheet: place/atlas.py, LEAVES and STEMS."""

from place.atlas import STEMS
from tex.canvas import *

SOFT = 3  # everything is drawn three times larger, then shrunk


class Card:
    """One quarter of the sheet: 512 x 512, the root at the middle of the bottom edge. Coordinates 0..1, y up."""

    def __init__(self, seed, size=512):
        self.n = size * SOFT
        self.size = size
        self.color = Image.new("RGB", (self.n, self.n), (90, 86, 58))
        self.alpha = Image.new("L", (self.n, self.n), 0)
        self.c, self.a = ImageDraw.Draw(self.color), ImageDraw.Draw(self.alpha)
        self.rng = np.random.default_rng(seed)

    def px(self, p):
        return p[0] * self.n, (1 - p[1]) * self.n

    def tone(self, rgb255, spread=0.18):
        k = self.rng.uniform(1 - spread, 1 + spread)
        return tuple(int(np.clip(v * k * self.rng.uniform(0.95, 1.05), 0, 255)) for v in rgb255)

    def line(self, pts, w0, w1, rgb255):
        """A tapering stroke. Widths as shares of the card."""
        pts = np.asarray(pts, float)
        c = self.tone(rgb255)
        for i in range(len(pts) - 1):
            w = max(1, int(self.n * (w0 + (w1 - w0) * i / max(1, len(pts) - 2))))
            q = [self.px(pts[i]), self.px(pts[i + 1])]
            self.c.line(q, fill=c, width=w)
            self.a.line(q, fill=255, width=w)

    def leaf(self, p, angle, length, width, rgb255, fold=0.75):
        """A pointed leaf in two tones, one for each half."""
        d, s = np.array([np.cos(angle), np.sin(angle)]) * length, np.array([-np.sin(angle), np.cos(angle)]) * width / 2
        c = self.tone(rgb255)
        dark = tuple(int(v * fold) for v in c)
        p = np.asarray(p, float)
        for k, col in ((1, c), (-1, dark)):
            q = [self.px(v) for v in (p, p + d * 0.30 + s * k, p + d * 0.68 + s * k * 0.8, p + d)]
            self.c.polygon(q, fill=col)
            self.a.polygon(q, fill=255)

    def sprig(self, p, angle, length, bend=0.4, steps=7):
        """A bent twig as points."""
        out = [np.asarray(p, float)]
        for k in range(steps):
            angle += self.rng.normal(0, 0.10) + bend / steps
            out.append(out[-1] + np.array([np.cos(angle), np.sin(angle)]) * length / steps)
        return np.array(out)

    def done(self):
        shrink = lambda im: im.resize((self.size, self.size), Image.BOX)
        a = np.asarray(shrink(self.alpha), np.float32) / 255
        c = np.asarray(self.color, np.float32) * (np.asarray(self.alpha)[..., None] > 0)
        w = np.asarray(shrink(Image.fromarray(((np.asarray(self.alpha) > 0) * 255).astype(np.uint8))), np.float32)[..., None] / 255
        c = np.stack([np.asarray(shrink(Image.fromarray(c[..., i].astype(np.uint8))), np.float32) for i in range(3)], -1) / np.maximum(w, 1e-3)
        far = ndimage.distance_transform_edt(
            w[..., 0] < 0.02, return_distances=False, return_indices=True
        )  # carry colour past the edges, so that no dark rim shows
        return c[far[0], far[1]], a


def creosote():
    k = Card(1)
    r = k.rng
    for i in range(9):
        twig = k.sprig((0.5 + r.uniform(-0.05, 0.05), 0.0), r.uniform(1.02, 2.12), r.uniform(0.55, 0.86), r.uniform(-0.35, 0.35))
        k.line(twig, 0.010, 0.004, (120, 108, 88))
        for j in range(2, len(twig)):
            for _ in range(2):
                side = k.sprig(
                    twig[j], np.arctan2(*(twig[j] - twig[j - 1])[::-1]) + r.choice([-1, 1]) * r.uniform(0.5, 1.1), r.uniform(0.08, 0.2), 0, 4
                )
                k.line(side, 0.005, 0.003, (116, 104, 80))
                for q in side[1:]:
                    for sgn in (1, -1):  # leaves come in pairs, like small wings
                        k.leaf(
                            q,
                            r.uniform(0, 6.28),
                            r.uniform(0.030, 0.050),
                            r.uniform(0.016, 0.024),
                            (124, 124, 74) if r.random() < 0.75 else (162, 144, 88),
                        )
    return k.done()


def mesquite():
    k = Card(2)
    r = k.rng
    for i in range(6):
        twig = k.sprig((0.5 + r.uniform(-0.05, 0.05), 0.0), r.uniform(1.08, 2.06), r.uniform(0.50, 0.80), r.uniform(-0.3, 0.3))
        k.line(twig, 0.012, 0.004, (104, 84, 66))
        for j in range(1, len(twig)):
            for s in (1, -1):
                stem = k.sprig(twig[j], np.arctan2(*(twig[j] - twig[j - 1])[::-1]) + s * r.uniform(0.6, 1.2), r.uniform(0.16, 0.28), -s * 0.7, 11)
                k.line(stem, 0.004, 0.002, (122, 122, 72))
                for m in range(1, len(stem)):  # feathered leaflets
                    a = np.arctan2(*(stem[m] - stem[m - 1])[::-1])
                    for t in (1, -1):
                        k.leaf(stem[m], a + t * r.uniform(0.9, 1.3), r.uniform(0.035, 0.055), 0.0095, (116, 122, 74))
    return k.done()


def grass():
    k = Card(3)
    r = k.rng
    for i in range(110):
        x = 0.5 + r.normal(0, 0.11)
        blade = k.sprig((x, 0.0), np.pi / 2 - (x - 0.5) * 1.3 + r.normal(0, 0.16), r.uniform(0.35, 0.92), r.normal(0, 0.6), 8)
        k.line(blade, r.uniform(0.006, 0.010), 0.002, (188, 168, 118) if r.random() < 0.75 else (150, 138, 92))
        if r.random() < 0.18:
            for q in blade[-3:]:
                k.leaf(q, r.uniform(0.8, 2.3), 0.03, 0.010, (196, 176, 130))
    return k.done()


def twigs():
    k = Card(4)
    r = k.rng

    def fork(p, a, L, w, level):
        s = k.sprig(p, a, L, r.uniform(-1.0, 1.0), 6)
        k.line(s, w, w * 0.5, (168, 142, 100))
        if level < 3:
            for q in s[2:]:
                fork(q, a + r.choice([-1, 1]) * r.uniform(0.4, 1.2), L * 0.55, w * 0.6, level + 1)

    for i in range(3):
        fork((0.5 + r.uniform(-0.1, 0.1), 0.0), r.uniform(0.9, 2.2), 0.62, 0.006, 0)
    return k.done()


def stems(n, wide):
    """A strip of bark for stems and trunks; the grain runs up the picture, and it repeats that way."""
    ridge = noise((n, wide), (14, 10), 1, 4, 0.7)
    split = clamp(streaks(n, 260, 200, 0.6, 2, 90, 3)[:, :wide] * 1.3)
    c = mix(srgb(120, 102, 82), srgb(146, 134, 116), noise((n, wide), (8, 2), 3, 4)) * (0.55 + 0.75 * ridge)[..., None]
    return mix(c, srgb(44, 34, 26), split * 0.85)


def plants():
    """Four cards of leaves, and at the right a strip of bark."""
    parts = [creosote(), mesquite(), grass(), twigs()]
    join = lambda i: np.concatenate([np.concatenate([parts[0][i], parts[1][i]], 1), np.concatenate([parts[2][i], parts[3][i]], 1)], 0)
    n, wide = 1024, STEMS[1] - STEMS[0]
    squeeze = lambda q: ndimage.zoom(q, (1, STEMS[0] / n) + (1,) * (q.ndim - 2), order=1, grid_mode=True, mode="nearest")
    c = np.concatenate([squeeze(srgb(*clamp(join(0), 0, 255))), stems(n, wide)], 1)
    a = np.concatenate([squeeze(clamp(join(1) * 1.35)), np.ones((n, wide))], 1)  # thin twigs would vanish at a distance
    save_color("plants", c, alpha=a, colours=256)


PICTURES = [plants]
