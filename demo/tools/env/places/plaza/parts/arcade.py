"""The arcade: three old houses with arches in front and shops behind them, and the lane between the second and the third.

Local coordinates: the front of the arches is z = 0 and looks toward +Z, the shops lie at z = -DEEP; x runs against the world's x.
"""

from atlas import LIT, SIGNS
from parts.plants import Leaves, grow
from parts.tools import *
from sizes import *

DEEP = SHOPS - ARCADE
THICK = 0.42  # the front wall
TOP = 2.95  # of the arches
CEIL = 3.38


def quad(w, h, uv, nx=1, ny=1):
    return card(w, h, uv, nx, ny)


def half_arches(x0, x1, bays, gap, rise, top):
    """The lower edge of a front on pillars, from left to right, and the middle of each arch. gap: width of a pillar."""
    step = (x1 - x0) / bays
    w = step - gap
    edge, middles = [], []
    for i in range(bays):
        c = x0 + step * (i + 0.5)
        t = np.linspace(np.pi, 0, 15)
        edge += [(c + w / 2 * np.cos(a), top - w / 2 * rise * (1 - np.sin(a))) for a in t]
        middles.append(c)
    return edge, middles, w


def front(m, wall, x0, x1, bays, gap, rise, height, holes, seed, step=0.85):
    """The plastered wall over the arches, with holes for windows, and the mouldings round the arches."""
    edge, mids, w = half_arches(x0, x1, bays, gap, rise, TOP)
    spring = TOP - w / 2 * rise
    outline = [(x0, spring)] + edge + [(x1, spring), (x1, height), (x0, height)]
    g = plate(outline, THICK, 0.02, holes=holes, extra=lattice(x0 + 0.3, x1 - 0.3, 3.3, height - 0.25, step)).at(0, 0, -THICK / 2)
    m.add(wall, warped(g, 0.012, 3.0, seed))
    for c in mids:
        t = np.linspace(np.pi, 0, 17)
        arc = np.stack([c + w / 2 * np.cos(t), TOP - w / 2 * rise * (1 - np.sin(t)), np.full(17, 0.0)], -1)
        m.add("pl_cut", sweep([(0.0, -0.03), (0.0, 0.05), (0.13, 0.05), (0.15, 0.03), (0.15, -0.03)], arc, up=(0, 0, 1)))
    return mids, w, spring


def pillar(m, x, spring, kind, seed):
    """What the arches stand on: a round column, or a square pier of cut stone."""
    z = -THICK / 2
    if kind == "round":
        m.add("pl_cut", box(0.56, 0.16, 0.56, 0.02, 1).at(x, WALK + 0.08, z))
        m.add("pl_cut", lathe([(0.26, 0), (0.28, 0.03), (0.28, 0.08), (0.235, 0.11), (0.225, 0.14), (0.215, 0.20), (0.212, 0.8), (0.196, spring - WALK - 0.52), (0.19, spring - WALK - 0.44), (0.225, spring - WALK - 0.42), (0.225, spring - WALK - 0.38), (0.19, spring - WALK - 0.35), (0.20, spring - WALK - 0.28), (0.27, spring - WALK - 0.20), (0.27, spring - WALK - 0.16)], 18).at(x, WALK + 0.16, z))
        m.add("pl_cut", box(0.60, 0.14, 0.56, 0.02, 1).at(x, spring - 0.07, z))
    else:
        w = {"pier": 0.56, "thin": 0.50}[kind]
        m.add("pl_cut", blocks(w, spring - WALK - 0.16, 0.50, 0.42, 0.016, seed).at(x, WALK, z))
        m.add("pl_cut", box(w + 0.12, 0.16, 0.60, 0.02, 1).at(x, spring - 0.08, z), box(w + 0.12, 0.26, 0.60, 0.02, 1).at(x, WALK + 0.13, z))


