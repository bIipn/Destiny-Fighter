"""The food stand between the circle and the shops: birria out of a clay pot, tortillas from a hot plate, cold drinks in big jars. And what a feast leaves on the ground."""

from atlas import PAPER, SIGNS
from parts.arcade import lamp
from parts.tools import *

W, D, H = 2.70, 0.78, 0.90  # the table
FRONT, BACK = 0.98, -0.98  # where the posts of the roof stand


def laid(cell, g, across, down):
    """Cloth: the picture runs there and back again, `across` metres wide and `down` metres high."""
    u0, v0, u1, v1 = PROPS[cell]
    back = lambda a: np.abs((a % 2) - 1)
    return g.mapped(np.stack([lerp(u0, u1, back(g.p[:, 0] / across)), lerp(v1, v0, back((g.p[:, 1] + g.p[:, 2]) / down))], -1))


def table(m):
    x = np.linspace(-W / 2 - 0.03, W / 2 + 0.03, 30)
    fold = lambda a, k: 0.022 * k * (np.sin(a * 11.0) + 0.6 * np.sin(a * 23.0 + 1.0))
    line_ = np.array([(H + 0.01, -D / 2), (H + 0.01, 0), (H + 0.01, D / 2 - 0.01), (H - 0.005, D / 2 + 0.01), (H - 0.20, D / 2 + 0.02), (H - 0.42, D / 2 + 0.035), (0.27, D / 2 + 0.045)])
    down = np.array([0, 0, 0, 0, 0.35, 0.8, 1.0])
    at = lambda a, b: np.stack([a, np.interp(b, range(7), line_[:, 0]) + 0.012 * np.interp(b, range(7), down) * np.sin(a * 5), np.interp(b, range(7), line_[:, 1]) + fold(a, np.interp(b, range(7), down))], -1)
    m.add("pl_props", laid("pig", grid(at, x, np.arange(7.0), out=(0, 0.5, 1)), 0.56, 0.28))
    for s in (-1, 1):  # the cloth at the sides
        m.add("pl_props", laid("pig", grid(lambda a, b: np.stack([0 * a + s * (W / 2 + 0.03) + s * 0.012 * np.sin(a * 17), b, a], -1), np.linspace(-D / 2, D / 2 + 0.03, 8), np.linspace(0.30, H + 0.01, 4), out=(s, 0, 0)), 0.56, 0.28))
    props(m, "iron", *[rod((sx * 1.22, 0, sz * 0.30), (sx * 1.22, H, sz * 0.30), 0.016, 6) for sx in (-1, 1) for sz in (-1, 1)])


def roof(m):
    sag = lambda a, b: 2.30 + 0.16 * (b - BACK) / (FRONT - BACK) - 0.075 * np.cos(a / 1.55 * np.pi / 2) * np.cos(b / 1.1 * np.pi / 2) + 0.008 * np.sin(a * 9 + b * 4)
    tarp = grid(lambda a, b: np.stack([a, sag(a, b), b], -1), np.linspace(-1.60, 1.60, 15), np.linspace(-1.10, 1.14, 8), out=(0, 1, 0))
    m.add("pl_props", laid("tarp", tarp, 0.64, 9.0), laid("tarp", tarp.inside_out().at(0, -0.006, 0), 0.64, 9.0))
    a = np.linspace(-1.60, 1.60, 61)
    top = np.stack([a, sag(a, 1.14), 0 * a + 1.145], -1)
    low = top - np.stack([0 * a, 0.13 + 0.07 * np.abs(np.sin((a + 1.60) / 0.32 * np.pi)), -0.012 * np.sin(a * 13)], -1)
    hem = oriented(np.concatenate([top, low]), np.tile([0, 0.2, 1.0], (122, 1)), quads(2, 61))
    m.add("pl_props", laid("tarp", hem, 0.64, 9.0), laid("tarp", hem.inside_out().at(0, 0, -0.004), 0.64, 9.0))
    y = {FRONT: 2.43, BACK: 2.28}
    iron = [tube([(s * 1.52, 0, z), (s * 1.515, y[z], z)], 0.017, 7) for s in (-1, 1) for z in y]
    iron += [tube([(-1.56, y[z], z), (1.56, y[z], z)], 0.014, 6) for z in y] + [tube([(s * 1.52, y[FRONT], FRONT), (s * 1.52, y[BACK], BACK)], 0.014, 6) for s in (-1, 1)]
    props(m, "blue", *iron)
    for x, z in ((-0.72, 0.15), (0.72, 0.10)):
        lamp(m, x, 1.93, z, 0.30)


