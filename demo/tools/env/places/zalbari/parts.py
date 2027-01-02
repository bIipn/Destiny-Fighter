"""Building pieces for the high yard, on top of the lot's kit: dry stone, boards, logs, cloth, and plain little things.

Everything is laid out on the pictures of textures.py. Metres, Y up; +X is the gorge, -X the hall, -Z up the village, +Z down the lane."""

import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", ".."))
import kit  # noqa: E402
from kit import Geo, box, join, oriented, tube, turn, unit  # noqa: E402

import masonry  # noqa: E402

OUT = os.path.normpath(os.path.join(HERE, "..", "..", "..", "..", "assets", "env", "zalbari"))
TILES = {"zb_rubble": 4.0, "zb_ashlar": 4.0, "zb_slope": 16.0, "zb_slabs": 4.0, "zb_earth": 4.0, "zb_plaster": 4.0, "zb_tarp": 4.0, "zb_rock": 4.0}  # metres one picture covers
LAYOUTS = {m: kit.box_layout(s) for m, s in TILES.items()}


def unmapped(g):
    """The same piece without places on a picture: the picture is then laid over it in metres."""
    g = g.copy()
    g.uv = None
    return g


def face(w, h, nx=1, ny=1):
    """A plain flat piece of wall or ground that faces +Z."""
    return unmapped(kit.card(w, h, nx=nx, ny=ny))


