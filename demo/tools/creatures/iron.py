"""Steel as an oilfield yard has it: plates, beams, pipes, bolts and cable, all with broken edges, and the old paint, rust, grease and dust on them.
Every maker gives (points, faces, numbers) like those in parts.py; a Yard collects them, bone by bone, and turns them into pieces."""
import numpy as np

import noise
import parts as pt
from noise import over, soft, step


# ---------------------------------------------------------------- flat shapes
def broken(o, c):
    """An outline with its corners cut off."""
    o = np.asarray(o, float); a, b = np.roll(o, 1, 0) - o, np.roll(o, -1, 0) - o; la, lb = np.linalg.norm(a, axis=1, keepdims=True), np.linalg.norm(b, axis=1, keepdims=True); return np.stack([o + a / la * np.minimum(c, la * .4), o + b / lb * np.minimum(c, lb * .4)], 1).reshape(-1, 2)


def inside(o, c):
    """The outline moved inwards."""
    a, b = o - np.roll(o, 1, 0), np.roll(o, -1, 0) - o; n = [np.stack([-q[:, 1], q[:, 0]], 1) / (np.linalg.norm(q, axis=1, keepdims=True) + 1e-12) for q in (a, b)]; m = n[0] + n[1]; return o + m * (c / np.maximum(1 + (n[0] * n[1]).sum(1, keepdims=True), .35))


def ears(o):
    """Triangles that fill an outline, by cutting off one corner after the other."""
    left = list(range(len(o))); out = []; cross = lambda a, b, c: (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])  # noqa: E731
    while len(left) > 3:
        best = None
        for k in range(len(left)):
            i, j, l = left[k - 1], left[k], left[(k + 1) % len(left)]; area = cross(o[i], o[j], o[l])
            if area <= 1e-14 or any(cross(o[i], o[j], o[q]) >= 0 and cross(o[j], o[l], o[q]) >= 0 and cross(o[l], o[i], o[q]) >= 0 for q in left if q not in (i, j, l)): continue
            thin = area / (np.sum((o[i] - o[l]) ** 2) + 1e-12)
            if best is None or thin > best[0]: best = (thin, k, (i, j, l))
        if best is None: best = (0, 0, (left[-1], left[0], left[1]))
        out.append(best[2]); left.pop(best[1])
    return np.array(out + [tuple(left)], np.int64)


def disc(r, n=20, squash=1.0, start=0.0): t = np.linspace(0, 2 * np.pi, n, endpoint=False) + start; return np.stack([np.cos(t) * r, np.sin(t) * r * squash], 1)
def box(w, h): return np.array([(-w, -h), (w, -h), (w, h), (-w, h)]) / 2
def ibeam(w, h, web, lip): w, h, web = w / 2, h / 2, web / 2; return np.array([(-w, -h), (w, -h), (w, -h + lip), (web, -h + lip), (web, h - lip), (w, h - lip), (w, h), (-w, h), (-w, h - lip), (-web, h - lip), (-web, -h + lip), (-w, -h + lip)])
def channel(w, h, web, lip): return np.array([(0, -h / 2), (w, -h / 2), (w, -h / 2 + lip), (web, -h / 2 + lip), (web, h / 2 - lip), (w, h / 2 - lip), (w, h / 2), (0, h / 2)])
def corner(w, h, t): return np.array([(0, 0), (w, 0), (w, t), (t, t), (t, h), (0, h)])


# ---------------------------------------------------------------- solid ones
def _loft(rings, f_ends):
    """Rings of equally many points, one after the other, closed at both ends."""
    m = len(rings[0]); n = len(rings); q = np.array([(i * m + j, i * m + (j + 1) % m, (i + 1) * m + (j + 1) % m, (i + 1) * m + j) for i in range(n - 1) for j in range(m)]); f = [q[:, [0, 1, 2]], q[:, [0, 2, 3]]]
    if f_ends is not None: f += [f_ends[:, ::-1], f_ends + (n - 1) * m]
    v = np.concatenate(rings); return v, np.concatenate(f), np.zeros((len(v), 1))