def kitchen(m):
    """From left to right: the big pot, the hot plate with tortillas, bowls with what belongs on top, three jars."""
    y = H + 0.012
    x = -0.86
    props(m, "black", lathe([(0.20, 0.0), (0.22, 0.02), (0.20, 0.07), (0.17, 0.07)], 14).at(x, y, -0.02))
    props(m, "clay", lathe([(0.0, 0.05), (0.15, 0.06), (0.245, 0.15), (0.275, 0.25), (0.25, 0.345), (0.268, 0.37), (0.262, 0.382), (0.240, 0.375), (0.232, 0.34), (0.245, 0.31)], 26).at(x, y, -0.02), size=0.35)
    props(m, "clay", *[tube(curve([(x + s * 0.262, y + 0.24, -0.02), (x + s * 0.325, y + 0.26, -0.02), (x + s * 0.325, y + 0.33, -0.02), (x + s * 0.255, y + 0.34, -0.02)], 0.03, 3), 0.016, 7) for s in (-1, 1)], size=0.3)
    props(m, "chili", disc(0.242, 20).turned("x", -90).at(x, y + 0.325, -0.02), size=0.4)
    props(m, "steel", tube([(x + 0.06, y + 0.33, 0.03), (x + 0.20, y + 0.62, 0.12)], 0.006, 6), lathe([(0.0, 0.0), (0.04, 0.012), (0.05, 0.04)], 12).at(x + 0.05, y + 0.305, 0.02))
    x = -0.18
    props(m, "iron", lathe([(0.27, 0.0), (0.275, 0.09), (0.25, 0.10), (0.25, 0.02)], 18).at(x, y, -0.03), lathe([(0.335, 0.122), (0.33, 0.112), (0.0, 0.100)], 24).at(x, y, -0.03), lathe([(0.0, 0.106), (0.31, 0.116), (0.335, 0.122)], 24).inside_out().at(x, y, -0.03))
    rng = np.random.default_rng(31)
    for i, (a, r) in enumerate(((10, 0.20), (75, 0.19), (140, 0.21), (205, 0.18), (275, 0.20), (330, 0.05))):
        q = spot_(a, r)
        props(m, "corn" if i % 3 else "bread", lathe([(0.0, 0.006), (0.066, 0.005), (0.072, 0.0)], 13).turned("x", rng.uniform(-3, 3)).at(x + q[0], y + 0.116, -0.03 + q[1]), size=0.3)
    for i, (px, pz, fill_) in enumerate(((0.28, 0.24, "onion"), (0.46, 0.25, "lime"), (0.30, 0.06, "chili"), (0.48, 0.06, "tomato"))):
        props(m, "clay_dark", lathe([(0.0, 0.0), (0.045, 0.0), (0.074, 0.045), (0.078, 0.05), (0.070, 0.05), (0.066, 0.036)], 14).at(px, y, pz), size=0.3)
        props(m, fill_, lathe([(0.068, 0.038), (0.04, 0.052), (0.0, 0.058)], 12).at(px, y, pz), size=0.12)
    props(m, "enamel", *[lathe([(0.0, 0.004), (0.06, 0.004), (0.112, 0.018), (0.114, 0.022), (0.06, 0.010), (0.0, 0.010)], 16).at(0.33 + 0.004 * (i % 2), y + 0.013 * i, -0.20) for i in range(7)], size=0.25)
    props(m, "wicker", lathe([(0.0, 0.0), (0.12, 0.0), (0.155, 0.10), (0.162, 0.10), (0.15, 0.06)], 18).at(-0.50, y, 0.25), size=0.2)
    props(m, "cream", lathe([(0.150, 0.085), (0.11, 0.135), (0.05, 0.150), (0.0, 0.152)], 14).bent(lambda p: p * (1 + 0.05 * np.sin(p[:, :1] * 60 + p[:, 2:] * 40))).at(-0.50, y, 0.25), size=0.3)
    for px, drink in ((0.72, "jamaica"), (0.99, "horchata"), (1.24, "tamarind")):
        props(m, drink, lathe([(0.0, 0.006), (0.088, 0.006), (0.108, 0.03), (0.113, 0.10), (0.113, 0.21), (0.098, 0.255), (0.0, 0.257)], 20).at(px, y, 0.02), size=0.5)
        props(m, "tin", lathe([(0.078, 0.255), (0.078, 0.300), (0.088, 0.300), (0.088, 0.318), (0.0, 0.330)], 18).at(px, y, 0.02), rod((px + 0.03, y + 0.32, 0.02), (px + 0.06, y + 0.43, 0.03), 0.005, 5), size=0.3)
    props(m, "glass", *[lathe([(0.0, 0.0), (0.027, 0.0), (0.033, 0.10), (0.029, 0.10), (0.025, 0.01)], 9).at(0.68 + 0.085 * i, y, 0.27 - 0.02 * (i % 2)) for i in range(5)], size=0.3)