# ---------------------------------------------------------------- stone
def stones(outlines, seed, deep=0.055, out=(0.010, 0.034), lean=0.045, skin=None):
    """Turns outlines (x right, y up, 8 points) into stones that stand out of a wall facing +Z. Each takes its own piece of the picture of stones."""
    rng = np.random.default_rng(seed)
    o = np.asarray(outlines, float)
    n, k = o.shape[:2]
    c = o.mean(1, keepdims=True)
    size = np.ptp(o, axis=1)
    small = size.min(1)
    bulge = rng.uniform(*out, n) * np.clip(small / 0.2, 0.5, 1.3)
    tilt = rng.normal(0, lean, (n, 2))
    face = lambda q, z: np.concatenate([q, (z + np.einsum("nkc,nc->nk", q - c, tilt))[..., None]], -1)
    inset = np.clip(small * 0.17, 0.008, 0.032)[:, None, None]
    d = o - c
    r = np.linalg.norm(d, axis=-1, keepdims=True)
    inner = c + d * np.maximum(1 - inset / np.maximum(r, 1e-6) * rng.uniform(0.7, 1.6, (n, k, 1)), 0.2)
    core = c + d * 0.42
    P = np.stack([np.concatenate([o, np.full((n, k, 1), -deep)], -1), face(o, np.zeros((n, 1)) - 0.004), face(inner, bulge[:, None] * 0.72), face(core, bulge[:, None] * rng.uniform(0.85, 1.25, (n, k)))], 1)
    side = np.concatenate([d / np.maximum(r, 1e-6), np.zeros((n, k, 1))], -1)
    front = unit(np.stack([-tilt[:, 0], -tilt[:, 1], np.ones(n)], -1))[:, None] * np.ones((1, k, 1))
    N = np.stack([side, unit(side + front * 0.8), unit(side * 0.45 + front), unit(front + side * 0.10 + rng.normal(0, 0.05, (n, k, 3)))], 1)
    i = np.arange(k)
    j = (i + 1) % k
    T = [np.stack([a * k + i, a * k + j, (a + 1) * k + j], -1) for a in range(3)] + [np.stack([a * k + i, (a + 1) * k + j, (a + 1) * k + i], -1) for a in range(3)]
    T = np.concatenate(T + [np.stack([np.full(k - 2, 3 * k), 3 * k + i[1:-1], 3 * k + i[2:]], -1)])
    kind = rng.integers(0, 16, n) if skin is None else rng.choice(skin, n)
    flip = rng.choice([-1, 1], (n, 2))
    grow = np.minimum(0.9 / np.maximum(size.max(1), 0.9), 1)
    room = (1 - size * grow[:, None] - 0.06).clip(0) / 2
    shift = np.stack([kind % 4 + 0.5, kind // 4 + 0.5], -1) + rng.uniform(-1, 1, (n, 2)) * room
    q = (P[..., :2] - c[:, None]) * grow[:, None, None, None] * flip[:, None, None] * [1, -1]
    q[:, 0] += side[..., :2] * 0.03 * flip[:, None] * [1, -1]
    uv = (q + shift[:, None, None]) / 4
    m = 4 * k
    return oriented(P.reshape(-1, 3), N.reshape(-1, 3), (T[None] + np.arange(n)[:, None, None] * m).reshape(-1, 3), uv.reshape(-1, 2))


def backing(w, h, z=-0.04, holes=(), step=1.0):
    """The dark clay behind the stones."""
    v, f = kit.fill([(0, 0), (w, 0), (w, h), (0, h)], [[(a, b), (c, b), (c, d), (a, d)] for a, b, c, d in holes], extra_points(w, h, holes, step))
    return oriented(np.c_[v, np.full(len(v), z)], np.tile([0, 0, 1.0], (len(v), 1)), f)


def extra_points(w, h, holes, step):
    x, y = np.meshgrid(np.arange(step / 2, w, step), np.arange(step / 2, h, step))
    p = np.stack([x.ravel(), y.ravel()], -1)
    for a, b, c, d in holes:
        p = p[~((p[:, 0] > a - 0.05) & (p[:, 0] < c + 0.05) & (p[:, 1] > b - 0.05) & (p[:, 1] < d + 0.05))]
    return p


def wall(model, w, h, seed, place, yaw, holes=(), **how):
    """A dry stone wall w metres long facing +Z, its lower left corner at the origin, then turned and moved."""
    how = dict(dict(rise=(0.10, 0.25)), **how)
    plan = masonry.courses(w, h, seed, holes=holes, rise=how.pop("rise"), long=how.pop("long", (1.1, 3.4)))
    if kit.LIGHT:
        return model.add("zb_rubble", backing(w, h, 0, holes).turned("y", yaw).at(*place))
    model.add("zb_rock", stones(plan, seed + 1, **how).turned("y", yaw).at(*place))
    return model.add("zb_earth", backing(w, h, holes=holes).turned("y", yaw).at(*place))


def coping(model, w, depth, seed, place, yaw, thick=(0.06, 0.11), long=(0.5, 1.15), over=0.03):
    """Flat stones on top of a wall, seen from above and from the side. Runs w metres along +X, the wall's face at z=0, its back at -depth."""
    rng = np.random.default_rng(seed)
    x, gs = 0.0, []
    while x < w - 0.1:
        L = min(rng.uniform(*long), w - x)
        L = w - x if w - x - L < 0.3 else L
        t = rng.uniform(*thick)
        o = masonry._stone(0, 0, L, depth + 2 * over, rng, 0.012)
        top = stones([o], int(rng.integers(1e9)), deep=t, out=(0.006, 0.012), lean=0.006)
        gs.append(top.turned("x", -90).turned("y", rng.uniform(-1.2, 1.2)).at(x, t - 0.004, over))
        x += L
    return model.add("zb_rock", join(gs).turned("y", yaw).at(*place))


# ---------------------------------------------------------------- wood
def board(w, h, d, row, rng=None, r=0.004):
    """A box of old wood, its grain along the longest side. row: which of the eight boards of the picture (0 grey ... 7 dark)."""
    size = np.array([w, h, d])
    ax = int(np.argmax(size))
    g = box(w, h, d, r)
    a = 0.0 if rng is None else rng.uniform(0, 1)
    b = 0.5 if rng is None else rng.uniform(0.2, 0.8)
    others = [i for i in range(3) if i != ax]

    def place(p, k):
        side = [i for i in others if i != k]
        v = p[:, side[0]] if side else p[:, others[0]]
        u = p[:, ax] if k != ax else p[:, others[1]]
        half = size[side[0]] if side else size[others[0]]
        return np.stack([a + u / 2.0, (row + 0.5 + np.clip((v + (b - 0.5) * max(0.22 - half, 0)) / 0.25, -0.46, 0.46)) / 8], -1)

    return kit.by_axis(g, lambda n: np.argmax(np.abs(n), 1), place)


def log(a, b, r, row, seed=0, n=10, ends=True):
    """A round beam, a little crooked."""
    rng = np.random.default_rng(seed)
    t = np.linspace(0, 1, 6)
    a, b = np.asarray(a, float), np.asarray(b, float)
    p = a + (b - a) * t[:, None] + rng.normal(0, r * 0.06, (6, 3))
    g = tube(p, r * (1 + rng.normal(0, 0.04, 6)), n, caps=ends)
    L = np.linalg.norm(b - a)
    along = (g.p - a) @ unit(b - a)
    _, s, u = kit.frames(np.array([a, b]))
    q = g.p - a - along[:, None] * unit(b - a)
    w = np.arctan2(q @ u[0], q @ s[0]) / (2 * np.pi) + 0.5
    return g.mapped(np.stack([along / 2.0 + rng.uniform(0, 1), (row + 0.06 + 0.88 * np.abs(w * 2 - 1)) / 8], -1)) if L else g


# ---------------------------------------------------------------- plain things: fields of the picture "props"
RUBBER, FELT, STEEL, RUST, IRON, ENAMEL, WHITE, COPPER, NIGHT, LEATHER, PALE, NAVY, WINE, GREY, SAND, CREAM = range(16)
APRICOT, APRICOT2, WOOL, WOOL2, FACE, STONEGREY, AQUA, MADDER, LINEN, STRAW, SAGE, INDIGO, CAR, GLASS, CHROME, LAMPRED = range(16, 32)


def plain(g, field, seed=None):
    """Gives a shape the plain stuff of one field: each corner lands somewhere inside the field, close to its neighbours."""
    rng = np.random.default_rng(len(g.p) * 7 + field if seed is None else seed)
    p = g.p * 0.35
    u = 0.5 + 0.36 * np.sin(p[:, 0] * 2.1 + p[:, 1] * 1.3 + rng.uniform(0, 6))
    v = 0.5 + 0.36 * np.sin(p[:, 2] * 2.3 - p[:, 1] * 1.7 + rng.uniform(0, 6))
    return g.mapped(np.stack([(field % 8 + u) / 8, (field // 8 + v) / 8], -1))


# ---------------------------------------------------------------- cloth
CARPET = {0: (0.0, 0.25), 1: (0.25, 0.5), 2: (0.5, 0.75), 3: (0.75, 1.0)}


def sheet(fn, nu, nv, rect, out):
    """A cloth fn(u, v) -> points, u and v from 0 to 1, with the piece `rect` (u0, v0, u1, v1) of a picture on it."""
    g = kit.grid(fn, np.linspace(0, 1, nu + 1), np.linspace(0, 1, nv + 1), out, uv=True)
    return g.uv_to(*rect)


def hung(w, h, seed, kind, over=0.25, wave=0.03):
    """A carpet thrown over a rail along X at the origin: it hangs down h in front (+Z) and `over` behind."""
    rng = np.random.default_rng(seed)
    a, f = rng.uniform(0, 6, 3), rng.uniform(5, 9)
    u0, u1 = CARPET[kind]
    total = h + over

    def fn(u, v):
        s = v * total - over
        x = (u - 0.5) * w * (1 - 0.02 * np.abs(s))
        down = np.abs(s)
        z = np.where(s > 0, 0.03, -0.03) * np.clip(down / 0.03, 0, 1) + wave * np.clip(down / h, 0, 1) * (np.sin(x * f + a[0]) + 0.5 * np.sin(x * f * 2.1 + a[1])) + np.where(s > 0, 0.02, 0)
        return np.stack([x, 0.02 - np.maximum(down - 0.03, 0) + 0.01 * np.sin(x * 3 + a[2]), z], -1)

    g = kit.grid(fn, np.linspace(0, 1, 15), np.unique(np.r_[np.linspace(0, over / total, 4), np.linspace(over / total, 1, 9)]), (0, 0.3, 1), uv=True)
    back = g.p[:, 2] < -0.005
    g.n[back] = -np.abs(g.n[back])
    return g.uv_to(u0 + 0.004, 0.004, u1 - 0.004, min(0.996, total / 3.0 * 1.0))


def model(name):
    return kit.Model(name)


EYES = [(r * np.sin(a), y, r * np.cos(a)) for r, n in ((5.9, 20), (3.2, 8)) for a in np.arange(n) * 2 * np.pi / n for y in (0.45, 1.5, 2.7)]  # from where the yard is ever looked at


def flutter(mesh, material, much):
    """Every piece of this cloth hangs by its upper edge; its lower edge moves in the wind. much: 0 to 255."""
    t = np.concatenate([mesh.indices[a : a + n] for name, a, n in mesh.subs if name == material]).reshape(-1, 3).astype(int)
    piece, y = np.arange(len(mesh.verts)), mesh.verts["pos"][:, 1]
    for _ in range(64):  # the lowest number in a piece spreads through it
        low = piece[t].min(1)
        for i in range(3):
            np.minimum.at(piece, t[:, i], low)
    used = np.unique(t)
    hi, lo = np.full(len(piece), -1e9), np.full(len(piece), 1e9)
    np.maximum.at(hi, piece[used], y[used])
    np.minimum.at(lo, piece[used], y[used])
    hangs = (hi[piece[used]] - y[used]) / np.maximum(hi[piece[used]] - lo[piece[used]], 0.01)
    mesh.verts["color"][used, 3] = np.round(255 - much * hangs)


def finish(m, rays=40, reach=0.9, ground=0.35, dust=None, here=None, wind=None, **how):
    """Shade, weld, save. What shines only after dark (zb_lit) goes into a model of its own, <name>_lit, which the day leaves out.
    here: the model is built where it stands, so what nobody in the circle can see is left out; pieces larger than this (square metres) stay all the same, for their shadow.
    wind: {material: how much its lower edge moves}, or a function of the points that says how firmly each is held (255: nailed down)."""
    lit = m.parts.pop("zb_lit", None)
    m.build(LAYOUTS, rays=rays, reach=reach, ground=ground, dust=dust, **how)
    if callable(wind):
        m.mesh.verts["color"][:, 3] = np.round(wind(m.mesh.verts["pos"]))
    else:
        for material in {q[0] for q in m.mesh.subs} & set(wind or {}):
            flutter(m.mesh, material, wind[material])
    (m if here is None else m.trim(EYES, here)).save(OUT)
    if lit:
        n = model(m.name + "_lit")
        n.add("zb_lit", *lit).build({}, rays=0).save(OUT)