def plate(outline, at, x, y, thick, edge=.0025, cut=None):
    """A flat shape cut from steel. outline: left handed round is wrong, it runs counter-clockwise as seen with x to the right and y up; at: its middle; edge: how much its rims are ground off."""
    x, y = _unit(x), np.asarray(y, float); y = _unit(y - x * (x @ y)); z = np.cross(x, y); o = np.asarray(outline, float); o = broken(o, cut) if cut else o; i = inside(o, edge); h = thick / 2; put = lambda q, d: np.asarray(at, float) + q[:, :1] * x + q[:, 1:] * y + z * d; return _loft([put(i, -h), put(o, -h + edge), put(o, h - edge), put(i, h)], ears(i))  # noqa: E731


def block(at, size, x=(1, 0, 0), y=(0, 1, 0), edge=.005, cut=None):
    """A box with broken edges: its size along x, along y, and across both."""
    return plate(broken(box(size[0], size[1]), cut or edge), at, x, y, size[2], edge)


def sweep(path, across, outline, loop=False):
    """An outline drawn along a line: beams, straps, hoops. across: where the first axis of the outline points, its second one points away from the inside of the bend."""
    p = np.asarray(path, float); a = _unit(across); n = len(p); t = (np.roll(p, -1, 0) - np.roll(p, 1, 0)) if loop else np.gradient(p, axis=0); t /= np.linalg.norm(t, axis=1, keepdims=True); x = a - t * (t @ a)[:, None]; x /= np.linalg.norm(x, axis=1, keepdims=True); y = np.cross(t, x); o = np.asarray(outline, float)
    rings = [p[i] + o[:, :1] * x[i] + o[:, 1:] * y[i] for i in range(n)]; return _loft(rings + rings[:1] if loop else rings, None if loop else ears(o))


def lathe(a, b, rows, sides=20, side=None):
    """Turned things: pipes, flanges, wheels. rows: (metres from a towards b, radius)."""
    a, b = np.asarray(a, float), np.asarray(b, float); x = _unit(b - a); s = np.array(side if side is not None else ((0, 1, 0) if abs(x[1]) < .9 else (0, 0, 1)), float); y = _unit(s - x * (x @ s)); z = np.cross(x, y); t = np.linspace(0, 2 * np.pi, sides, endpoint=False); d = np.cos(t)[:, None] * y + np.sin(t)[:, None] * z; r = np.array(rows, float); v, f, _ = _loft([a + x * h + d * max(q, 1e-5) for h, q in r], None); n = len(r)
    e = [[(0, (j + 1) % sides, j) for j in range(1, sides - 1)], [((n - 1) * sides, (n - 1) * sides + j, (n - 1) * sides + (j + 1) % sides) for j in range(1, sides - 1)]]; f = np.concatenate([f] + [np.array(q) for q, k in zip(e, (0, -1)) if r[k, 1] > 1e-4]); thin = r[:, 1] <= 1e-4
    if thin.any(): keep = ~np.isin(f // sides, np.flatnonzero(thin)).all(1); f = f[keep]
    g = np.linalg.norm(np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]), axis=1) > 1e-12; return v, f[g], np.zeros((len(v), 1))


def rows(*steps, edge=.003):
    """Turned steps with broken edges: (from, to, radius), one after the other, for lathe."""
    out = [(steps[0][0], 0)]
    for a, b, r in steps: out += [(a, r - edge), (a + edge, r), (b - edge, r), (b, r - edge)]
    return out + [(steps[-1][1], 0)]


def pipe(a, b, r, collars=(), sides=20, edge=.003, thick=.022, wide=.014):
    """A pipe with flanges at some places (0..1 along it)."""
    L = np.linalg.norm(np.asarray(b, float) - a); s, at = [], 0.0
    for c in sorted(collars): h = np.clip(c * L, thick / 2, L - thick / 2); s += ([(at, h - thick / 2, r)] if h - thick / 2 - at > .01 else []) + [(h - thick / 2, h + thick / 2, r + wide)]; at = h + thick / 2
    return lathe(a, b, rows(*s, *([(at, L, r)] if L - at > .01 else []), edge=edge), sides)


