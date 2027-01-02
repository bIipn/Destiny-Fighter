"""The parish church: a plain front of pale stone, two towers of different height, the old doors open.

Built looking toward +Z with the middle of the door at x = 0 and the platform before it at y = 0; the scene turns it toward the circle.
"""

from atlas import LIT
from parts.tools import *
from sizes import *

LOW = -ATRIO  # the street
EAVE, TOP = EAVES - ATRIO, GABLE - ATRIO
TX = NAVE / 2 + TOWER / 2  # the middle of a tower
FRONT = 0.32  # the towers stand this far in front of the nave
STONE = {"pl_stone": 4.0, "pl_cut": 2.0, "pl_white": 4.0, "pl_wood": 2.0, "pl_tiles": 3.0}


def gable():
    half = [(NAVE / 2, EAVE), (3.05, EAVE), (2.95, EAVE + 0.28), (2.62, EAVE + 0.62), (2.15, EAVE + 0.80), (1.70, EAVE + 0.86), (1.66, EAVE + 1.06), (1.30, EAVE + 1.10), (0.80, EAVE + 1.32), (0.45, TOP - 0.10), (0.0, TOP)]
    return np.array(half + [(-x, y) for x, y in half[-2::-1]])


def front(m):
    """The wall between the towers, with the door, the round window and everything carved about them."""
    line = gable()
    wall = np.concatenate([[(-NAVE / 2, LOW), (NAVE / 2, LOW)], line])
    window = circle(0.50, 24, 0, 5.62)
    pts = lattice(-NAVE / 2 + 0.3, NAVE / 2 - 0.3, LOW + 0.3, EAVE, 1.0)
    pts = pts[[not (abs(x) < DOOR_W / 2 + 0.15 and y < DOOR_H + 0.15) and np.hypot(x, y - 5.62) > 0.62 for x, y in pts]]
    m.add("pl_stone", warped(plate(wall, 0.75, 0.025, holes=[arch(DOOR_W, DOOR_H), window], extra=pts).at(0, 0, -0.375), 0.006, 2.5, 3))
    m.add("pl_cut", sweep([(-0.03, -0.36), (0.12, -0.36), (0.16, -0.30), (0.16, 0.30), (0.12, 0.36), (-0.03, 0.36)], np.c_[line, np.full(len(line), -0.30)], up=(0, 0, 1)))
    # round the door
    m.add("pl_cut", plate(ring(DOOR_W, DOOR_H, 0.26), 0.16, 0.035).at(0, 0, 0.02), plate(ring(DOOR_W + 0.10, DOOR_H + 0.05, 0.09), 0.24, 0.03).at(0, 0, 0.02))
    m.add("pl_cut", plate([(-0.15, DOOR_H - 0.06), (0.15, DOOR_H - 0.06), (0.22, DOOR_H + 0.44), (-0.22, DOOR_H + 0.44)], 0.30, 0.03).at(0, 0, 0.06))
    for s in (-1, 1):
        x = s * (DOOR_W / 2 + 0.56)
        m.add("pl_cut", blocks(0.42, 3.86, 0.30, 0.48, 0.02, 11 + s).at(x, 0, 0.02), moulding(FOOT, 0.42, 0.30, x, 0, 0.02), moulding(BAND_, 0.42, 0.30, x, 3.62, 0.02))
        m.add("pl_cut", plate(rect(0.20, 2.5, 0.03), 0.05, 0.02).at(x, 2.0, 0.18))  # a raised field on the pilaster
        m.add("pl_cut", lathe([(0.0, 0), (0.15, 0.02), (0.13, 0.10), (0.06, 0.16), (0.15, 0.34), (0.14, 0.46), (0.05, 0.56), (0.0, 0.60)], 14).at(x, 4.56, 0.12))
    m.add("pl_cut", box(3.46, 0.34, 0.36, 0.015).at(0, 4.03, 0.02), moulding(CORNICE, 3.40, 0.32, 0, 4.20, 0.02))
    for i in range(17):
        m.add("pl_cut", box(0.09, 0.09, 0.10, 0.008).at(-1.60 + i * 0.20, 4.16, 0.26))
    m.add("pl_cut", box(0.62, 0.72, 0.10, 0.02).at(0, 4.92, 0.02), box(0.11, 0.56, 0.12, 0.015).at(0, 4.92, 0.06), box(0.36, 0.11, 0.12, 0.015).at(0, 5.00, 0.06))  # a plain cross
    hoop = np.radians(np.arange(0, 360, 15))
    m.add("pl_cut", sweep([(-0.02, -0.10), (0.14, -0.10), (0.18, -0.05), (0.18, 0.06), (0.10, 0.14), (-0.02, 0.14)], np.stack([0.50 * np.cos(hoop), 5.62 + 0.50 * np.sin(hoop), 0 * hoop], -1), up=(0, 0, 1), closed_path=True))
    for a in range(4):  # lead bars in the window
        q = turn("z", 45 * a) @ np.array([0.5, 0, 0])
        props(m, "iron", rod(q + (0, 5.62, -0.35), -q + (0, 5.62, -0.35), 0.016, 5))
    m.add("pl_room", card(1.05, 1.05, LIT["glass"]).at(0, 5.62, -0.42))
    # the cross on the gable
    m.add("pl_cut", box(0.46, 0.30, 0.46, 0.02).at(0, TOP + 0.20, -0.30), box(0.13, 1.05, 0.13, 0.02).at(0, TOP + 0.84, -0.30), box(0.62, 0.13, 0.13, 0.02).at(0, TOP + 1.04, -0.30))
    m.add("pl_cut", ledge(FOOT, -NAVE / 2, -DOOR_W / 2 - 0.80, 0, 0.0), ledge(FOOT, DOOR_W / 2 + 0.80, NAVE / 2, 0, 0.0))


