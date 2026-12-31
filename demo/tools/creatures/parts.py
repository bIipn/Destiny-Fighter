"""Things that are not skin: horns, claws, teeth, eyes, chain links, cloth. Each is a Piece: points, faces, some numbers per point for the painter, and what it hangs on."""
from dataclasses import dataclass

import numpy as np


@dataclass
class Piece:
    name: str
    v: np.ndarray
    f: np.ndarray
    a: np.ndarray                      # numbers for the painter, one row per point
    sheet: str = "head"                # which picture it is painted on
    bone: object = "Head"              # a bone, or weights for all points
    jaw: object = 0.0                  # 1: goes with the lower jaw (or one number per point)
    look: object = None                # look(places, normals, numbers) -> dict(colour=, rough=, height=, bare=, glow=)
    size: float = 1.0                  # how much of the picture it gets, compared with the skin
    tag: str = ""
    close: bool = False                # look() also wants to know how near the next edge and the next other part are (see bake.Shade.rims)
    copies: tuple = (1, 1)             # so many equal things one after the other, and how many of them get a place of their own on the picture


def tube(p, r, sides=8, cap=True, flat=1.0, side=None, wind=0.0):
    """A pipe along a line, its numbers: how far along (0..1), round (0..1), metres along. flat: how thick it is across `side`."""
    p = np.asarray(p, float); n = len(p); r = np.broadcast_to(np.asarray(r, float), (n,)); e = np.gradient(p, axis=0); e /= np.linalg.norm(e, axis=1, keepdims=True) + 1e-12; y = np.array(side if side is not None else (0.31, 0.9, 0.3), float); V, A = [], []; s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]
    for i in range(n):
        y = y - e[i] * (y @ e[i]); y /= np.linalg.norm(y) + 1e-12; z = np.cross(e[i], y); th = np.linspace(0, 2 * np.pi, sides, endpoint=False) + wind * i; V.append(p[i] + r[i] * (y * np.cos(th)[:, None] + z * np.sin(th)[:, None] * flat)); A.append(np.stack([np.full(sides, s[i] / s[-1]), th / (2 * np.pi), np.full(sides, s[i])], 1))
    F = [(i * sides + j, i * sides + (j + 1) % sides, (i + 1) * sides + (j + 1) % sides, (i + 1) * sides + j) for i in range(n - 1) for j in range(sides)]; f = [t for a, b, c, d in F for t in ((a, b, c), (a, c, d))]; V, A = np.concatenate(V), np.concatenate(A)
    if cap:
        for i, o in ((0, 1), (n - 1, 0)): k = len(V); V = np.vstack([V, p[i] + e[i] * r[i] * (.35 if i else -.35)]); A = np.vstack([A, [s[i] / s[-1], .5, s[i]]]); f += [(k, i * sides + (j + 1) % sides, i * sides + j) if o else (k, i * sides + j, i * sides + (j + 1) % sides) for j in range(sides)]
    return V, np.array(f, np.int64), A


def join(items):
    """Several (points, faces, numbers) as one."""
    v, f, a, k = [], [], [], 0
    for i, (p, t, q) in enumerate(items): v.append(p); f.append(t + k); a.append(np.column_stack([q, np.full(len(p), i)])); k += len(p)
    return np.concatenate(v), np.concatenate(f), np.concatenate(a)


def ball(c, r, rings=10, sides=16, front=(0, 0, 1), up=(0, 1, 0), stretch=(1, 1, 1)):
    """A ball whose pole looks forward: its numbers are the angle from the front (0..1 half way round) and the direction there."""
    z = np.asarray(front, float) / np.linalg.norm(front); x = np.cross(up, z); x /= np.linalg.norm(x); y = np.cross(z, x); V, A = [], []; r = np.broadcast_to(np.asarray(r, float), ())
    V.append(z * r * stretch[2]); A.append((0, 0, 0))
    for i in range(1, rings):
        t = np.pi * (i / rings) ** 1.35
        for j in range(sides): h = 2 * np.pi * j / sides; V.append(r * (x * np.sin(t) * np.cos(h) * stretch[0] + y * np.sin(t) * np.sin(h) * stretch[1] + z * np.cos(t) * stretch[2])); A.append((t / np.pi, np.sin(t) * np.cos(h), np.sin(t) * np.sin(h)))
    V.append(-z * r); A.append((1, 0, 0)); f = [(0, 1 + j, 1 + (j + 1) % sides) for j in range(sides)]
    for i in range(rings - 2): f += [q for j in range(sides) for q in ((1 + i * sides + j, 1 + (i + 1) * sides + j, 1 + (i + 1) * sides + (j + 1) % sides), (1 + i * sides + j, 1 + (i + 1) * sides + (j + 1) % sides, 1 + i * sides + (j + 1) % sides))]
    e = len(V) - 1; f += [(e, 1 + (rings - 2) * sides + (j + 1) % sides, 1 + (rings - 2) * sides + j) for j in range(sides)]; return np.array(V) + c, np.array(f, np.int64), np.array(A, float)