def walk(m, x0, x1, wall, dado, seed, ends=()):
    """Under the arches: tiles on the floor, a ceiling on beams, the painted wall behind with a dark band along its foot."""
    L, c = x1 - x0, (x0 + x1) / 2
    grid_ = lambda y, up, nx=12, nz=4: oriented(np.stack(np.meshgrid(np.linspace(x0, x1, nx), [y], np.linspace(-DEEP, 0.55 if up > 0 else -THICK, nz), indexing="ij"), -1).reshape(-1, 3), np.tile([0, up, 0.0], (nx * nz, 1)), quads(nx, nz))
    m.add("pl_tilefloor", grid_(WALK, 1))
    m.add("pl_cut", *[box(1.14, WALK + 0.06, 0.34, 0.02, 1).at(x0 + 0.58 + i * 1.16, WALK / 2 - 0.028, 0.55) for i in range(int(L / 1.16))])
    m.add("pl_wood", grid_(CEIL + 0.10, -1))
    m.add("pl_wood", *[box(0.13, 0.17, DEEP - THICK + 0.1, 0).at(x, CEIL + 0.02, (-DEEP - THICK) / 2) for x in np.arange(x0 + 0.35, x1 - 0.1, 0.72)])
    for s in ends:  # the neighbour's wall at the end of the walk. s: 1 at x0, -1 at x1
        g = plate([(0, WALK), (DEEP, WALK), (DEEP, CEIL + 0.1), (0, CEIL + 0.1)], 0.3, 0.01, extra=lattice(0.5, DEEP - 0.5, 1.25, CEIL - 0.5, 0.8), back=False).at(0, 0, -0.15)
        end = lambda q: q.turned("y", 90).at(x0 + 0.02, 0, 0) if s > 0 else q.turned("y", -90).at(x1 - 0.02, 0, -DEEP)
        m.add(wall, end(g))
        m.add("pl_props", of(dado, end(box(DEEP, 0.92, 0.02, 0.004).at(DEEP / 2, WALK + 0.46, 0.01)), size=1.3))


def back_wall(m, x0, x1, wall, dado, holes, seed):
    """The wall of the shops, with its openings."""
    g = plate([(x0, WALK), (x1, WALK), (x1, CEIL + 0.1), (x0, CEIL + 0.1)], 0.30, 0.012, holes=holes, extra=lattice(x0 + 0.3, x1 - 0.3, 0.5, 3.1, 0.9), back=False).at(0, 0, -DEEP - 0.15)
    m.add(wall, g)
    edges = sorted([x0] + [x for h in holes for x in (min(h, key=lambda q: q[0])[0] - 0.14, max(h, key=lambda q: q[0])[0] + 0.14)] + [x1])
    for a, b in zip(edges[::2], edges[1::2]):
        if b - a > 0.15:
            m.add("pl_props", of(dado, box(b - a, 0.92, 0.02, 0.004).at((a + b) / 2, WALK + 0.46, -DEEP + 0.01), size=1.3))


def opening(x, w, h):
    return rect(w, h, 0.0, 1, x, WALK + h / 2)


def frame(m, x, y, w, h, z, band=0.13, out=0.05, sill=True):
    """A frame of cut stone round a window or a door."""
    m.add("pl_cut", plate([(x - w / 2 - band, y), (x - w / 2, y), (x - w / 2, y + h), (x + w / 2, y + h), (x + w / 2, y), (x + w / 2 + band, y), (x + w / 2 + band, y + h + band), (x - w / 2 - band, y + h + band)], out * 2, 0.012).at(0, 0, z))
    if sill:
        m.add("pl_cut", box(w + 2 * band + 0.16, 0.10, 0.26, 0.02, 1).at(x, y - 0.05, z + 0.06))