def leaf(w, h, s):
    """One leaf of the door: frame, four fields, iron studs. The hinge is at x = 0, it reaches toward s."""
    top = np.linspace(0, 1, 9)
    out = np.array([(0, 0.02), (w, 0.02), (w, h - 0.02)] + [(w * (1 - t), h - w + w * np.sqrt(max(0.0, 1 - t * t))) for t in top[1:]])
    g = [plate(out, 0.06, 0.006)]
    for y0, y1 in ((0.20, 0.95), (1.10, 1.85), (2.0, 2.58)):
        for x0, x1 in ((0.14, w / 2 - 0.04), (w / 2 + 0.04, w - 0.12)):
            for z in (-0.035, 0.035):
                g.append(plate(rect(x1 - x0, y1 - y0, 0.01, 1, (x0 + x1) / 2, (y0 + y1) / 2), 0.05, 0.02).at(0, 0, z))
    g = join(g)
    return g if s > 0 else g.scaled(-1, 1, 1)


def doors(m):
    for s in (-1, 1):
        m.add("pl_door", leaf(DOOR_W / 2, DOOR_H, -s).turned("y", s * 112).at(s * DOOR_W / 2, 0, -0.55))


def nave(m):
    """As much of the inside as the door lets you see: benches, white walls, the altar full of candles."""
    w, d, h = 6.4, 11.0, 5.4
    m.add("pl_white", grid(lambda a, b: np.stack([0 * a - w / 2, b, -0.75 - a], -1), np.linspace(0, d, 8), np.linspace(0, h, 5), out=(1, 0, 0)), grid(lambda a, b: np.stack([0 * a + w / 2, b, -0.75 - a], -1), np.linspace(0, d, 8), np.linspace(0, h, 5), out=(-1, 0, 0)))
    m.add("pl_white", grid(lambda a, b: np.stack([b, 0 * a + h, -0.75 - a], -1), np.linspace(0, d, 8), np.linspace(-w / 2, w / 2, 5), out=(0, -1, 0)))
    m.add("pl_cut", grid(lambda a, b: np.stack([b, 0 * a, 0.0 - a], -1), np.linspace(0, d + 0.75, 10), np.linspace(-w / 2, w / 2, 5), out=(0, 1, 0)))
    m.add("pl_room", card(w, h, LIT["altar"]).at(0, h / 2, -0.75 - d))
    for i in range(5):
        for s in (-1, 1):
            x, z = s * 1.9, -3.2 - i * 1.35
            m.add("pl_door", box(1.9, 0.05, 0.36, 0.01).at(x, 0.46, z), box(1.9, 0.42, 0.04, 0.01).at(x, 0.72, z - 0.20), *[box(0.05, 0.9, 0.42, 0.01).at(x + k * 0.92, 0.45, z - 0.02) for k in (-1, 1)])
    for s in (-1, 1):  # stands with candles on both sides of the way in
        for k in range(3):
            props(m, "iron", rod((s * 1.25, 0, -2.0 - k * 2.6), (s * 1.25, 1.25, -2.0 - k * 2.6), 0.02, 6), box(0.5, 0.03, 0.22, 0.008).at(s * 1.25, 1.25, -2.0 - k * 2.6))
            for j in range(5):
                x, z = s * 1.25 + (j - 2) * 0.10, -2.0 - k * 2.6
                m.add("pl_room", lathe([(0.016, 0), (0.016, 0.14 + 0.05 * (j % 3))], 6).mapped_box(LIT["wax"]).at(x, 1.27, z))
                m.add("pl_lit", lathe([(0.001, 0), (0.016, 0.025), (0.001, 0.075)], 6).mapped_box(LIT["bulb"]).at(x, 1.42 + 0.05 * (j % 3), z))


