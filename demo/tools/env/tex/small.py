"""Small pictures: a bag of ice, a pile of sunflower seed shells, and the colours of everything that shines."""

from place.atlas import LIT
from tex.canvas import *


def ice_bag():
    """Cubes and meltwater seen through wet, wrinkled plastic."""
    s, unit = 512, 0.16 / 512
    d, k = cells(s, 46, 3)  # one cell is one lump of ice
    rng = np.random.default_rng(4)
    frost, tilt = rng.uniform(0.35, 1.0, 46)[k], rng.uniform(-1, 1, (46, 2))[k]
    yy, xx = np.mgrid[0:s, 0:s] / s
    lump = step(0, 22, d)
    cloud, fine = noise(s, 7, 5, 5, 0.65), noise(s, 38, 6, 4, 0.7)
    c = mix(srgb(40, 52, 60) * np.ones((s, s, 3)), srgb(158, 178, 188), clamp(lump * (0.20 + 0.85 * frost) * (0.35 + 1.0 * cloud)))
    c = mix(c, srgb(226, 234, 238), 0.70 * step(0.58, 0.76, fine) * lump * frost)  # air bubbles and cracks
    # The plastic: long soft folds pulled toward the knot, and a net of fine wrinkles.
    pull = noise((s, s), (3, 26), 8, 4, 0.6)
    net = step(1.5, 0.2, cells(s, 420, 9)[0]) * step(0.35, 0.65, noise(s, 5, 10, 3))
    fold = step(0.55, 0.80, pull)
    c = mix(c, srgb(214, 222, 226), 0.26 * fold + 0.16 * net)
    h = 0.0022 * lump * (0.6 + 0.4 * frost) + 0.0009 * (tilt[..., 0] * (xx * 9 % 1) + tilt[..., 1] * (yy * 9 % 1)) * lump
    h = blur(h, 2.5) + 0.0013 * blur(pull, 1.2) + 0.00022 * blur(net, 0.8) + 0.0003 * fine
    save_color("ice_bag", c, 88)
    save_normal("ice_bag", normals(h, unit, 1.0, 2.0), 90)


# ---------------------------------------------------------------- shells
SHELL_STRIP = 96  # the top of the picture holds single shells, the rest is the heap seen from above
SHELLS = 8  # single shells side by side: six show the outside, two the inside


def _shell(L, W, seed, inner):
    """One half shell lying along the picture's height: colour, height and mask. L, W in pixels."""
    rng = np.random.default_rng(seed)
    n = int(L * 1.15) | 1
    m = int(W * 1.3) | 1
    y, x = (np.mgrid[0:n, 0:m] + 0.5) / [[[n]], [[m]]] * 2 - 1
    y, x = y * 1.15, x * 1.3
    half = np.clip(1 - np.abs(y) ** 2.2, 0, 1) ** 0.62 * (0.80 + 0.20 * y)  # a drop: blunt at one end, pointed at the other
    u = x / np.maximum(half, 1e-3)
    mask = step(1.0, 0.90, np.abs(u)) * (np.abs(y) < 1)
    if inner:
        c = mix(srgb(206, 188, 150) * np.ones((n, m, 3)), srgb(120, 100, 70), step(0.55, 1.0, np.abs(u)))
        h = 0.35 + 0.65 * np.abs(u) ** 2
    else:
        lines = 0.5 + 0.5 * np.cos(u * np.pi * rng.uniform(2.4, 3.4) + rng.uniform(-0.6, 0.6) + 0.5 * np.sin(y * 5 + seed))
        c = mix(srgb(34, 31, 30) * np.ones((n, m, 3)), srgb(216, 208, 190), step(0.62, 0.86, lines))
        h = np.sqrt(np.clip(1 - u * u, 0, 1))
    return c * rng.uniform(0.75, 1.05), h * mask, mask


