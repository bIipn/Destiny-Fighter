"""The bowl: three tiers of steps, thousands of people as flat pictures, their telephones, the ring of boards, the hanging screen, walls and roof."""

from PIL import Image

from parts.tools import *

AISLE = 1.45


# ---------------------------------------------------------------- steps
def treads(s, tier, az, first=0, last=None):
    """The concrete steps of a tier between these azimuths."""
    n = tier["n"] if last is None else last
    a = np.radians(az)
    for k in range(first, n):
        r0, y = tier["r"] + k * tier["deep"] - 0.36, tier["y"] + k * tier["rise"]
        p = ringed([r0, r0 + tier["deep"], r0 + tier["deep"]], [y, y, y + tier["rise"]], az)
        out = np.stack([-np.sin(a), 0 * a, -np.cos(a)], -1)
        for i, nrm in ((0, np.array([[0, 1.0, 0]])), (1, out)):
            q = p[i : i + 2].reshape(-1, 3)
            uv = np.stack([np.tile(a * r0 / 2, 2), np.repeat([0.0, 0.45], len(a))], -1)
            s.add("tw_concrete", q, np.broadcast_to(nrm, (len(az), 3)).repeat(1, 0) if i else nrm, uv, np.c_[np.repeat([0.8, 0.5] if i == 0 else [0.45, 0.8], len(a)), np.ones(2 * len(a)), np.zeros(2 * len(a))], t=quads(2, len(az))) if i == 0 else s.add("tw_concrete", q, np.tile(out, (2, 1)), uv, np.c_[np.repeat([0.45, 0.8], len(a)), np.ones(2 * len(a)), np.zeros(2 * len(a))], t=quads(2, len(az)))


def stand_rows():
    s = Sheet("stand_rows")
    gap = np.degrees((WALK + 0.3) / ROWS["r"])
    treads(s, ROWS, np.linspace(90 + gap, 450 - gap, 65))
    return s.save()


def stand_lower():
    s = Sheet("stand_lower")
    treads(s, LOWER, np.linspace(-15, 15, 6))
    return s.save()


def stand_upper():
    s = Sheet("stand_upper")
    treads(s, UPPER, np.linspace(-7.5, 7.5, 4))
    return s.save()


# ---------------------------------------------------------------- people