def room(m, x, w, h, kind, deep=1.5):
    """A shop: a lit picture at the back, sides that take their colour from its edge, a counter and a lamp."""
    u0, v0, u1, v1 = LIT[kind]
    z, y = -DEEP - 0.3 - deep, WALK + h / 2
    m.add("pl_room", quad(w + 0.3, h + 0.1, (u0, v0, u1, v1)).at(x, y, z))
    edge = (u1 - u0) * 0.05
    for s, u in ((-1, u0), (1, u1 - edge)):
        m.add("pl_room", quad(deep + 0.06, h + 0.1, (u, v0, u + edge, v1)).turned("y", -s * 90).at(x + s * (w / 2 + 0.14), y, z + deep / 2))
    m.add("pl_wood", box(w + 0.3, 0.03, deep + 0.1, 0).at(x, WALK + 0.005, z + deep / 2), box(w + 0.3, 0.03, deep + 0.1, 0).at(x, WALK + h + 0.05, z + deep / 2))


def counter(m, x, w, goods, seed):
    rng = np.random.default_rng(seed)
    z = -DEEP - 0.55
    m.add("pl_wood", box(w, 0.06, 0.55, 0.012).at(x, WALK + 1.0, z), box(w - 0.1, 0.94, 0.42, 0.006).at(x, WALK + 0.48, z))
    for i in range(goods):
        q = x + (i + 0.5) / goods * w - w / 2
        jar(m, q, WALK + 1.03, z + rng.uniform(-0.1, 0.1), rng.uniform(0.8, 1.15), ("jamaica", "horchata", "tamarind", "lime", "corn")[i % 5])


def jar(m, x, y, z, k, cell):
    """A big jar of glass with something good in it, and a lid."""
    m.add("pl_props", of(cell, lathe([(0.0, 0), (0.10 * k, 0.0), (0.115 * k, 0.02), (0.115 * k, 0.22 * k), (0.07 * k, 0.27 * k), (0.07 * k, 0.30 * k)], 12).at(x, y, z)), of("tin", lathe([(0.08 * k, 0.29 * k), (0.08 * k, 0.325 * k), (0.0, 0.33 * k)], 12).at(x, y, z)))


def doors(m, x, w, h, z, cell="pl_green", ajar=(0, 0), y=WALK):
    """Two leaves of old wood with three panels each, a little open if they like."""
    for s, a in zip((-1, 1), ajar):
        ww = w / 2 - 0.01
        leaf = [box(ww, h, 0.045, 0).at(-s * ww / 2, h / 2, 0)]
        for y0, y1 in ((0.10, 0.62), (0.72, 1.30), (1.40, h - 0.12)):
            leaf.append(raised(ww - 0.16, y1 - y0).at(-s * ww / 2, (y0 + y1) / 2, 0.0225))
        m.add(cell, *[g.turned("y", -s * a).at(x + s * w / 2, y, z) for g in leaf])
        m.add("pl_props", of("brass", lathe([(0.012, 0), (0.012, 0.03), (0.026, 0.045), (0.0, 0.06)], 8).turned("x", 90).at(-s * (ww - 0.07), 1.05, 0.03).turned("y", -s * a).at(x + s * w / 2, y, z)))


def shutter(m, x, w, h, z):
    """A roller shutter of tin, half rolled up over the door."""
    n_ = int(h / 0.075)
    p = np.array([(WALK + h - i * 0.0375, 0.012 * (i % 2)) for i in range(n_ * 2 + 1)])
    sheet = sweep(np.stack([p[:, 1], p[:, 0]], -1), [(x - w / 2, 0, z), (x + w / 2, 0, z)], up=(0, 1, 0), closed_section=False)
    m.add("pl_props", of("tin", sheet, size=0.9))


