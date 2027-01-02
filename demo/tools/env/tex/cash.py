"""The money of this story: a twenty that no country ever printed. A pumpjack in a ring of barbed wire, a star, a mesquite on the back.
Where each side sits on the picture is written in place/atlas.py.
"""

from place.atlas import CASH, CASH_SIZE
from tex.canvas import *
from tex.sheets import Art

INK, GREEN, PALE, PAPER = srgb(22, 50, 34), srgb(50, 92, 62), srgb(150, 172, 134), srgb(214, 214, 182)
W, H = 2048, 872  # one side while it is painted
SIZE = H, W


def _field():
    return np.mgrid[0:H, 0:W][::-1].astype(np.float32) + 0.5


def _braid(along, across, wide, wave, strands=7):
    """The woven lines of a banknote's rim: a few waves of the same length, each a little behind the last. 0 to 1 on the lines."""
    out = np.zeros(SIZE, np.float32)
    for k in range(strands):
        w = 0.46 * np.sin(along / wave * 2 * np.pi + k * np.pi / strands) * (0.72 + 0.28 * np.sin(along / wave * np.pi / 2.5 + k))
        out = np.maximum(out, step(2.6, 0.9, np.abs(across - w * wide)))
    return out


def _rim(a, x, y, deep):
    """Four bands of woven cream lines on dark ink between two thin lines."""
    outer, inner = frame(SIZE, 30, 30, W - 30, H - 30, 10), frame(SIZE, 30 + deep, 30 + deep, W - 30 - deep, H - 30 - deep, 6)
    mid = 30 + deep / 2
    side = np.abs(x - W / 2) - (W / 2 - mid) > np.abs(y - H / 2) - (H / 2 - mid)
    lace = np.where(side, _braid(y - H / 2, np.abs(x - W / 2) - (W / 2 - mid), deep * 0.86, 118), _braid(x - W / 2, np.abs(y - H / 2) - (H / 2 - mid), deep * 0.86, 118))
    a.put(outer - inner, INK).put((outer - inner) * lace, PAPER, 0.92)
    return a.put(frame(SIZE, 20, 20, W - 20, H - 20, 14, 5) + frame(SIZE, 40 + deep, 40 + deep, W - 40 - deep, H - 40 - deep, 4, 4), INK)


def _corners(a, words, wide=288, high=168):
    for u in (0, 1):
        for v in (0, 1):
            x0, y0 = (22, W - 22 - wide)[u], (22, H - 22 - high)[v]
            a.put(frame(SIZE, x0, y0, x0 + wide, y0 + high, 34), PAPER).put(frame(SIZE, x0 + 7, y0 + 7, x0 + wide - 7, y0 + high - 7, 28), INK)
            a.put(frame(SIZE, x0 + 17, y0 + 17, x0 + wide - 17, y0 + high - 17, 20, 4), PALE).words(words, "slab", 96, x0 + wide / 2, y0 + high / 2, PAPER)
    return a


def _star(a, x, y, r, colour, hollow=0.0):
    at = lambda q: [(x + q * (r if i % 2 == 0 else r * 0.40) * np.sin(i * np.pi / 5), y - q * (r if i % 2 == 0 else r * 0.40) * np.cos(i * np.pi / 5)) for i in range(10)]
    return a.put(shape(SIZE, at(1)) - (shape(SIZE, at(hollow)) if hollow else 0), colour)


def _wire(a, x, y, cx, cy, rx, ry, colour):
    """Two strands twisted round each other into a ring, with a barb at every third turn."""
    t, r = np.arctan2((y - cy) / ry, (x - cx) / rx), np.hypot((x - cx) / rx, (y - cy) / ry)
    off = (r - 1) * (rx + ry) / 2
    for s in (1, -1):
        a.put(step(6.4, 3.6, np.abs(off - s * 7.5 * np.sin(t * 54))), colour)
    for i in range(18):
        b = (i + 0.5) / 18 * 2 * np.pi
        px, py, n = cx + rx * np.cos(b), cy + ry * np.sin(b), np.array([np.cos(b) * ry, np.sin(b) * rx])
        n = n / np.linalg.norm(n)
        for lean in (0.55, -0.55):
            d = np.array([n[0] * np.cos(lean) - n[1] * np.sin(lean), n[0] * np.sin(lean) + n[1] * np.cos(lean)])
            e = np.array([-d[1], d[0]]) * 4.4
            a.put(shape(SIZE, [(px + d[0] * 31, py + d[1] * 31), (px + e[0], py + e[1]), (px - d[0] * 31, py - d[1] * 31), (px - e[0], py - e[1])]), colour)
    return a