def round_it(m):
    """The black board, the sign under the jars, crates and a sack beside the stand, stools in front of it."""
    for name, x, y, w, tilt in (("menu", -0.94, 0.565, 0.56, 1.5), ("agua", 0.98, 0.62, 0.62, -1.0)):
        u0, v0, u1, v1 = SIGNS[name]
        h = w * (v1 - v0) * 1024 / ((u1 - u0) * 2048)
        place = lambda g: g.turned("z", tilt).at(x, y, D / 2 + 0.085)
        m.add("pl_signs", place(card(w, h, (u0, v0, u1, v1)).at(0, 0, 0.013)))
        props(m, "crate", place(box(w + 0.02, h + 0.02, 0.022, 0.003)))
    for x, y, z, yaw, cell in ((-1.86, 0.0, -0.10, 8, "crate"), (-1.82, 0.30, -0.13, -5, "crate"), (-1.88, 0.0, 0.52, 20, "box_red"), (1.92, 0.0, -0.35, -7, "box_blue"), (1.90, 0.28, -0.33, 4, "box_red")):
        g = box(0.56, 0.28, 0.38, 0.008).turned("y", yaw).at(x, y + 0.145, z)
        u0, v0, u1, v1 = PROPS[cell]
        side = np.abs(box(0.56, 0.28, 0.38, 0.008).p)
        local = box(0.56, 0.28, 0.38, 0.008).p
        across = np.where(side[:, 2] > 0.18, local[:, 0] / 0.56, local[:, 2] / 0.38) + 0.5
        m.add("pl_props", g.mapped(np.stack([lerp(u0, u1, np.clip(across, 0, 1)), lerp(v1, v0, np.clip(local[:, 1] / 0.28 + 0.5, 0, 1))], -1)))
    rng = np.random.default_rng(8)
    for i in range(11):  # corn cobs on the upper crate
        props(m, "corn" if i % 4 else "lime", lathe([(0.0, -0.10), (0.020, -0.085), (0.025, 0.0), (0.017, 0.085), (0.0, 0.10)], 7).turned("z", 90).turned("y", rng.uniform(-25, 25)).at(-1.82 + rng.uniform(-0.16, 0.16), 0.600 + 0.03 * (i > 6), -0.13 + rng.uniform(-0.12, 0.12)), size=0.2)
    sack = lathe([(0.0, 0.0), (0.19, 0.0), (0.24, 0.10), (0.22, 0.34), (0.13, 0.50), (0.10, 0.54), (0.14, 0.60)], 14).bent(lambda p: p + 0.014 * np.sin(p[:, [1, 2, 0]] * 21))
    props(m, "sack", sack.at(1.90, 0, 0.35), size=0.5)
    for x, z, yaw, cell in ((-0.55, 1.02, 10, "stool_red"), (0.28, 1.10, 40, "stool_blue"), (0.92, 0.98, -15, "stool_red")):
        legs = [rod((sx * 0.155, 0, sz * 0.155), (sx * 0.115, 0.42, sz * 0.115), 0.017, 5) for sx in (-1, 1) for sz in (-1, 1)]
        seat = [lathe([(0.0, 0.445), (0.145, 0.445), (0.158, 0.435), (0.155, 0.38), (0.145, 0.38)], 16)] + [rod((a * 0.13, 0.20, b * 0.13), (c * 0.13, 0.20, d * 0.13), 0.009, 4) for a, b, c, d in ((-1, -1, 1, -1), (1, -1, 1, 1), (1, 1, -1, 1), (-1, 1, -1, -1))]
        props(m, cell, *[g.turned("y", yaw).at(x, 0, z) for g in legs + seat])