def railing(m, x0, x1, y, z0, z1, high=1.0):
    """Wrought iron round a balcony: bars with a belly, a rail, a ring here and there. From the wall at z0 out to z1."""
    path = [(x0, z0), (x0, z1), (x1, z1), (x1, z0)]
    iron = []
    for (ax, az), (bx, bz) in zip(path, path[1:]):
        L = np.hypot(bx - ax, bz - az)
        k = max(2, int(L / 0.115))
        out = np.array([bz - az, ax - bx]) / L * (-1 if z1 > z0 and bx > ax else 1)
        out = np.array([0, 1.0]) if abs(bx - ax) > 0.1 else np.array([np.sign(ax - (x0 + x1) / 2), 0])
        for i in range(k + (1 if (bx, bz) == path[-1] else 0)):
            t = i / k
            x, z = lerp(ax, bx, t), lerp(az, bz, t)
            thick = 0.022 if i == 0 else 0.011
            belly = 0 if i == 0 else 0.055
            q = [(x, y, z), (x + out[0] * belly, y + 0.22, z + out[1] * belly), (x + out[0] * belly, y + 0.42, z + out[1] * belly), (x, y + high, z)]
            iron += [bar(a, b, thick) for a, b in (zip(q, q[1:]) if belly else [(q[0], q[-1])])]
        for h, w, d in ((high, 0.042, 0.016), (high - 0.11, 0.012, 0.012), (0.03, 0.026, 0.014)):
            iron.append(bar((ax, y + h, az), (bx, y + h, bz), w if abs(bx - ax) < 0.1 else d, d if abs(bx - ax) < 0.1 else w))
    m.add("pl_props", of("iron", *iron))


def balcony(m, x, w, y, deep=0.62, seed=1):
    """A slab of stone on brackets, and its railing."""
    m.add("pl_cut", box(w, 0.10, deep + 0.08, 0.02, 1).at(x, y - 0.05, deep / 2), box(w - 0.12, 0.07, deep, 0.01).at(x, y - 0.13, deep / 2 - 0.03))
    for q in np.linspace(x - w / 2 + 0.25, x + w / 2 - 0.25, max(2, int(w / 1.5) + 1)):
        m.add("pl_cut", plate([(0, 0), (deep - 0.12, 0), (deep - 0.14, -0.07), (0.20, -0.14), (0.10, -0.30), (0, -0.34)], 0.13, 0.015).turned("y", -90).at(q, y - 0.16, 0))
    railing(m, x - w / 2 + 0.05, x + w / 2 - 0.05, y, 0.02, deep)


def pot(m, L, x, y, z, k, kind, seed):
    """A flower pot and what grows in it."""
    m.add("pl_props", of("clay", lathe([(0.0, 0.0), (0.085 * k, 0.0), (0.125 * k, 0.17 * k), (0.145 * k, 0.17 * k), (0.145 * k, 0.215 * k), (0.12 * k, 0.215 * k), (0.11 * k, 0.17 * k)], 12).at(x, y, z)), of("soil", disc(0.115 * k, 10).turned("x", -90).at(x, y + 0.19 * k, z)))
    top = y + 0.2 * k
    if kind == "fern":
        for a in range(0, 360, 60):
            d = np.array([np.sin(np.radians(a)), 0.25, np.cos(np.radians(a))])
            L.card("fern", (x + d[0] * 0.10 * k, top - 0.02, z + d[2] * 0.10 * k), d, 0.62 * k, 0.9)
    elif kind == "bougain":
        L.bush(("bougain_a", "bougain_b"), (x, top + 0.28 * k, z), (0.34 * k, 0.34 * k, 0.26 * k), 9, 0.50 * k)
    else:
        for a in (0, 60, 120, 180, 240, 300):
            d = np.array([np.sin(np.radians(a + 20)), 0.12, np.cos(np.radians(a + 20))])
            L.card("geranium", (x + d[0] * 0.07 * k, top + 0.15 * k, z + d[2] * 0.07 * k), d, 0.46 * k, 0.95)