def _pumpjack(a, cx, cy, k, colour):
    at = lambda *q: [(cx + u * k, cy + v * k) for u, v in q]
    for part in (
        ((-62, 0), (62, 0), (62, 9), (-62, 9)),
        ((-28, 0), (-4, -70), (4, -70), (28, 0), (20, 0), (0, -56), (-20, 0)),
        ((-15, -28), (15, -28), (15, -23), (-15, -23)),
        ((-62, -45), (52, -82), (54, -71), (-60, -35)),
        ((50, -96), (62, -95), (70, -82), (71, -66), (66, -52), (56, -60), (52, -74)),
        ((-54, -44), (-49, -45), (-36, -8), (-41, -6)),
        ((-58, -13), (-32, -22), (-23, 3), (-49, 3)),
        ((66.5, -60), (69, -60), (69, 0), (66.5, 0)),
        ((60, -6), (75, -6), (75, 0), (60, 0)),
    ):
        a.put(shape(SIZE, at(*part)), colour)
    return a


def _wash(a, x, y, seed):
    """The pale wavy ground under everything."""
    n = noise(SIZE, (3, 6), seed, 2)
    a.put(step(0.45, 0.95, np.abs(np.sin(y * 0.115 + 2.2 * np.sin(x * 0.0082 + 3 * n) + 2.5 * n))), PALE, 0.72)
    return a.put(step(0.55, 0.98, np.abs(np.sin((x + 0.4 * y) * 0.085 + 2.0 * np.sin(y * 0.013)))), PALE, 0.32)


def _front():
    a, (x, y) = Art(SIZE, PAPER), _field()
    _wash(a, x, y, 31)
    _rim(a, x, y, 88)
    cx, cy, rx, ry = W * 0.5, H * 0.5, 372, 322
    r, t = np.hypot((x - cx) / rx, (y - cy) / ry), np.arctan2(y - cy - 60, x - cx)
    a.put(step(1.16, 1.14, r), PAPER).put(step(1.0, 0.992, r), PALE)
    sky = step(1.0, 0.99, r) * (y < cy + 122)
    a.put(sky * step(-0.15, 0.45, np.sin(t * 46)) * step(0.20, 0.36, r), GREEN, 0.85)  # the sun comes up behind it
    a.put(step(150, 146, np.hypot(x - cx, y - cy - 60)) * sky, PAPER)
    land = step(1.0, 0.99, r) * (y >= cy + 122)
    a.put(land, INK, 0.90).put(land * step(0.6, 0.95, np.sin(np.maximum(y - cy - 122, 0) ** 0.80 * 1.1)), PAPER, 0.75)
    _pumpjack(a, cx - 12, cy + 126, 2.75, srgb(10, 26, 17))
    _wire(a, x, y, cx, cy, rx * 1.07, ry * 1.07, INK)
    a.words("20", "slab", 222, 420, cy - 18, GREEN).put(frame(SIZE, 282, cy + 142, 558, cy + 148), GREEN)
    a.words("A DAY'S WORK", "narrow", 42, 420, cy + 190, INK, spacing=7)
    _star(a, W - 424, cy - 66, 150, GREEN)
    _star(a, W - 424, cy - 66, 116, PAPER, 0.84)
    a.words("TWENTY", "west", 92, W - 424, cy + 146, INK, fit=372)
    a.words("K 48207316", "narrow", 46, 474, 176, srgb(96, 30, 24), spacing=6).words("K 48207316", "narrow", 46, W - 474, H - 174, srgb(96, 30, 24), spacing=6)
    return _corners(a, "20").c


def _tree(a, cx, cy, seed):
    """A wind-bent mesquite: a few thick limbs and a loose crown."""
    rng = np.random.default_rng(seed)
    crown = np.zeros(SIZE, np.float32)

    def limb(p, ang, long, thick):
        q = p + np.array([np.cos(ang), np.sin(ang)]) * long
        n = np.array([-np.sin(ang), np.cos(ang)]) * thick / 2
        a.put(shape(SIZE, [tuple(p + n), tuple(q + n * 0.62), tuple(q - n * 0.62), tuple(p - n)], 2), INK)
        if long < 34:
            for _ in range(7):
                c = q + rng.normal(0, 20, 2) * (1.5, 0.8)
                e = rng.uniform(0, np.pi)
                d, w = np.array([np.cos(e), np.sin(e)]) * rng.uniform(13, 22), np.array([-np.sin(e), np.cos(e)]) * rng.uniform(4, 7)
                np.maximum(crown, shape(SIZE, [tuple(c + d), tuple(c + w), tuple(c - d), tuple(c - w)], 2), out=crown)
            return
        for s in (-1, 1) if rng.random() < 0.72 else (-1, 0.1, 1):
            limb(q, ang + s * rng.uniform(0.26, 0.58) + 0.06, long * rng.uniform(0.70, 0.84), thick * 0.66)

    for ang in (-1.95, -1.30):
        limb(np.array([cx, cy], float), ang, 92, 30)
    return a.put(crown, INK, 0.94)