def tower(m, s, tall):
    """s: -1 the left one, 1 the right one (seen from the circle)."""
    x, z, w = s * TX, FRONT - TOWER / 2, TOWER
    high = EAVE - LOW + 0.15
    wall = plate([(-w / 2, 0), (w / 2, 0), (w / 2, high), (-w / 2, high)], 0.3, 0.01, extra=lattice(0.75 - w / 2, w / 2 - 0.75, 0.7, high - 0.7, 0.8), back=False).at(0, LOW, w / 2 - 0.15)
    for a in (0, 90, -90):
        m.add("pl_stone", warped(wall.turned("y", a).at(x, 0, z), 0.01, 3.0, 7 + s))
    for a in (-1, 1):  # quoins
        m.add("pl_cut", blocks(0.46, EAVE - LOW, 0.12, 0.42, 0.018, 31 + a + 3 * s).at(x + a * (w / 2 - 0.21), LOW, z + w / 2 + 0.02))
    m.add("pl_cut", moulding(FOOT, w, w, x, 0, z, 1.1), moulding(CORNICE, w, w, x, EAVE, z, 1.15), moulding(BAND_, w, w, x, 2.95, z))
    m.add("pl_cut", plate(rect(0.62, 1.06, 0.02, 1, 0, 2.0 if s > 0 else 1.9), 0.10, 0.02, holes=[rect(0.34, 0.78, 0.01, 1, 0, 2.0 if s > 0 else 1.9)]).at(x, 0, z + w / 2 + 0.02))
    props(m, "black", card(0.36, 0.80).at(x, 2.0 if s > 0 else 1.9, z + w / 2 + 0.012))
    for a in (-1, 1):  # spouts that throw the rain clear of the wall
        m.add("pl_cut", sweep([(-0.08, 0), (0.08, 0), (0.08, 0.10), (0.05, 0.10), (0.05, 0.04), (-0.05, 0.04), (-0.05, 0.10), (-0.08, 0.10)], [(x + a * 1.1, EAVE - 0.28, z + w / 2 - 0.1), (x + a * 1.1, EAVE - 0.36, z + w / 2 + 0.55)]))
    y = EAVE + 0.44
    if tall:
        clock(m, x, 4.42, z + w / 2 + 0.03)
        b, h, t = 2.95, 2.55, 0.50
        m.add("pl_cut", box(w - 0.1, 0.30, w - 0.1, 0.02).at(x, y + 0.02, z))
        y += 0.17
        side = plate(np.array([(-b / 2, 0), (b / 2, 0), (b / 2, h), (-b / 2, h)]), t, 0.02, holes=[arch(1.20, 2.10, y=0.10)]).at(0, 0, b / 2 - t / 2)
        for a in range(4):
            m.add("pl_stone", side.turned("y", 90 * a).at(x, y, z))
            m.add("pl_cut", plate(ring(1.20, 2.10, 0.14), 0.10, 0.02).at(0, 0.10, b / 2 + 0.01).turned("y", 90 * a).at(x, y, z))
            m.add("pl_cut", blocks(0.34, h - 0.05, 0.34, 0.5, 0.02, 50 + a).turned("y", 0).at(b / 2 - 0.10, 0, b / 2 - 0.10).turned("y", 90 * a).at(x, y, z))
        m.add("pl_cut", moulding(BAND_, b, b, x, y + 1.40, z, 0.9), moulding(CORNICE, b + 0.1, b + 0.1, x, y + h, z))
        m.add("pl_white", box(b - 0.2, 0.06, b - 0.2, 0.01).at(x, y + h - 0.06, z))
        bell(m, x, y + 1.62, z)
        y += h + 0.34
        for a in range(4):
            q = turn("y", 90 * a) @ np.array([b / 2 - 0.05, 0, b / 2 - 0.05])
            m.add("pl_cut", lathe([(0.14, 0), (0.16, 0.10), (0.07, 0.16), (0.13, 0.32), (0.05, 0.50), (0.0, 0.62)], 10).at(x + q[0], y, z + q[2]))
        dome = [(1.22, 0), (1.24, 0.34), (1.30, 0.38)] + [(1.24 * np.cos(t), 0.42 + 1.18 * np.sin(t)) for t in np.radians((0, 14, 28, 42, 56, 68, 78))]
        m.add("pl_white", lathe(dome, 24).at(x, y, z))
        m.add("pl_cut", lathe([(0.30, 0), (0.30, 0.08), (0.20, 0.10), (0.20, 0.46), (0.28, 0.50), (0.26, 0.56), (0.12, 0.74), (0.05, 0.84), (0.0, 0.86)], 14).at(x, y + 1.55, z))
        props(m, "iron", box(0.045, 0.85, 0.045, 0.006).at(x, y + 2.78, z), box(0.46, 0.045, 0.045, 0.006).at(x, y + 2.94, z))
    else:
        rng = np.random.default_rng(12)  # the mason went home here
        for i in range(24):
            a = i / 24 * 4
            k, f = int(a), a % 1 - 0.5
            q = turn("y", 90 * k) @ np.array([f * (w - 0.5), 0, w / 2 - 0.30])
            tall_ = rng.choice([0, 1, 1, 2, 2, 3]) if i % 6 else 3
            for j in range(tall_):
                m.add("pl_cut" if rng.random() < 0.4 else "pl_stone", box(rng.uniform(0.46, 0.62), 0.30, rng.uniform(0.40, 0.52), 0.02).turned("y", 90 * k + rng.uniform(-3, 3)).at(x + q[0], y + 0.13 + j * 0.305, z + q[2]))
        m.add("pl_white", box(w - 0.3, 0.1, w - 0.3, 0.02).at(x, y - 0.02, z))
        for a in (-1, 1):  # a beam on two posts carries the small bell
            m.add("pl_wood", box(0.14, 2.0, 0.14, 0.015).at(x + a * 0.62, y + 1.0, z))
        m.add("pl_wood", box(1.7, 0.16, 0.16, 0.02).at(x, y + 2.02, z))
        bell(m, x, y + 1.92, z, 0.55)