def lamp(m, x, y, z, cable=0.35):
    """An enamelled shade on a cable with a bare bulb in it."""
    m.add("pl_props", of("cable", rod((x, y + cable + 0.14, z), (x, y + 0.10, z), 0.005, 4)), of("green", lathe([(0.17, 0.0), (0.165, 0.015), (0.06, 0.085), (0.03, 0.14), (0.0, 0.145)], 14).at(x, y, z)), of("enamel", lathe([(0.0, 0.10), (0.05, 0.08), (0.16, 0.012)], 14).inside_out().at(x, y, z)))
    u0, v0, u1, v1 = LIT["bulb"]
    m.add("pl_lit", lathe([(0.0, -0.045), (0.026, -0.032), (0.031, -0.005), (0.016, 0.035), (0.0, 0.04)], 8).mapped_flat((u0 + u1) / 2, (v0 + v1) / 2).at(x, y, z))


def board(m, name, x, y, w, z=0.03, tilt=4):
    """A painted sign over an arch, with two little lamps on necks that light it."""
    u0, v0, u1, v1 = SIGNS[name]
    h = w * (v1 - v0) / (u1 - u0) / 2
    m.add("pl_signs", quad(w, h, (u0, v0, u1, v1), 4, 1).at(0, 0, 0.02).turned("x", tilt).at(x, y, z + 0.02))
    m.add("pl_props", of("iron", box(w + 0.05, h + 0.05, 0.022, 0.003).turned("x", tilt).at(x, y, z + 0.015)))
    for s in (-0.28, 0.28):
        p = [(x + s * w, y + h / 2 + 0.02, z), (x + s * w, y + h / 2 + 0.16, z + 0.10), (x + s * w, y + h / 2 + 0.17, z + 0.30), (x + s * w, y + h / 2 + 0.10, z + 0.36)]
        m.add("pl_props", of("iron", tube(curve(p, 0.05, 2), 0.009, 4)), of("green", lathe([(0.075, 0.0), (0.03, 0.05), (0.015, 0.07), (0.0, 0.07)], 10).turned("x", 24).at(x + s * w, y + h / 2 + 0.05, z + 0.38)))
        a = LIT["bulb"]
        m.add("pl_lit", disc(0.036, 8).mapped_flat((a[0] + a[2]) / 2, (a[1] + a[3]) / 2).turned("x", 90).turned("x", 24).at(x + s * w, y + h / 2 + 0.052, z + 0.378))


def bill(m, name, x, y, w, z, tilt=0.0, out=0.006):
    """A poster pasted on a wall."""
    u0, v0, u1, v1 = SIGNS[name]
    m.add("pl_signs", quad(w, w * (v1 - v0) / (u1 - u0) / 2, (u0, v0, u1, v1), 2, 2).turned("z", tilt).at(x, y, z + out))


def window(m, kind, x, y, w, h, z, shut=0.0, deep=0.2):
    """A lit room behind a window, deep in the wall; shut: how far the wooden shutters are closed (0 wide open)."""
    m.add("pl_room", quad(w, h, LIT["window_" + kind]).at(x, y + h / 2, z - deep))
    for s in (-1, 1):
        m.add("pl_wood", box(0.03, h, deep, 0).at(x + s * (w / 2 + 0.014), y + h / 2, z - deep / 2))
    if shut is not None:
        for s in (-1, 1):
            for g in (box(w / 2 - 0.01, h, 0.035, 0), slats(w / 2 - 0.12, h - 0.2).at(0, -h / 2 + 0.1, 0.018), slats(w / 2 - 0.12, h - 0.2).at(0, -h / 2 + 0.1, 0.018).turned("y", 180)):
                m.add("pl_green", g.at(-s * w / 4, h / 2, 0).turned("y", s * lerp(168, 0, shut)).at(x + s * w / 2, y, z + 0.03))  # seen from both sides: open they show their backs


def roofline(m, x0, x1, y, z0=-4.5):
    """Cornice, low wall on top, spouts of clay."""
    m.add("pl_cut", ledge(CORNICE, x0, x1, y - 0.36, 0.0))
    m.add("pl_cut", box(x1 - x0 + 0.06, 0.09, 0.52, 0.02, 1).at((x0 + x1) / 2, y + 0.60, -THICK / 2))