def link(c, along, across, long=0.05, wide=0.034, thick=0.009, sides=6, steps=14):
    """One link of a chain: an oval ring."""
    x = np.asarray(along, float) / np.linalg.norm(along); y = np.asarray(across, float); y = y - x * (x @ y); y /= np.linalg.norm(y); z = np.cross(x, y); t = np.linspace(0, 2 * np.pi, steps, endpoint=False); a, b = long / 2 - thick, wide / 2 - thick; e = 2.6; cx, cy = np.sign(np.cos(t)) * np.abs(np.cos(t)) ** (2 / e) * a, np.sign(np.sin(t)) * np.abs(np.sin(t)) ** (2 / e) * b; V, A = [], []
    for i in range(steps):
        d = np.array([cx[(i + 1) % steps] - cx[i - 1], cy[(i + 1) % steps] - cy[i - 1]]); d /= np.linalg.norm(d); n = x * d[1] - y * d[0]; m = np.asarray(c, float) + x * cx[i] + y * cy[i]
        for j in range(sides): h = 2 * np.pi * j / sides; V.append(m + thick * (n * np.cos(h) + z * np.sin(h))); A.append((i / steps, j / sides, abs(cx[i]) / a))
    f = [q for i in range(steps) for j in range(sides) for q in ((i * sides + j, ((i + 1) % steps) * sides + j, ((i + 1) % steps) * sides + (j + 1) % sides), (i * sides + j, ((i + 1) % steps) * sides + (j + 1) % sides, i * sides + (j + 1) % sides))]; f = np.array(f, np.int64); V = np.array(V)
    if np.einsum("ij,ij->i", np.cross(V[f[:, 1]] - V[f[:, 0]], V[f[:, 2]] - V[f[:, 0]]), V[f[:, 0]] - (np.asarray(c) + x * cx[f[:, 0] // sides, None] + y * cy[f[:, 0] // sides, None])).sum() < 0: f = f[:, ::-1]
    return V, f, np.array(A, float)


def chain(points, long=0.05, wide=0.034, thick=0.009, up=(0, 1, 0), sides=6, steps=12, roll=0.0):
    """Links along a line, every other one turned."""
    p = np.asarray(points, float); s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]; pitch = long - 2.1 * thick; n = max(int(round(s[-1] / pitch)), 1); t = (np.arange(n) + .5) * s[-1] / n; at = np.stack([np.interp(t, s, p[:, i]) for i in range(3)], 1); d = np.stack([np.interp(t + .004, s, p[:, i]) - np.interp(t - .004, s, p[:, i]) for i in range(3)], 1); out = []
    for i in range(n): x = d[i] / np.linalg.norm(d[i]); u = np.asarray(up, float); u = u - x * (x @ u); u /= np.linalg.norm(u) + 1e-9; w = np.cross(x, u); a = np.radians(45 + roll) if i % 2 else np.radians(-45 + roll); out.append(link(at[i], x, u * np.cos(a) + w * np.sin(a), long, wide, thick, sides, steps))
    return join(out)


def sheet(grid, a=None):
    """A cloth from a grid of points (rows, columns, 3); numbers: across 0..1, down 0..1."""
    g = np.asarray(grid, float); n, m = g.shape[:2]; f = [q for i in range(n - 1) for j in range(m - 1) for q in ((i * m + j, (i + 1) * m + j, (i + 1) * m + j + 1), (i * m + j, (i + 1) * m + j + 1, i * m + j + 1))]; v, u = np.meshgrid(np.linspace(0, 1, n), np.linspace(0, 1, m), indexing="ij"); return g.reshape(-1, 3), np.array(f, np.int64), np.stack([u.ravel(), v.ravel()], 1) if a is None else a


def tooth(root, tip, wide, deep, side, bend=0.0, rings=5, sides=7, blunt=0.35):
    """A tooth from its root to its tip; bend: how far its middle bows out (in lengths) along `side` crossed with the tooth."""
    p0, p1 = np.asarray(root, float), np.asarray(tip, float); L = np.linalg.norm(p1 - p0); t = np.linspace(0, 1, rings) ** .85; out = np.cross(np.asarray(side, float), (p1 - p0) / L); p = p0 + (p1 - p0) * t[:, None] + out * (np.sin(t * np.pi) * bend * L)[:, None]; r = wide / 2 * np.where(t < .15, .92 + .5 * t, 1) * (1 - (1 - blunt) * np.clip((t - .15) / .85, 0, 1) ** 1.6); return tube(p, r, sides, True, deep / wide, side)