def bell(m, x, y, z, k=1.0):
    """A bronze bell under its yoke, hung at y."""
    out = np.array([(0.45, -0.74), (0.44, -0.70), (0.37, -0.62), (0.29, -0.46), (0.25, -0.22), (0.20, -0.07), (0.10, 0.0), (0.0, 0.02)]) * k
    skin = lathe(out, 24)
    props(m, "iron", *[g.at(x, y, z) for g in (skin, skin.scaled(0.93, 1, 0.93).inside_out(), rod((-0.6 * k, 0.10 * k, 0), (0.6 * k, 0.10 * k, 0), 0.05 * k, 8), lathe([(0.0, -0.86 * k), (0.06 * k, -0.80 * k), (0.02 * k, -0.68 * k), (0.02 * k, -0.1 * k)], 8))])


def clock(m, x, y, z):
    """The town's clock, lit from behind."""
    a = np.radians(np.arange(0, 360, 15))
    m.add("pl_room", disc(0.47, 32, LIT["clock"]).at(x, y, z))
    m.add("pl_cut", sweep([(-0.02, -0.06), (0.13, -0.06), (0.15, 0.0), (0.12, 0.07), (-0.02, 0.07)], np.stack([x + 0.47 * np.cos(a), y + 0.47 * np.sin(a), 0 * a + z], -1), up=(0, 0, 1), closed_path=True))


