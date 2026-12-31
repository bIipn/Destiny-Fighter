"""What every head needs: a frame of its own, eyes that are wet, teeth, a tongue, and the nails and claws of the hands and feet."""
import numpy as np

import body as bd
import field as fd
import noise
import parts as pt
from noise import mix, soft, step


class Frame:
    """Places in a head: x to its left, y up, z out of the face, in metres times `size`. nod: how far the head hangs forward, in degrees."""
    def __init__(self, at, nod=0.0, size=1.0): self.at, self.T, self.size = np.asarray(at, float), fd.turned(nod, 0, 0).T, size

    def __call__(self, x, y, z): return self.at + self.T @ np.array([x, y, z], float) * self.size

    def seen(self, p): return (p - self.at) @ self.T / self.size

    def turn(self, x=0, y=0, z=0): return fd.turned(x, y, z) @ self.T.T

    def way(self, x, y, z): return self.T @ np.array([x, y, z], float)

    def arc(self, wide, y, z, deep, n=9, reach=82): t = np.radians(np.linspace(-reach, reach, n)); return np.stack([self(wide * np.sin(a), y, z + deep * np.cos(a)) for a in t])      # the bow of a gum or a lip


# ---------------------------------------------------------------- eyes
def iris(dark, light, white=((.30, .20, .14), (.13, .075, .055)), edge=.52, pupil=("round", .18), veins=.6, fog=None, shine=None):
    """How an eyeball is painted. dark, light: colours of the iris; white: colours of the eyeball next to it and further back; edge: size of the iris in radians; pupil: ("round", size), ("slit", width, height) or ("bar", width, height); fog: colour of a blind eye; shine: what comes back out of it when headlights hit it at night, as with many animals."""
    def look(P, n, a):
        r = a[:, 0] * np.pi; x, y = a[:, 1], a[:, 2]; k = soft(P, 700, 3, seed=2); th = np.arctan2(y, x); ray = .5 + .5 * np.sin(th * 23 + 5 * soft(P, 300, 2)) * step(.3 * edge, .6 * edge, r); inside = 1 - step(edge * .96, edge * 1.05, r)
        hole = 1 - step(pupil[1] * .94, pupil[1] * 1.10, r) if pupil[0] == "round" else 1 - step(.86, 1.14, np.sqrt((np.abs(x) / pupil[1]) ** 2.6 + (np.abs(y) / pupil[2]) ** 2.6))
        w = mix(np.array(white[0]), np.array(white[1]), step(.55, 1.1, r)[:, None]) * (1 + .3 * k)[:, None]; w = mix(w, np.array([.36, .07, .045]), (step(.80, 1, noise.ridged(P, 260, 2, seed=6)) * veins)[:, None]); ring = np.exp(-((r - edge) / .055) ** 2)
        c = mix(w, mix(np.array(dark), np.array(light), np.clip(ray * .65 + .45 * step(edge * .95, edge * .45, r), 0, 1)[:, None]), inside[:, None]); c = mix(c, np.array(dark) * .16, (ring * .85 * inside)[:, None]); c = mix(c, np.array([.004, .004, .005]), hole[:, None])
        if fog: c = mix(c, np.array(fog) * (1 + .16 * k - .10 * step(.22, .10, r))[:, None], ((1 - step(edge * .8, edge * 1.2, r + .06 * k)) * .93)[:, None])
        return {"colour": np.clip(c, 0, 1), "rough": np.full(len(P), .13 if fog else .07), "bare": np.full(len(P), .1), "ao": 1 - .45 * step(.7, 1.2, r), "glow": np.array(shine or (0, 0, 0)) * (inside * (1 - hole) * (.45 + .55 * ray) * step(edge * 1.1, edge * .4, r))[:, None]}
    return look


