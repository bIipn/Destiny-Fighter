"""Cuts the painted view (far/vista.cpp) into pictures and builds the strips that carry them.

far.py <folder with the .raw and .edge files>

Three layers by distance, three sectors side by side, three hours. Each strip stands as far away as the land it shows (near, mid,
far), and its upper edge follows the ridge exactly, so the layers shift against each other when the camera moves and the sky of the
game stands behind them. All pictures of one sector and hour share one file: far_<hour>_<a|b|c>.jpg."""

import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "tex"))
sys.path.insert(0, os.path.join(HERE, "..", "..", ".."))
import canvas  # noqa: E402
import dfio  # noqa: E402

OUT = canvas.OUT = os.path.normpath(os.path.join(HERE, "..", "..", "..", "..", "assets", "env", "zalbari"))
HOURS = {"night": 0.10, "sunset": 1.30, "day": 1.00}  # the light that white stands for
AWAY = {"near": 900.0, "mid": 1900.0, "far": 2800.0}
ROWS = {"near": (-13.0, 17.5), "mid": (-10.5, 11.0), "far": (-3.0, 10.5)}  # the heights that are kept, in degrees
FOOT = {"near": -40.0, "mid": -17.0, "far": -8.0}  # the lowest row of the picture is drawn out down to here, for an eye that looks over the wall from above
FROM, TO, SECTORS, WIDE, GUTTER, EYE = -130.0, 130.0, "abc", 2048, 2, 1.5
SPAN = (TO - FROM) / len(SECTORS)
PX = (WIDE - 2 * GUTTER) / SPAN  # pixels per degree: vista has to paint with this


def views(folder):
    v = {}
    for line in open(os.path.join(folder, "views.txt")):
        n, w, h, a0, a1, e0, e1 = line.split()
        v[n] = dict(w=int(w), h=int(h), a0=float(a0), a1=float(a1), e0=float(e0), e1=float(e1), edge=np.fromfile(os.path.join(folder, n + ".edge"), np.float32))
    return v


def layout():
    """Where each layer lies in the shared picture: name -> (first row, rows)."""
    y, out = 0, {}
    for n, (lo, hi) in ROWS.items():
        k = int(round((hi - lo) * PX))
        out[n] = (y + GUTTER, k)
        y += k + 2 * GUTTER
    return out, (y + 3) // 4 * 4


def pictures(folder):
    v, (place, tall) = views(folder), layout()
    for hour, white in HOURS.items():
        sheets = [np.zeros((tall, WIDE, 3), np.float32) for _ in SECTORS]
        for n, q in v.items():
            raw = np.fromfile(os.path.join(folder, "%s_%s.raw" % (n, hour)), np.float32).reshape(q["h"], q["w"], 3)
            y0, k = place[n]
            row = np.clip(np.round((q["e1"] - ROWS[n][1]) * PX).astype(int) + np.arange(-GUTTER, k + GUTTER), 0, q["h"] - 1)
            for i, sheet in enumerate(sheets):
                col = np.round((FROM + i * SPAN - q["a0"]) * PX).astype(int) + np.arange(-GUTTER, WIDE - GUTTER)
                col = np.clip(col, 0, q["w"] - 1)
                sheet[y0 - GUTTER : y0 + k + GUTTER] = raw[row][:, col]
        for s, sheet in zip(SECTORS, sheets):
            canvas.save_color("far_%s_%s" % (hour, s), sheet / white, 86)


def corners(x, y, off):
    """Which points of a line are needed so that what is left out lies no further than `off` beside it."""
    keep, todo = {0, len(x) - 1}, [(0, len(x) - 1)]
    while todo:
        a, b = todo.pop()
        if b - a > 1:
            d = np.abs(y[a + 1 : b] - np.interp(x[a + 1 : b], [x[a], x[b]], [y[a], y[b]]))
            if d.max() > off:
                k = a + 1 + int(np.argmax(d))
                keep.add(k)
                todo += [(a, k), (k, b)]
    return np.array(sorted(keep))