def around_it(m):
    """Steps full width, the platform, and the wall of the churchyard with its hanging curves."""
    g = steps(STAIR_W, STEPS, RISE, TREAD, PLATFORM, 5)
    m.add("pl_cut", g.at(0, LOW, 0))
    m.add("pl_slab_walk", grid(lambda a, b: np.stack([a, 0 * a + 0.001, b], -1), np.linspace(-STAIR_W / 2, STAIR_W / 2, 12), np.linspace(0, PLATFORM - 0.9, 4), out=(0, 1, 0)))
    for s in (-1, 1):
        edge = s * (STAIR_W / 2 + 0.24)
        z1 = PLATFORM + (STEPS - 1) * TREAD
        m.add("pl_cut", plate([(-PLATFORM, LOW), (-PLATFORM, 0.34), (-PLATFORM + 0.0, 0.34), (-z1 - 0.25, LOW + 0.42), (-z1 - 0.25, LOW)][::-1], 0.44, 0.03).turned("y", 90).at(edge, 0, 0))
        for zz, y in ((z1 + 0.35, LOW), (PLATFORM - 0.1, LOW)):
            h = 1.15 if y == LOW and zz > PLATFORM else 2.0
            m.add("pl_cut", blocks(0.56, h, 0.56, 0.4, 0.02, int(60 + zz * 3 + s)).at(edge, y, zz), moulding(BAND_, 0.56, 0.56, edge, y + h, zz, 1.1))
            m.add("pl_cut", lathe([(0.13, 0), (0.15, 0.05), (0.10, 0.10), (0.19, 0.22), (0.22, 0.34), (0.18, 0.46), (0.07, 0.55), (0.0, 0.57)], 16).at(edge, y + h + 0.13, zz))
        for i in range(3):  # wall with curves that hang like a rope between the posts
            a, b = edge + s * (0.3 + i * 2.5), edge + s * (0.3 + (i + 1) * 2.5 - 0.5)
            t = np.linspace(0, 1, 13)
            top = np.stack([lerp(a, b, t), 0.52 - 0.42 * np.sin(np.pi * t)], -1)
            m.add("pl_white", plate(np.concatenate([[(a, LOW), (b, LOW)], top[::-1]]), 0.34, 0.02, extra=lattice(min(a, b) + 0.2, max(a, b) - 0.2, LOW + 0.2, -0.2, 0.7)).at(0, 0, PLATFORM - 0.1))
            m.add("pl_cut", sweep([(-0.22, 0), (0.22, 0), (0.22, 0.06), (-0.22, 0.09)], np.c_[top, np.full(13, PLATFORM - 0.1)]))
            c = b + s * 0.25
            m.add("pl_cut", blocks(0.5, 1.75, 0.5, 0.42, 0.02, 80 + i + s).at(c, LOW, PLATFORM - 0.1), moulding(BAND_, 0.5, 0.5, c, LOW + 1.75, PLATFORM - 0.1), lathe([(0.30, 0), (0.0, 0.48)], 4).turned("y", 45).at(c, LOW + 1.88, PLATFORM - 0.1))


def church():
    m = Model("church")
    front(m)
    doors(m)
    nave(m)
    tower(m, -1, True)
    tower(m, 1, False)
    for s in (-1, 1):  # the long walls behind, for whoever looks past the towers
        m.add("pl_white", box(0.4, EAVE - LOW - 0.4, 9.0, 0.03, 1).at(s * (NAVE / 2 + 0.3), (EAVE + LOW) / 2 - 0.2, -TOWER - 4.2))
    around_it(m)
    finish(m, STONE | {"pl_door": 1.0, "pl_slab_walk": 2.0}, rays=32, reach=1.6, ground=0.3, dust=weather(0.45, 0.8, LOW)).save(PLAZA)


MODELS = {"church": church}