def eyes(b, F, r, nod, turn, left, right=None, size=2.6, sides=18):
    """Two eyeballs; nod, turn: which way the left one looks, in degrees. left, right: iris()."""
    out = []
    for s, n, l in ((1, "LEye", left), (-1, "REye", right or left)): v, t, a = pt.ball(b[n], r, 12, sides, front=F.turn(nod, s * turn)[2]); out.append(pt.Piece(n, v, t, a, "head", "Head", look=l, size=size))
    return out


def rims(f, F, e, r, nod, turn, s, up=.46, down=.42, wide=1.02, tilt=8, thick=.0030, fold=.0040, bag=.0034, duct=.020, part="skin", bone="Head", shell=.0034):
    """The skin round an eyeball at e: a shell with an almond cut into it, a rim along the opening, a fold above, a bag below and a wet corner. up, down: how far it opens, wide: half its width, in radians; tilt: how far the outer corner is drawn up, in degrees."""
    R = F.turn(nod, s * turn); a = np.radians(s * tilt); x, y, z = R[0] * np.cos(a) + R[1] * np.sin(a), R[1] * np.cos(a) - R[0] * np.sin(a), R[2]; o = dict(part=part, bone=bone); t = np.linspace(-1, 1, 11); bow = (1 - t ** 2) ** .55
    def on(h, d, w=1.0): return np.stack([e + (r + d) * (np.cos(q) * np.sin(g * wide * w) * x + np.sin(q) * y + np.cos(q) * np.cos(g * wide * w) * z) for g, q in zip(t, h)])
    f.egg(e + z * r * 1.05, (r * 1.45, r * 1.15, r * .95), k=.012, turn=np.stack([x, y, z]), op=fd.CUT); f.egg(e, r + shell, k=.010, **o); f.line(on((up - down) / 2 * bow, .001), np.maximum(r * np.sin((up + down) / 2 * bow), .0008), k=.0015, op=fd.CUT); f.egg(e, r + .0005, k=.0008, op=fd.CUT)
    f.line(on(up * bow + thick / r * .55, .0014), thick * (.55 + .45 * bow), k=.0030, **o); f.line(on(-down * bow - thick / r * .50, .0012), thick * .88 * (.55 + .45 * bow), k=.0030, **o)
    f.line(on((up + .36) * bow ** .6 + .10, .0022, 1.16), fold * (.45 + .55 * bow), k=.0040, **o); f.line(on(-(down + .34) * bow ** .6 - .10, .0016, 1.10), bag * (.4 + .6 * bow), k=.0050, **o)
    c = on(0 * bow, .0012)[0 if s > 0 else -1]; f.line([c, c - s * R[0] * duct * .35 - R[1] * duct * .22 + R[2] * duct * .28, c - s * R[0] * duct * .55 - R[1] * duct * .70 + R[2] * duct * .55], [.0024, .0019, .0008], k=.004, op=fd.CUT)


# ---------------------------------------------------------------- mouths
def ivory(clean=(.62, .52, .35), stain=(.20, .125, .065), worn=(.36, .25, .15), much=.85):
    """Teeth and claws: brown at the root, worn at the tip."""
    def look(P, n, a): k = soft(P, 160, 3); c = mix(np.array(clean), np.array(stain), (step(.35, .0, a[:, 0] + .2 * k) * much)[:, None]); c = mix(c, np.array(worn), (step(.75, 1, a[:, 0]) * .6)[:, None]) * (1 + .3 * k)[:, None]; return {"colour": np.clip(c, 0, 1), "rough": np.full(len(P), .24), "bare": np.full(len(P), .1), "height": .0003 * k}
    return look


def flesh(P, n, a): k = soft(P, 260, 3); c = np.array([.33, .115, .11]) * (1 + .35 * k)[:, None]; return {"colour": c, "rough": np.full(len(P), .28), "bare": np.full(len(P), 1.0), "height": .0006 * k}