def strips(folder, off=0.8):
    """One model per hour: the same strips, each with the pictures of its hour. off: how many pixels the edge may miss the ridge."""
    v, (place, tall) = views(folder), layout()
    parts = []
    for i, s in enumerate(SECTORS):
        V, T, base = [], [], 0
        for n, q in v.items():
            y0, k = place[n]
            lo, hi = ROWS[n]
            x = np.arange(0, WIDE - 2 * GUTTER + 1)
            at = np.clip((i * SPAN + FROM + x / PX - q["a0"]) * PX, 0, q["w"] - 1)
            ridge = np.minimum(np.interp(at, np.arange(q["w"]) + 0.5, q["edge"]), hi - 0.1)
            k = np.union1d(corners(x, ridge * PX, off), np.arange(0, len(x), 73))  # and a point every three degrees, for the strip is round
            x, ridge = x[k], ridge[k]
            az = FROM + i * SPAN + x / PX
            steps = np.array([0, 0.5, 1.0])
            el = lo + (np.maximum(ridge, lo + 0.05) - lo)[None] * steps[:, None]
            row = np.vstack([el[:1] + 0.5 / PX, el])
            el = np.vstack([np.full_like(el[:1], FOOT[n]), el])
            r = AWAY[n]
            p = np.stack([np.cos(np.radians(az))[None] * r * np.ones_like(el), EYE + r * np.tan(np.radians(el)), np.sin(np.radians(az))[None] * r * np.ones_like(el)], -1)
            uv = np.stack([(GUTTER + x)[None] / WIDE * np.ones_like(el), (y0 + (hi - row) * PX) / tall], -1)
            m, c = el.shape
            a = (np.arange(m - 1)[:, None] * c + np.arange(c - 1)).ravel() + base
            T += [np.stack([a, a + 1, a + c], -1), np.stack([a + 1, a + c + 1, a + c], -1)]
            nrm = -np.stack([np.cos(np.radians(az))[None] * np.ones_like(el), np.zeros_like(el), np.sin(np.radians(az))[None] * np.ones_like(el)], -1)
            V.append((p.reshape(-1, 3), nrm.reshape(-1, 3), uv.reshape(-1, 2)))
            base += m * c
        parts.append((s, [np.concatenate(z) for z in zip(*V)], np.concatenate(T)))
    for hour in HOURS:
        mesh, verts, index, first, base = dfio.Mesh(), [], [], 0, 0
        for s, (p, n, uv), t in parts:
            f = np.cross(p[t[:, 1]] - p[t[:, 0]], p[t[:, 2]] - p[t[:, 0]])
            t = np.where((np.sum(f * n[t[:, 0]], 1) < 0)[:, None], t[:, ::-1], t)
            w = dfio.make_verts(p, n, uv)
            w["color"][:] = 255
            verts.append(w)
            index.append(t.ravel() + base)
            mesh.subs.append(["zb_far_%s_%s" % (hour, s), first, t.size])
            first, base = first + t.size, base + len(p)
        mesh.verts, mesh.indices = np.concatenate(verts), np.concatenate(index).astype("<u4")
        dfio.fix_tangents(mesh)
        mesh.save(os.path.join(OUT, "far_%s.dfm" % hour))
    print("far_*: %d triangles" % (len(mesh.indices) // 3))


def lights(folder):
    """The lit windows of the hamlet across the gorge: little squares just in front of the painted ones, so that they shine as lamps do."""
    r, p, n, t = AWAY["near"] - 12, [], [], []
    for az, el, k in np.loadtxt(os.path.join(folder, "lights.txt")):
        a, e, s = np.radians(az), np.radians(el), r * np.radians(0.021 + 0.016 * k)
        out, side = np.array([np.cos(a), 0, np.sin(a)]), np.array([-np.sin(a), 0, np.cos(a)])
        c = out * r + [0, EYE + r * np.tan(e), 0]
        t += [(len(p), len(p) + 1, len(p) + 2), (len(p), len(p) + 2, len(p) + 3)]
        p += [c - side * s + [0, s, 0], c + side * s + [0, s, 0], c + side * s - [0, s, 0], c - side * s - [0, s, 0]]
        n += [-out] * 4
    mesh, p, n, t = dfio.Mesh(), np.array(p), np.array(n), np.array(t)
    f = np.cross(p[t[:, 1]] - p[t[:, 0]], p[t[:, 2]] - p[t[:, 0]])
    t = np.where((np.sum(f * n[t[:, 0]], 1) < 0)[:, None], t[:, ::-1], t)
    mesh.verts, mesh.indices = dfio.make_verts(p, n, np.tile([0.5, 0.5], (len(p), 1))), t.ravel().astype("<u4")
    mesh.verts["color"][:] = 255
    mesh.subs = [["zb_window", 0, t.size]]
    dfio.fix_tangents(mesh)
    mesh.save(os.path.join(OUT, "far_windows.dfm"))
    print("far_windows: %d" % (len(p) // 4))


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("%.4f" % PX)
    else:
        pictures(sys.argv[1])
        strips(sys.argv[1])
        lights(sys.argv[1])