def ochre(m, L):
    """Left end, far from the church: round columns, a balcony to each window."""
    x0, x1 = -OCHRE[1], -OCHRE[0]
    step = (x1 - x0) / 3
    mids = [x0 + step * (i + 0.5) for i in range(3)]
    doors_ = [rect(1.10, 2.25, 0.0, 1, c, UPPER + 1.125) for c in mids]
    front(m, "pl_ochre", x0, x1, 3, 0.48, 0.56, 7.3 + 0.58, doors_, 3)
    spring = TOP - (step - 0.48) / 2 * 0.56
    for i in range(4):
        pillar(m, x0 + step * i + (0.24 if i == 0 else -0.24 if i == 3 else 0), spring, "round", 10 + i)
    walk(m, x0, x1, "pl_ochre", "rust", 1, (-1,))
    holes = [opening(mids[0], 1.9, 2.45), opening(mids[1], 1.25, 2.35), opening(mids[2], 2.0, 2.45)]
    back_wall(m, x0, x1, "pl_ochre", "rust", holes, 1)
    room(m, mids[0], 1.9, 2.45, "barber")
    doors(m, mids[1], 1.25, 2.35, -DEEP - 0.12, "pl_green")
    room(m, mids[2], 2.0, 2.45, "goods")
    counter(m, mids[2], 1.7, 4, 5)
    for i, (c, k, shut) in enumerate(zip(mids, "bda", (0.04, 0.88, 0.14))):
        window(m, k, c, UPPER + 0.02, 1.06, 2.2, -0.06, shut)
        frame(m, c, UPPER, 1.10, 2.25, 0.0, 0.14, 0.05, False)
        balcony(m, c, 1.9, UPPER)
        for s, kind in ((-0.72, "geranium"), (0.70, "fern" if i == 1 else "geranium")):
            pot(m, L, c + s, UPPER, 0.44, 1.0, kind, i)
        lamp(m, c, 2.72, -DEEP / 2 - 0.1)
    board(m, "pelu", mids[0], 3.17, 2.7)
    board(m, "gimnasio", mids[1], 3.17, 2.5)
    bill(m, "box", mids[1] - 1.05, 1.75, 0.50, -DEEP + 0.02, 1)
    bill(m, "fiestas", mids[1] + 1.02, 1.72, 0.50, -DEEP + 0.02, -1.5)
    roofline(m, x0, x1, 7.3)