def tongue(F, x, y, z, wide, long, high=.42, nod=6): v, t, a = pt.ball(F(x, y, z), wide, 8, 12, front=F.way(0, np.sin(np.radians(nod)), 1.0), stretch=(1.0, high, long)); return pt.Piece("tongue", v, t, a, "head", "Head", jaw=1.0, look=flesh)


# ---------------------------------------------------------------- nails and claws
def claw(at, way, up, long, r, bend=.5, sides=7, rings=6, flat=.72, sharp=.12):
    """A claw from `at` along `way`, its back towards `up`, curling down."""
    way, up = np.asarray(way, float) / np.linalg.norm(way), np.asarray(up, float); up = up - way * (up @ way); up /= np.linalg.norm(up); t = np.linspace(0, 1, rings); a = t * bend; p = at + np.outer(np.sin(a) / max(bend, 1e-3), way) * long - np.outer((1 - np.cos(a)) / max(bend, 1e-3), up) * long + np.outer(t * (1 - t) * long * .10, up); return pt.tube(p, r * (1 - (1 - sharp) * t ** 1.5), sides, flat=flat, side=up)


def nail(c, x, y, z, wide, long, r):
    """A thick, chipped nail: long way x, outside y."""
    n, m = 5, 6; g = np.zeros((n, m, 3)); low = np.zeros((n, m, 3))
    for i in range(n):
        for j in range(m): u, w = i / (n - 1), j / (m - 1) * 2 - 1; chip = r.uniform(-.10, .06) if i == n - 1 else 0; g[i, j] = c + x * long * (u - .35 + chip) + z * w * wide * (.86 + .14 * np.sin(u * 3)) + y * (.0045 - .0085 * w * w * (wide / .014) + .0015 * np.sin(u * np.pi)); low[i, j] = g[i, j] - y * .0035 - x * (.0015 if i == n - 1 else 0)
    v, t, a = pt.sheet(g); v2, t2, a2 = pt.sheet(low); k = len(v); edge = [(i * m, (i + 1) * m) for i in range(n - 1)] + [((n - 1) * m + j, (n - 1) * m + j + 1) for j in range(m - 1)] + [((i + 1) * m + m - 1, i * m + m - 1) for i in range(n - 1)] + [(j + 1, j) for j in range(m - 1)]
    t = np.concatenate([t, t2[:, ::-1] + k, np.array([q for p, o in edge for q in ((p, p + k, o + k), (p, o + k, o))])]); v = np.concatenate([v, v2]); a = np.concatenate([a, a2]); mid = v.mean(0); fl = np.einsum("ij,ij->i", np.cross(v[t[:, 1]] - v[t[:, 0]], v[t[:, 2]] - v[t[:, 0]]), v[t].mean(1) - mid).sum(); return v, t if fl > 0 else t[:, ::-1], a


def horny(dark=(.115, .090, .070), light=(.36, .30, .22)):
    def look(P, n, a): k = soft(P, 240, 3); along = a[:, 1] if a.shape[1] == 2 else a[:, 0]; ridge = np.sin(a[:, 0] * 60 + 3 * k) if a.shape[1] == 2 else np.sin(along * 34 + 3 * k); c = mix(np.array(dark), np.array(light), step(.45, 1.0, along + .25 * k)[:, None]) * (1 + .25 * k + .10 * ridge)[:, None]; return {"colour": np.clip(c, 0, 1), "rough": .42 + .2 * k, "bare": np.full(len(P), .1), "height": .00025 * ridge + .0003 * k}
    return look


def on_fingers(b, ends, make, look, size=.9, sheet="head"):
    """One piece per finger. ends: what anatomy.hand gave, by side; make(end, way, up, thick, finger) -> points, faces, numbers."""
    return [pt.Piece(f"nail{s}{i}", *make(*e, i), sheet, f"{s}Finger{i}2", look=look, size=size) for s, all_ in ends.items() for i, e in all_.items()]


def bone(name): return bd.B[name]