def shells():
    s, unit = 512, 0.31 / 512
    c, h = np.ones((s, s, 3), np.float32) * srgb(70, 60, 48), np.zeros((s, s), np.float32)
    rng = np.random.default_rng(21)
    for i in range(4600):
        inner = rng.random() < 0.34
        a, k, m = _shell(rng.uniform(19, 25), rng.uniform(9, 12), 100 + i, inner)
        ang = rng.uniform(0, 360)
        turn = lambda q: np.clip(ndimage.rotate(q, ang, axes=(1, 0), order=1, reshape=True), 0, 1)
        a, k, m = turn(a), turn(k), turn(m)
        y0, x0 = rng.integers(SHELL_STRIP - 8, s), rng.integers(0, s)
        yy, xx = np.arange(y0, y0 + m.shape[0]), np.arange(x0, x0 + m.shape[1]) % s
        keep = (yy >= SHELL_STRIP) & (yy < s)
        q = np.ix_(yy[keep], xx)
        a, k, m = a[keep], k[keep], m[keep]
        base = np.mean(h[q]) * 0.75 + 0.0006
        c[q] = mix(c[q], a, m)
        h[q] = np.where(m > 0.5, base + 0.0022 * k, h[q])
    for i in range(SHELLS):
        a, k, m = _shell(80, 44, 40 + i, i >= 6)
        y0, x0 = (SHELL_STRIP - m.shape[0]) // 2, i * s // SHELLS + (s // SHELLS - m.shape[1]) // 2
        q = (slice(y0, y0 + m.shape[0]), slice(x0, x0 + m.shape[1]))
        c[: SHELL_STRIP, i * s // SHELLS : (i + 1) * s // SHELLS] = a[m > 0.9].mean(0)
        c[q], h[q] = mix(c[q], a, m), 0.0
    grime = noise(s, 11, 33, 4)
    c *= (0.70 + 0.45 * grime)[..., None]
    deep = shade(h, unit, (1, 2, 4, 8, 14))
    deep[:SHELL_STRIP] = 1
    c *= (0.35 + 0.65 * deep)[..., None]
    n = normals(blur(h, 0.7), unit, 1.0, 2.2)
    n[:SHELL_STRIP] = (0, 0, 1)
    save_color("shells", c, 90)
    save_normal("shells", n, 90)


# ---------------------------------------------------------------- far lamps
LAMP_FULL = 16.0  # the brightness of white in this picture (glowk of far_lights in env.txt)


def lamps():
    """Colours for the lamps on the horizon. Top half: plain swatches, four across, in the order of SWATCHES in place/horizon.py.
    Below: two soft pools of light, a flame from its root (at the bottom) to its tip, a window with the light on."""
    s = 256
    c = np.zeros((s, s, 3))
    swatches = [(11, 5.0, 1.0), (4.6, 6.6, 5.8), (9, 9.2, 9.6), (3.2, 3.2, 3.2), (9, 0.34, 0.16), (3.6, 1.9, 0.6), (15.6, 14.8, 12.8), (0, 0, 0)]
    for i, q in enumerate(swatches):
        c[i // 4 * 64 : i // 4 * 64 + 64, i % 4 * 64 : i % 4 * 64 + 64] = q
    y, x = (np.mgrid[0:64, 0:64] + 0.5) / 32 - 1
    soft = np.clip(1 - np.hypot(x, y), 0, 1) ** 2
    c[128:192, 0:64] = soft[..., None] * (1.1, 0.55, 0.15)
    c[128:192, 64:128] = soft[..., None] * (0.50, 0.64, 0.60)
    t = np.linspace(1, 0, 128)[:, None]
    root, heart, tip = np.array([6.0, 4.2, 2.4]), np.array([15.0, 7.0, 1.7]), np.array([4.4, 1.1, 0.16])
    c[128:256, 128:192] = np.where(t < 0.25, root + (heart - root) * t / 0.25, heart + (tip - heart) * clamp((t - 0.25) / 0.75))[:, None]
    glass = frame((64, 64), 8, 5, 56, 59) * (1 - frame((64, 64), 8, 30, 56, 34)) * (1 - frame((64, 64), 30, 5, 34, 59))
    curtain = 0.45 + 0.55 * step(0.25, 0.75, np.abs(x)) * (0.75 + 0.25 * np.sin(x * 60))
    c[128:192, 192:256] = (glass * curtain)[..., None] * (4.2, 2.4, 0.9)
    there = c.max(-1) > 0.20  # the faint rims of the pools are cut away: by day they would be black cards
    there[:128] = True
    save_color("lamps", c / LAMP_FULL, alpha=there.astype(float))


# ---------------------------------------------------------------- everything that shines on the icehouse
LIT_FULL = 24.0  # the brightness of white in this picture (glowk of lit in env.txt)
LIGHTS = {
    "neon_red": (22, 1.65, 0.66),
    "neon_blue": (2.4, 6.7, 24),
    "neon_white": (9.4, 10.1, 11),
    "neon_green": (1.1, 14, 3.5),
    "neon_amber": (18, 7.6, 0.9),
    "tube_white": (12, 11.8, 10.6),
    "lamp_warm": (16, 11.5, 6.4),
    "bulb": (16, 11.8, 6.7),
    "fridge": (1.28, 1.47, 1.6),
}


def lit():
    """One square of 16 pixels for each of them, four across, in the order of LIT in place/atlas.py."""
    c = np.zeros((64, 64, 3))
    for i, name in enumerate(LIT):
        c[i // 4 * 16 : i // 4 * 16 + 16, i % 4 * 16 : i % 4 * 16 + 16] = LIGHTS[name]
    save_color("lit", c / LIT_FULL, alpha=np.ones((64, 64)))


PICTURES = [ice_bag, shells, lamps, lit]