def spot_(a, r):
    return r * np.sin(np.radians(a)), r * np.cos(np.radians(a))


def stand():
    m = Model("stand")
    for part in (table, roof, kitchen, round_it):
        part(m)
    finish(m, {}, rays=28, reach=0.7, ground=0.45, dust=weather(0.35, 0.3)).save(PLAZA)


def litter():
    """A burnt out rocket, two bottle tops, a cup, a napkin, a cob: about as much as lies on two square metres."""
    m = Model("litter")
    props(m, "broom", tube([(-0.42, 0.008, 0.10), (0.05, 0.012, 0.02), (0.36, 0.010, -0.02)], 0.0045, 5), size=0.3)
    props(m, "tubes", lathe([(0.0, -0.075), (0.013, -0.075), (0.013, 0.075), (0.0, 0.075)], 8).turned("z", 84).turned("y", 8).at(0.33, 0.018, 0.0), size=0.12)
    props(m, "cable", lathe([(0.0, 0.0), (0.0135, 0.0), (0.0135, 0.03)], 8).turned("z", -96).turned("y", 8).at(0.40, 0.018, -0.01), size=0.3)
    for x, z, cell in ((-0.62, -0.50, "brass"), (0.66, 0.44, "red")):
        props(m, cell, lathe([(0.0, 0.006), (0.012, 0.006), (0.0155, 0.0)], 9).at(x, 0, z), size=0.3)
    props(m, "cream", lathe([(0.0, 0.0), (0.026, 0.0), (0.035, 0.085), (0.032, 0.085), (0.024, 0.006)], 11).turned("z", 84).turned("y", 50).at(-0.20, 0.034, -0.62), size=0.3)
    rng = np.random.default_rng(2)
    napkin = grid(lambda a, b: np.stack([a, 0.012 + 0.014 * np.sin(a * 61) * np.cos(b * 47) + 0.008 * np.sin(a * 23 + b * 31), b], -1), np.linspace(-0.07, 0.07, 6), np.linspace(-0.06, 0.06, 6), out=(0, 1, 0))
    props(m, "chalk", napkin.turned("y", 33).at(0.55, 0.004, -0.55), size=0.3)
    props(m, "bread", lathe([(0.0, -0.075), (0.012, -0.07), (0.016, 0.0), (0.011, 0.07), (0.0, 0.075)], 7).turned("z", 90).turned("y", rng.uniform(0, 90)).at(-0.75, 0.016, 0.35), size=0.2)
    finish(m, {}, rays=12, reach=0.1, ground=0.3).save(PLAZA)


def confetti():
    """Paper that fell two days ago and paper that fell just now, as it lies on two square metres. The wind just lifts its edges."""
    s, rng = Sheet("confetti"), np.random.default_rng(14)
    for i in range(64):
        r, a = 1.05 * np.sqrt(rng.random()), rng.uniform(0, 2 * np.pi)
        w, h, yaw, lift = rng.uniform(0.006, 0.013), rng.uniform(0.008, 0.022), rng.uniform(0, np.pi), rng.uniform(0.002, 0.007, 4)
        c, q = np.cos(yaw), np.sin(yaw)
        p = np.array([(x * c - z * q + r * np.cos(a), y, x * q + z * c + r * np.sin(a)) for (x, z), y in zip(((-w, -h), (w, -h), (w, h), (-w, h)), lift)])
        u0, v0, u1, v1 = PAPER["strip_%d" % rng.integers(5)]
        uv = (lerp(u0, u1, rng.uniform(0.2, 0.8)), lerp(v0, v1, rng.uniform(0.3, 0.7)))
        s.add("pl_paper", p[None], (rng.normal(0, 0.12), 1, rng.normal(0, 0.12)), uv, (rng.uniform(0.75, 1.0), rng.uniform(0.55, 1.0), 0), hold=np.array([[0.985, 0.985, 0.95, 0.95]]))
    s.save()


MODELS = {"stand": stand, "litter": litter, "confetti": confetti}
