"""Covering a body with many pieces: bark, slabs, scales. Each piece is a shape of its own that belongs to one bone, so it stays stiff when the body bends."""
import numpy as np

import field as fd


def limb(f, a, b, ra, rb, rows, around, thick, bone, part, seed, side=None, flat=(1, 1), arc=(0, 360), long=1.2, wide=1.1, twist=0.0, lean=0.0, skip=0.0, out=0.0, jitter=0.25, k=0.006, round=0.4, ends=(0.0, 1.0), chip=0.35):
    """Slabs around a limb from a to b. twist: degrees the grain winds; lean: how far the lower end of a slab stands off (degrees); skip: share left out; chip: how uneven the sizes are."""
    r = np.random.default_rng(seed); a, b = np.asarray(a, float), np.asarray(b, float); X, Y, Z = fd.along(a, b, side); L = np.linalg.norm(b - a)
    for i in range(rows):
        t0 = ends[0] + (ends[1] - ends[0]) * (i + 0.5) / rows; turn = r.uniform(0, 360)
        for j in range(around):
            if r.random() < skip: continue
            t = t0 + (r.random() - 0.5) * jitter / rows; th = np.radians(arc[0] + (arc[1] - arc[0]) * ((j + 0.5 + (r.random() - 0.5) * jitter * 1.6) / around) + (turn if arc[1] - arc[0] >= 360 else 0)); rad = ra * (1 - t) + rb * t
            at = a + X * L * t + (Y * np.cos(th) * flat[0] + Z * np.sin(th) * flat[1]) * (rad + out); n = Y * np.cos(th) / flat[0] + Z * np.sin(th) / flat[1]; n /= np.linalg.norm(n); x = X - n * (X @ n); x /= np.linalg.norm(x); y = np.cross(n, x); w = np.radians(twist + r.normal() * 5); x, y = x * np.cos(w) + y * np.sin(w), y * np.cos(w) - x * np.sin(w)
            e = np.radians(lean + r.normal() * 4); x, n = x * np.cos(e) + n * np.sin(e), n * np.cos(e) - x * np.sin(e); arc_len = np.radians(arc[1] - arc[0]) * rad * (flat[0] + flat[1]) / 2; s = 1 + chip * (r.random(3) - 0.5) * 2
            h = thick * s[2]; f.slab(at, (L * (ends[1] - ends[0]) / rows * 0.5 * long * s[0], arc_len / around * 0.5 * wide * s[1], h), round=h * round * 2, k=k, turn=np.stack([x, y, n]), bone=bone, part=part)


def knots(f, a, b, ra, rb, count, size, bone, part, seed, side=None, flat=(1, 1), k=0.02, arc=(0, 360), squash=0.7):
    """Lumps on a limb: slag, burls, warts."""
    r = np.random.default_rng(seed); a, b = np.asarray(a, float), np.asarray(b, float); X, Y, Z = fd.along(a, b, side)
    for _ in range(count):
        t, th = r.random(), np.radians(r.uniform(*arc)); rad = ra * (1 - t) + rb * t; n = Y * np.cos(th) * flat[0] + Z * np.sin(th) * flat[1]; s = size * r.uniform(0.55, 1.3); m = n / np.linalg.norm(n); x = X * np.cos(1) + np.cross(m, X) * np.sin(1); x -= m * (x @ m); x /= np.linalg.norm(x)
        f.egg(a + (b - a) * t + n * rad, (s * r.uniform(0.8, 1.4), s * r.uniform(0.7, 1.1), s * squash), k=k, turn=np.stack([x, np.cross(m, x), m]), bone=bone, part=part)


def branch(points, r0, r1, seed, n=10, wander=0.15, bumps=0.12):
    """A crooked branch through a few points: its line and its thickness along it."""
    import noise
    p, r = fd.curve(points, n, np.linspace(r0, r1, len(points))); L = np.linalg.norm(p[-1] - p[0]); q = p * 9 + seed * 3.7
    p = p + np.stack([noise.soft(q, 1, 2, seed=seed + i) for i in range(3)], 1) * L * wander * np.linspace(0.2, 1, n)[:, None]; return p, r * (1 + bumps * noise.soft(q + 5, 2.1, 1, seed=seed + 9))


def strands(f, a, b, ra, rb, count, thick, bone, part, seed, twist=60, side=None, flat=(1, 1), over=(0.06, 0.05), wander=0.03, k=0.012, swell=0.25, start=0.0, n=9):
    """Thick roots wound round a limb. over: how far they stick out past both ends (in lengths)."""
    r = np.random.default_rng(seed); a, b = np.asarray(a, float), np.asarray(b, float); X, Y, Z = fd.along(a, b, side); L = np.linalg.norm(b - a); import noise
    for j in range(count):
        t0, t1 = -over[0] * r.uniform(.2, 1.6), 1 + over[1] * r.uniform(.2, 1.6); t = np.linspace(t0, t1, n); th = np.radians(start + 360 / count * (j + r.uniform(-.18, .18)) + twist * (t - .5) * r.uniform(.7, 1.3)); rad = ra + (rb - ra) * t; w = thick * r.uniform(1 - swell, 1 + swell)
        p = a + X * (L * t)[:, None] + Y * (np.cos(th) * rad * flat[0])[:, None] + Z * (np.sin(th) * rad * flat[1])[:, None]; q = np.stack([t * L * 6 + j * 7.7, np.full(n, seed * 1.3), np.full(n, j * 2.1)], 1); p = p + np.stack([noise.soft(q, 1, 1, seed=seed + i) for i in range(3)], 1) * wander
        f.line(p, w * (1 + swell * noise.soft(q + 3.3, 1.4, 1, seed=seed + 5)) * np.interp(t, [t0, 0.02, 0.98, t1], [.72, 1, 1, .72]), k=k, bone=bone, part=part)