def bolt(at, out, r=.009, high=.008, turn=0.0):
    """A hexagon head on its washer."""
    z = _unit(out); x = _unit(np.cross(z, (.3, .9, .28))); y = np.cross(z, x); put = lambda o, d: np.asarray(at, float) + o[:, :1] * x + o[:, 1:] * y + z * d; h = disc(r, 6, 1, turn); rings = [put(disc(r * 1.45, 6, 1, turn), -.002), put(disc(r * 1.45, 6, 1, turn), .0016), put(h, .0022), put(h, high * .8), put(h * .82, high)]; v, f, a = _loft(rings, None); return v, np.concatenate([f, ears(h) + 24]), a  # noqa: E731


def ring_of(n, at, out, r, start=0.0):
    """Places for n bolts in a circle."""
    z = _unit(out); x = _unit(np.cross(z, (.3, .9, .28))); y = np.cross(z, x); return [np.asarray(at, float) + (x * np.cos(t) + y * np.sin(t)) * r for t in np.linspace(0, 2 * np.pi, n, endpoint=False) + start]


def coil(a, b, r, wire, turns, sides=6): t = np.linspace(0, 1, int(turns * 12) + 1); x = _unit(np.subtract(b, a)); y = _unit(np.cross(x, (.3, .5, .8))); z = np.cross(x, y); h = 2 * np.pi * turns * t[:, None]; return pt.tube(np.asarray(a, float) + np.subtract(b, a) * t[:, None] + (y * np.cos(h) + z * np.sin(h)) * r, wire, sides)[:2] + (np.zeros(((len(t)) * sides + 2, 1)),)
def hose(points, r, sides=8, n=14): import field as fd; v, f, _ = pt.tube(fd.curve(points, n), r, sides); return v, f, np.zeros((len(v), 1))  # noqa: E702
def _unit(v): v = np.asarray(v, float); return v / np.linalg.norm(v)
def mirrored(m): v, f, a = m; return v * [-1, 1, 1], f[:, ::-1], a


# ---------------------------------------------------------------- the yard
KINDS = {"yellow": 0, "rust": 1, "cast": 2, "chrome": 3, "rubber": 4, "primer": 5, "red": 6, "zinc": 7, "sage": 8}
PAINT = np.array([(.430, .318, .115), (.120, .058, .034), (.050, .044, .040), (.56, .55, .53), (.030, .029, .030), (.150, .185, .165), (.250, .045, .030), (.300, .300, .295), (.225, .285, .235)])
PALE = {0: (.500, .435, .285), 8: (.400, .440, .375)}          # what the sun has made of the paints on top
KEEP = np.array([.18, -.9, .20, 1.6, 2.0, .12, .15, .55, .12])          # how well the paint holds
SHINE = np.array([.58, .88, .50, .16, .66, .74, .55, .45, .62]); METAL = np.array([0, 0, .5, 1, 0, 0, 0, .8, 0])