def rose(m, L):
    """In the middle: square piers, one long balcony, the bakery, the green door, the birria."""
    x0, x1 = -ROSE[1], -ROSE[0]
    step = (x1 - x0) / 3
    mids = [x0 + step * (i + 0.5) for i in range(3)]
    wins = [rect(1.05, 2.25, 0.0, 1, c, UPPER + 1.125) for c in mids]
    front(m, "pl_rose", x0, x1, 3, 0.60, 0.42, 6.7 + 0.58, wins, 4)
    spring = TOP - (step - 0.60) / 2 * 0.42
    for i in range(4):
        pillar(m, x0 + step * i + (0.28 if i == 0 else -0.28 if i == 3 else 0), spring, "pier", 20 + i)
    walk(m, x0, x1, "pl_rose", "rust", 2)
    holes = [opening(mids[0], 2.1, 2.5), opening(mids[1], 1.3, 2.35), opening(mids[2], 2.1, 2.5)]
    back_wall(m, x0, x1, "pl_rose", "rust", holes, 2)
    room(m, mids[0], 2.1, 2.5, "bread")
    counter(m, mids[0], 1.8, 0, 6)
    for i in range(3):  # trays of sweet bread on the counter
        q = mids[0] - 0.6 + i * 0.6
        m.add("pl_props", of("tin", box(0.50, 0.025, 0.38, 0.004).at(q, WALK + 1.045, -DEEP - 0.52)))
        for a in range(6):
            m.add("pl_props", of("concha" if (a + i) % 2 else "bread", lathe([(0.075, 0), (0.078, 0.02), (0.055, 0.05), (0.0, 0.062)], 8), size=0.16).at(q - 0.16 + 0.16 * (a % 3), WALK + 1.06, -DEEP - 0.61 + 0.17 * (a // 3)))
    doors(m, mids[1], 1.3, 2.35, -DEEP - 0.10, "pl_green", (0, 28))
    m.add("pl_room", quad(0.9, 2.2, LIT["window_a"]).at(mids[1] + 0.2, WALK + 1.1, -DEEP - 1.2))
    room(m, mids[2], 2.1, 2.5, "clay")
    counter(m, mids[2], 1.8, 0, 7)
    balcony(m, (x0 + x1) / 2, x1 - x0 - 0.5, UPPER, 0.66)
    for i, (c, k, shut) in enumerate(zip(mids, "cab", (0.10, None, 0.03))):
        window(m, k, c, UPPER + 0.02, 1.01, 2.2, -0.06, shut)
        frame(m, c, UPPER, 1.05, 2.25, 0.0, 0.13, 0.045, False)
        lamp(m, c, 2.72, -DEEP / 2 - 0.1)
    for i, (q, kind, k) in enumerate(((0.35, "bougain", 1.1), (1.0, "geranium", 1.0), (2.55, "fern", 1.1), (3.1, "geranium", 0.9), (4.35, "bougain", 1.2), (6.6, "geranium", 1.0), (7.3, "fern", 1.0), (9.3, "bougain", 1.15), (9.85, "geranium", 0.9))):
        pot(m, L, x0 + 0.3 + q, UPPER, 0.46, k, kind, 30 + i)
    board(m, "pan", mids[0], 3.17, 2.8)
    board(m, "barro", mids[2], 3.17, 2.7)
    for x, name, t in ((mids[1] - 1.15, "fiestas", -1), (mids[1] + 1.12, "box", 1.2)):
        bill(m, name, x, 1.78, 0.54, -DEEP + 0.02, t)
    bill(m, "renta", mids[1] + 1.1, 1.22, 0.36, -DEEP + 0.02, -2)
    for i, name in ((1, "box"), (2, "cine")):
        bill(m, name, x0 + step * i, 1.55, 0.42, 0.045, (-1) ** i)
    roofline(m, x0, x1, 6.7)


def blue(m, L):
    """Past the lane, on the way to the church: one floor lower, piers of cut stone, the grocer and the potter."""
    x0, x1 = -BLUE[1], -BLUE[0]
    step = (x1 - x0) / 3
    mids = [x0 + step * (i + 0.5) for i in range(3)]
    wins = [rect(0.95, 1.35, 0.0, 1, c, UPPER + 1.35) for c in mids]
    front(m, "pl_blue", x0, x1, 3, 0.56, 0.70, 6.2 + 0.58, wins, 5)
    spring = TOP - (step - 0.56) / 2 * 0.70
    for i in range(4):
        pillar(m, x0 + step * i + (0.25 if i == 0 else -0.25 if i == 3 else 0), spring, "thin", 30 + i)
    walk(m, x0, x1, "pl_blue", "stool_blue", 3, (1,))
    holes = [opening(mids[0], 2.1, 2.5), opening(mids[1], 1.3, 2.35), opening(mids[2], 2.2, 2.5)]
    back_wall(m, x0, x1, "pl_white", "stool_blue", holes, 3)
    room(m, mids[0], 2.1, 2.5, "clay")
    counter(m, mids[0], 1.7, 0, 8)
    doors(m, mids[1], 1.3, 2.35, -DEEP - 0.10, "pl_green")
    room(m, mids[2], 2.2, 2.5, "goods")
    counter(m, mids[2], 1.9, 5, 9)
    for i, (c, k) in enumerate(zip(mids, "bca")):
        window(m, k, c, UPPER + 0.68, 0.91, 1.31, -0.06, (0.06, 0.9, 0.0)[i], 0.16)
        frame(m, c, UPPER + 0.675, 0.95, 1.35, 0.0, 0.12, 0.045)
        lamp(m, c, 2.72, -DEEP / 2 - 0.1)
        for s in (-0.3, 0.02, 0.32):
            pot(m, L, c + s, UPPER + 0.675, 0.12, 0.66, "geranium", 60 + i)
    board(m, "barro", mids[0], 3.17, 2.6)
    board(m, "abarrotes", mids[2], 3.17, 2.7)
    bill(m, "fiestas", mids[1] - 1.1, 1.75, 0.52, -DEEP + 0.02, 1.5)
    bill(m, "cine", mids[1] + 1.08, 1.72, 0.52, -DEEP + 0.02, -1)
    bill(m, "box", x1 - 0.25, 1.5, 0.40, 0.045, 1)
    roofline(m, x0, x1, 6.2)


def lane(m, L):
    """Between the second and the third house: walls with a crooked drain pipe, steps, a lit window at the end, a vine."""
    a, b = -BLUE[0], -ROSE[1]
    for s, x, wall, h in ((1, a, "pl_blue", 6.78), (-1, b, "pl_rose", 7.28)):
        g = plate([(0, 0), (9.0, 0), (9.0, h), (0, h)], 0.3, 0.01, extra=lattice(0.4, 8.6, 0.5, h - 0.4, 1.0), back=False).at(0, 0, -0.15)
        m.add(wall, warped(g.turned("y", 90).at(x, 0, 0) if s > 0 else g.turned("y", -90).at(x, 0, -9.0), 0.02, 2.5, 50 + s))
    m.add("pl_white", plate([(a - 0.5, 0), (b + 0.5, 0), (b + 0.5, 5.4), (a - 0.5, 5.4)], 0.3, 0.01, holes=[rect(0.8, 1.2, 0, 1, (a + b) / 2, 3.2)], extra=lattice(a, b, 0.5, 5, 0.8)).at(0, 0, -8.6))
    m.add("pl_room", quad(0.8, 1.2, LIT["window_a"]).at((a + b) / 2, 3.2, -8.62))
    doors(m, (a + b) / 2, 1.05, 2.1, -8.42, "pl_wood", y=0.34)
    m.add("pl_cut", *[box(b - a - 0.04, 0.17, 1.2 + 0.9 * i, 0.02, 1).at((a + b) / 2, 0.085 + 0.17 * (1 - i), -7.9 + 0.45 * i) for i in range(2)])
    m.add("pl_props", of("tin", tube(curve([(a + 0.08, 6.0, -0.5), (a + 0.08, 0.3, -0.5), (a + 0.22, 0.12, -0.5)], 0.08, 3), 0.045, 7)))
    lamp(m, (a + b) / 2, 3.4, -3.0, 0.2)
    bill(m, "calle", a + 0.32, 2.5, 0.52, 0.045)
    for i in range(20):  # bougainvillea that has climbed over the corner
        q = np.random.default_rng(700 + i)
        y = 3.0 + 3.3 * (i / 19) ** 0.8
        L.bush(("bougain_a", "bougain_b"), (b + 0.10 + q.normal(0, 0.28) - 0.25 * (y > 4.8), y, -0.15 + q.normal(0, 0.22)), (0.42, 0.34, 0.34), 6, 0.62, low=0.4)


def arcade():
    m, L = Model("arcade"), Leaves(11)
    for part in (ochre, rose, blue, lane):
        part(m, L)
    wall = {k: 4.0 for k in ("pl_ochre", "pl_rose", "pl_blue", "pl_white")}
    finish(m, wall | {"pl_cut": 2.0, "pl_wood": 2.0, "pl_tilefloor": 1.6, "pl_green": 1.6}, rays=36, reach=1.8, ground=0.45, dust=weather(0.45, 0.5, WALK))
    grow(m, L).save(PLAZA)


MODELS = {"arcade": arcade}