def loud():
    """Which of those who stand hold up their arms: found in the picture itself."""
    a = np.asarray(Image.open(os.path.join(HOME, "fans.png")))[..., 3] > 127
    h, w = a.shape[0] // LINES, a.shape[1] // COLS
    beside = np.abs(np.arange(w) + 0.5 - w / 2) / w * CELL[0] > 0.17
    high = slice(0, int(h * (1 - 1.52 / CELL[1])))
    share = [a[i // COLS * h : (i // COLS + 1) * h, i % COLS * w : (i % COLS + 1) * w][high][:, beside].mean() for i in range(SITS)]
    return [i for i in range(SITS) if share[i] > 0.05]


def light_on(r):
    """How much of the light of the cage is left this far out, 1 at the first row."""
    return 0.5 ** ((r - ROWS["r"]) / HALF)


def fans(name, tier, az0, az1, seed, empty=0.05, lively=0.5, gaps=(), material="tw_fans", dark=0.20):
    """One card for every seat of a tier, front rows first. Whole groups are on their feet while others sit; seats near the aisles are often empty.
    gaps: (azimuth, half width in metres, first row, last row). dark: what the put's tint makes of the light; the rows take so much of it that the light goes down with the distance."""
    s, rng, arms = Sheet(name), np.random.default_rng(seed), loud()
    spots = [(rng.uniform(az0, az1), rng.uniform(0, tier["n"]), rng.uniform(1.0, 2.6)) for _ in range(int(np.radians(az1 - az0) * (tier["r"] + tier["n"] * tier["deep"] / 2) * tier["n"] * tier["deep"] / 30 * lively) + 1)]
    for k in range(tier["n"]):
        r, y = tier["r"] + k * tier["deep"], tier["y"] + k * tier["rise"]
        n = int(np.radians(az1 - az0) * r / SEAT)
        az = az0 + (np.arange(n) + 0.5) * (az1 - az0) / n
        free = np.full(n, empty)
        keep = np.ones(n, bool)
        for a, half, k0, k1 in gaps:
            if k0 <= k <= k1:
                d = np.abs((az - a + 180) % 360 - 180) * np.pi / 180 * r
                keep &= d > half
                free = np.where(d < half + 1.3, np.maximum(free, 0.30), free)
        keep &= rng.random(n) > free
        az = (az + rng.uniform(-0.10, 0.10, n) / r * 57.3)[keep]
        n = len(az)
        up = np.zeros(n)
        for a, row, wide in spots:
            up = np.maximum(up, np.exp(-((((az - a) * np.pi / 180 * r) ** 2 + ((k - row) * tier["deep"]) ** 2) / wide**2) * 0.7))
        stands = rng.random(n) < 0.05 + 0.95 * up
        arm = stands & (rng.random(n) < 0.15 + 0.60 * up)
        cell = np.where(arm, rng.choice(arms, n), np.where(stands, rng.integers(0, SITS, n), rng.integers(SITS, COLS * LINES, n)))
        size = rng.uniform(0.93, 1.05, n)
        out = np.stack([np.sin(np.radians(az)), 0 * az, np.cos(np.radians(az))], -1)
        side_ = np.stack([-out[:, 2], 0 * az, out[:, 0]], -1)  # to the right of somebody who looks at it from the ring
        foot = out * (r + rng.uniform(-0.10, 0.10, n))[:, None] + [0, y, 0]
        w, h = CELL[0] * size / 2, CELL[1] * size
        flip = np.where(rng.random(n) < 0.5, -1.0, 1.0)
        p = np.stack([foot - side_ * w[:, None], foot + side_ * w[:, None], foot + side_ * w[:, None] + np.c_[0 * h, h, 0 * h], foot - side_ * w[:, None] + np.c_[0 * h, h, 0 * h]], 1)
        u0, v0 = (cell % COLS) / COLS, (cell // COLS) / LINES
        du, e = 1 / COLS, 0.0016
        a, b = u0 + np.where(flip > 0, e, du - e), u0 + np.where(flip > 0, du - e, e)
        uv = np.stack([np.stack([a, v0 + 1 / LINES - e], -1), np.stack([b, v0 + 1 / LINES - e], -1), np.stack([b, v0 + e], -1), np.stack([a, v0 + e], -1)], 1)
        light = light_on(r) / (light_on(UPPER["r"]) if tier is UPPER else 1) * rng.uniform(0.62, 1.15, n)
        t = np.clip((1 - light) / (1 - dark), 0, 1)
        color = np.stack([0 * t + 1, 0 * t + 1, t], -1)[:, None].repeat(4, 1)
        hold = np.tile([1.0, 1.0, 0.90, 0.90], (n, 1))
        s.add(material, p, (-out)[:, None], uv, color, hold)
    return s


def row_gaps():
    return [(90, WALK + 0.45, 0, 99)] + [(a, AISLE / 2, 0, 99) for a in (22, 52, 128, 158, 202, 232, 270, 308, 338)]


def fans_rows(q):
    return lambda: fans("fans_rows_%d" % q, ROWS, 45 + 90 * q, 135 + 90 * q, 11 + q, empty=0.05, lively=0.8, gaps=row_gaps()).save()


def fans_lower(v):
    """A twelfth of the lower tier; the second one leaves room for the mouth of a tunnel."""
    gaps = [(-15, AISLE / 2, 0, 99), (15, AISLE / 2, 0, 99)] + ([(0, 1.9, 0, 7)] if v == 1 else [(0, AISLE / 2, 0, 99)])
    return lambda: fans("fans_lower_%d" % v, LOWER, -15, 15, 21 + v, empty=0.06, lively=0.6, gaps=gaps).save()


def fans_upper(v):
    return lambda: fans("fans_upper_%d" % v, UPPER, -7.5, 7.5, 31 + v, empty=0.10, lively=0.4, gaps=[(-7.5, AISLE / 2, 0, 99), (7.5, AISLE / 2, 0, 99)], material="tw_fans_far").save()


def phones(v):
    """Small white lights held up here and there: points of 4 cm. Three meshes that blink at different times."""

    def make():
        s, rng = Sheet("phones_%d" % v), np.random.default_rng(50 + v)
        for tier, n in ((ROWS, 6), (LOWER, 22), (UPPER, 46)):
            k = rng.integers(0, tier["n"], n)
            az = rng.uniform(0, 360, n)
            r, y = tier["r"] + k * tier["deep"] - 0.25, tier["y"] + k * tier["rise"] + rng.uniform(1.05, 1.75, n)
            out = np.stack([np.sin(np.radians(az)), 0 * az, np.cos(np.radians(az))], -1)
            side_ = np.stack([-out[:, 2], 0 * az, out[:, 0]], -1)
            c, e = out * r[:, None] + np.c_[0 * y, y, 0 * y], (0.022 + 0.0007 * r)[:, None]
            up = np.array([[0, 1.0, 0]])
            p = np.stack([c - side_ * e - up * e, c + side_ * e - up * e, c + side_ * e + up * e, c - side_ * e + up * e], 1)
            s.add("tw_phone_lit", p, (-out)[:, None], np.array([(0, 1), (1, 1), (1, 0), (0, 0)], float), (1, 1, 0))
        return s.save()

    return make


# ---------------------------------------------------------------- boards, screens, walls
def led():
    """The ring of boards between the tiers: twenty-four pieces that show the eight lines of their picture in turn."""
    s = Sheet("led")
    for k in range(24):
        az = np.linspace(15 * k, 15 * k + 15, 5)
        a, line = np.radians(az), k % 8
        nrm = np.stack([-np.sin(a), 0 * a, -np.cos(a)], -1)
        p = ringed([LED_R, LED_R], [LED_Y, LED_Y + LED_H], az).reshape(-1, 3)
        s.add("tw_led", p, np.tile(nrm, (2, 1)), np.stack([np.tile(np.linspace(1, 0, len(az)), 2), np.repeat([(line + 0.985) / 8, (line + 0.015) / 8], len(az))], -1), (1, 1, 0), t=quads(2, len(az)))
    return s.save()


def shell():
    """What closes the bowl: the balcony's edge round the boards, the wall behind the last row, and the roof."""
    s = Sheet("shell")
    az = np.linspace(0, 360, 49)
    a = np.radians(az)
    nrm = np.stack([-np.sin(a), 0 * a, -np.cos(a)], -1)
    for r0, y0, r1, y1, n in ((LED_R - 0.06, LED_Y - 0.35, LED_R - 0.06, LED_Y, nrm), (LED_R - 0.06, LED_Y + LED_H, LED_R - 0.06, LED_Y + LED_H + 1.05, nrm), (31.5, LED_Y - 0.35, LED_R - 0.06, LED_Y - 0.35, -np.eye(3)[1:2]), (WALL_R, UPPER["y"] + UPPER["n"] * UPPER["rise"], WALL_R, ROOF, nrm), (0.5, ROOF, WALL_R, ROOF, -np.eye(3)[1:2])):
        p = ringed([r0, r1], [y0, y1], az).reshape(-1, 3)
        s.add("tw_dark", p, np.tile(np.broadcast_to(n, (len(az), 3)), (2, 1)), np.stack([np.tile(a * 20, 2), np.repeat([0.0, 1.0], len(az))], -1), (0.8, 1, 0), t=quads(2, len(az)))
    return s.save()


def screen():
    """The big hanging screen with its frame and its chains; z = 0 is its face, its lower edge y = 0."""
    m = Model("screen")
    w, h = SCREEN["w"], SCREEN["h"]
    m.add("tw_screen_lit", card(w, h, nx=6, ny=4).at(0, h / 2, 0.02))
    m.add("tw_dark", box(w + 0.24, h + 0.24, 0.24, 0).at(0, h / 2, -0.12))
    m.add("tw_alu", truss_(w))
    for x in (-w * 0.36, w * 0.36):
        m.add("tw_dark", rod((x, h + 0.6, -0.1), (x, ROOF - SCREEN["y"], -0.1), 0.012, 4))
    return finish(m, {"tw_dark": 1.0, "tw_alu": 0.5}, rays=0).save(HOME)


def truss_(w):
    from parts.hall import truss_piece

    return truss_piece((-w / 2 - 0.1, SCREEN["h"] + 0.42, -0.12), (w / 2 + 0.1, SCREEN["h"] + 0.42, -0.12))


MODELS = {"stand_rows": stand_rows, "stand_lower": stand_lower, "stand_upper": stand_upper, "led": led, "shell": shell, "screen": screen}
MODELS.update({"fans_rows_%d" % q: fans_rows(q) for q in range(4)})
MODELS.update({"fans_lower_%d" % v: fans_lower(v) for v in range(3)})
MODELS.update({"fans_upper_%d" % v: fans_upper(v) for v in range(3)})
MODELS.update({"phones_%d" % v: phones(v) for v in range(3)})