class Yard:
    """All steel of one creature. add() puts a thing on a bone; pieces() gives them back, one piece for each bone and sheet."""
    def __init__(self, marks=None): self.all, self.marks, self.count = {}, marks, 0

    def add(self, mesh, bone, kind="yellow", sheet="body", size=1.0, jaw=0.0, tag="", both=False):
        v, f, _ = mesh; self.count += 1; a = np.tile([KINDS[kind], (self.count * .618) % 1], (len(v), 1)); self.all.setdefault((sheet, bone, size, jaw, tag), []).append((v, f, a))
        if both: self.add(mirrored(mesh), bone.replace("L ", "R ") if bone.startswith("L ") else bone, kind, sheet, size, jaw, tag and (tag.replace("L", "R") if tag.endswith("L") else tag))

    def bolts(self, places, out, bone, r=.009, kind="cast", both=False, **more):
        for i, p in enumerate(places): self.add(bolt(p, out, r, r * .9, i * .7), bone, kind, size=.8, both=both, **more)

    def pieces(self):
        return [pt.Piece(f"steel{i}", *pt.join(q), s, b, jaw=j, look=self.look, size=z, tag=t, close=True) for i, ((s, b, z, j, t), q) in enumerate(self.all.items())]

    def look(self, P, n, a, edge, joint):
        """Old paint over rust over steel. edge: 1 on an edge that gets knocked; joint: 1 where two parts meet and dirt and grease stay."""
        k = np.clip(np.round(a[:, 0]).astype(int), 0, len(PAINT) - 1); own = a[:, 1]; Q = P + own[:, None] * 7.3; big, mid, fine = soft(Q, 5, 3, seed=1), soft(Q, 24, 3, seed=2), soft(Q, 130, 2, seed=3); run = soft(Q * [1, .07, 1], 55, 3, seed=4); up = np.clip(n[:, 1], -1, 1); keep = KEEP[k]
        bare = step(-.06, .10, .55 * mid + .45 * big + .28 * fine + .75 * edge ** 1.5 + .22 * joint + .16 * up - keep); halo = step(-.42, .05, .55 * mid + .45 * big + .28 * fine + .75 * edge ** 1.5 + .22 * joint - keep) * (1 - bare); chrome, rub = (k == 3).astype(float), (k == 4).astype(float); soft_ = chrome + rub; halo = halo * (1 - soft_)
        c = PAINT[k] * (1 + .22 * big + .10 * fine + .25 * (own - .5))[:, None]; sun = step(-.35, .6, big + .5 * up) * .72
        for i, pale in PALE.items(): c = noise.mix(c, np.array(pale) * (1 + .15 * mid)[:, None], (sun * (k == i))[:, None])
        rust = noise.mix(np.array((.050, .027, .020)), np.array((.200, .082, .032)), step(-.45, .55, mid + .7 * fine)[:, None]); rust = over(rust, (.330, .145, .050), step(.25, .75, fine + .5 * mid + .3 * run) * .55); c = over(c, np.array((.27, .115, .045)) * (1 + .3 * fine)[:, None], halo * .60); c = over(c, np.array((.200, .098, .045)), step(.15, .62, run + .35 * halo) * .55 * (1 - soft_) * step(.75, .2, np.abs(up))); c = over(c, rust, bare * (1 - rub))
        c = over(c, np.array((.50, .48, .45)), step(.62, .95, edge + .35 * fine) * .40 * (1 - rub)); wear = step(.62, .95, edge + .35 * fine) * .40 * (1 - rub)
        if self.marks: c = self.marks(P, n, k, c, bare)
        oil = np.clip(step(.25, .95, joint + .30 * mid + .20 * run), 0, 1) * .75 * (1 - chrome * .4); c = over(c, (.022, .019, .016), oil); dust = np.clip(step(.25, .95, up + .25 * mid) * .55 + step(.75, .05, P[:, 1] + .12 * mid) * .55, 0, .8) * (1 - .8 * chrome); c = over(c, np.array((.300, .232, .160)) * (1 + .2 * fine)[:, None], dust); c = over(c, (.080, .070, .060), rub * step(.1, .7, fine + mid) * .4)
        rough = noise.mix(SHINE[k] + .12 * mid, .90, np.clip(bare * (1 - soft_) + .5 * halo, 0, 1)); rough = noise.mix(rough, .30, oil * .8); rough = noise.mix(rough, .95, dust); metal = np.clip(METAL[k] * (1 - bare * (1 - chrome)) + wear, 0, 1) * (1 - dust) * (1 - oil); h = .00045 * (1 - bare) * (1 - soft_) + bare * (1 - soft_) * (.0005 * fine + .0006 * mid) + .0012 * step(.55, .95, joint) * (.6 + .4 * soft(P, 300, 1, seed=7)) + rub * .0003 * fine
        return {"colour": np.clip(c, .004, 1), "rough": np.clip(rough, .10, 1), "bare": np.where(metal > .5, 0, .1), "height": h}