def _back():
    a, (x, y) = Art(SIZE, mix(PAPER, PALE, 0.35)), _field()
    _wash(a, x, y, 77)
    _rim(a, x, y, 132)
    x0, y0, x1, y1 = 420, 196, W - 420, H - 196
    pane, line = frame(SIZE, x0, y0, x1, y1, 60), y1 - 104
    a.put(frame(SIZE, x0 - 16, y0 - 16, x1 + 16, y1 + 16, 74), PAPER).put(pane, PALE)
    a.put(pane * step(0.05, 0.75, np.sin(np.maximum(y - y0, 0) ** 1.13 * 0.30)) * (y < line), GREEN, 0.55 + 0.35 * step(line, y0, y))
    mesa = [(x0, line), (x0, line - 58), (x0 + 130, line - 62), (x0 + 168, line - 128), (x0 + 392, line - 132), (x0 + 440, line - 60), (x1 - 420, line - 44), (x1 - 384, line - 96), (x1 - 190, line - 98), (x1 - 150, line - 40), (x1, line - 36), (x1, line)]
    a.put(shape(SIZE, mesa) * pane, GREEN).put(shape(SIZE, mesa) * pane * step(0.3, 0.9, np.sin(x * 0.42 + 0.02 * y)), INK, 0.55)
    a.put(pane * (y >= line), INK, 0.88).put(pane * (y >= line) * step(0.45, 0.95, np.sin((np.maximum(y - line, 0) + 1) ** 0.75 * 1.5 + np.sin(x * 0.02))), PALE, 0.65)
    _tree(a, W * 0.5, line + 34, 12)
    a.put(frame(SIZE, x0, y0, x1, y1, 60, 7), INK)
    for u, v, t, font, px in ((330, 102, "TWENTY", "west", 84), (440, H - 96, "HONEST WORK, HONEST PAY", "narrow", 52)):  # words on a plain field in the rim
        a.put(frame(SIZE, W / 2 - u, v - 54, W / 2 + u, v + 54, 26), INK).put(frame(SIZE, W / 2 - u, v - 54, W / 2 + u, v + 54, 26, 4), PAPER).words(t, font, px, W / 2, v, PAPER, spacing=10)
    for u in (246, W - 246):
        _star(a, u, H / 2, 98, INK)
        _star(a, u, H / 2, 72, PAPER, 0.80)
    return _corners(a, "20").c


def _used(c, seed):
    """Years in pockets: folded once down the middle and once more, corners soft, grease where the thumbs go."""
    x, y = _field()
    fold = sum(k * np.exp(-(((x - W * u + 9 * np.sin(y * 0.013 + u * 9)) / 7.5) ** 2)) for u, k in ((0.5, 1.0), (0.255, 0.45), (0.742, 0.5))) + 0.55 * np.exp(-(((y - H * 0.5 + 5 * np.sin(x * 0.006)) / 6.5) ** 2))
    fold = fold * (0.55 + 0.9 * noise(SIZE, (8, 18), seed, 4, 0.7))
    crease = clamp(1.6 * streaks(SIZE, 54, 760, 4.6, seed + 1, 66, 50) + 0.8 * streaks(SIZE, 70, 260, 3.4, seed + 2, 10, 90)) * step(0.25, 0.75, noise(SIZE, (4, 9), seed + 2, 3))
    cloud = noise(SIZE, (4, 9), seed + 3, 5, 0.62)
    edge = blur(1 - frame(SIZE, 26, 26, W - 26, H - 26, 20), 16)
    c = mix(c, srgb(222, 220, 196), clamp(0.62 * fold + 0.26 * crease))
    c = c * (0.74 + 0.42 * cloud)[..., None]
    c = mix(c, srgb(112, 100, 70), 0.34 * step(0.55, 0.85, noise(SIZE, (3, 6), seed + 4, 4)) + 0.30 * edge)
    return c, 0.00013 * crease - 0.00030 * fold + 0.00016 * (cloud - 0.5)


def _side(h, w):
    """The side of a stack: every note a line, none of them quite the same."""
    y, x = np.mgrid[0:h, 0:w] + 0.5
    n = noise((h, w), (h * 0.55, 5), 12, 2, 0.7)
    c = mix(srgb(74, 86, 62) * np.ones((h, w, 3)), srgb(206, 206, 176), clamp(0.05 + 1.0 * n + 0.28 * np.sin(y * 2.1)))
    return c * (0.80 + 0.35 * noise((h, w), (2, 14), 15, 3))[..., None]


def cash():
    """Both sides of the note, the side of a stack and the brown of a rubber band, on one small picture."""
    w, tall = CASH_SIZE
    c, h = np.ones((tall, w, 3), np.float32) * srgb(150, 152, 124), np.zeros((tall, w), np.float32)
    for name, art, seed in (("front", _front, 41), ("back", _back, 52)):
        x0, y0, x1, y1 = CASH[name]
        a, bump = _used(art(), seed)
        small = lambda q: np.asarray(Image.fromarray(q.astype(np.float32)).resize((x1 - x0, y1 - y0), Image.LANCZOS))
        at = (slice(y0, y1), slice(x0, x1))
        c[at], h[at] = np.stack([small(a[..., i]) for i in range(3)], -1), small(bump)
    x0, y0, x1, y1 = CASH["side"]
    c[y0:y1, x0:x1] = _side(y1 - y0, x1 - x0)
    x0, y0, x1, y1 = CASH["band"]
    c[y0:y1, x0:x1] = srgb(150, 78, 48)
    save_color("cash", clamp(c), 50)
    save_normal("cash", normals(h, 0.155 / w, 1.0, 1.2), 74, half=True)


PICTURES = [cash]
