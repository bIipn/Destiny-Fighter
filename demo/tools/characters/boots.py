"""Flat fight boots, built round the bare foot: a leather upper from the toes over the heel up the leg, a thin rubber sole, laces, a coloured collar.

They live in the body picture, where the bare feet used to be. Lengths are metres at the avatar's original size.
"""
import numpy as np
from scipy.spatial import ConvexHull, cKDTree

import mesh as mx
import paint as pt
import props

ROUND = 20                                                        # points round the upper
EDGE = 36                                                         # points round the sole
BOX = {"L": (0.508, 0.802, 0.758, 0.994), "R": (0.242, 0.802, 0.492, 0.994)}      # free places in the body picture: left, top, right, bottom
SOLE = 0.042                                                      # width of the strip at the right of each box that holds the sole


def _frame(m, side):
    """Ankle on the ground, the way the foot points, across it (to his left)."""
    P = m.bind_world()[0][0]; a, t = P[mx.B[side + " Foot"]], P[mx.B[side + " Toe0"]]
    f = (t - a) * [1, 0, 1]; f /= np.linalg.norm(f)
    return a * [1, 0, 1], f, np.cross([0, 1.0, 0], f)

def _outline(points, angles):
    """Taut outline round flat points: its middle, and the reach from there in each direction (0 up, a quarter turn: right)."""
    c = (points.min(0) + points.max(0)) / 2; h = points[ConvexHull(points).vertices] - c; e = np.roll(h, -1, 0) - h
    d = np.stack([np.sin(angles), np.cos(angles)], 1); det = -d[:, None, 0] * e[None, :, 1] + d[:, None, 1] * e[None, :, 0]; det = np.where(np.abs(det) < 1e-12, 1e-12, det)
    t = (-h[None, :, 0] * e[None, :, 1] + h[None, :, 1] * e[None, :, 0]) / det; u = (d[:, None, 0] * h[None, :, 1] - d[:, None, 1] * h[None, :, 0]) / det
    out = np.where((u >= -1e-9) & (u <= 1 + 1e-9), t, 0).max(1)
    return c, d, np.convolve(np.concatenate([out[-2:], out, out[:2]]), [0.1, 0.2, 0.4, 0.2, 0.1], "valid")

def _ring(q, origin, right, up, angles, cloth, thick=0.006):
    """Outline of the foot in the plane through `origin` spanned by right and up, `cloth` metres off the skin."""
    s = q[np.abs((q - origin) @ np.cross(right, up)) < thick] - origin
    c, d, out = _outline(np.stack([s @ right, s @ up], 1), angles); at = c + d * (out + cloth)[:, None]
    return origin + at[:, :1] * right + at[:, 1:] * up

def _upper(m, q, side, top):
    """Rings of the leather from the tip of the toes to the collar, and the lining just inside it."""
    ankle, f, across = _frame(m, side); up = np.array([0, 1.0, 0]); th = np.linspace(0, 2 * np.pi, ROUND, endpoint=False); reach, y = (q - ankle) @ f, q[:, 1]
    foot = q[y < 0.125]; tip = reach[y < 0.05].max(); bend = 0.055; step = foot[np.abs(foot @ f - ankle @ f - bend) < 0.004][:, 1].max()       # where the foot turns into the leg
    along = np.linspace(0, 1, 9); rows = [_ring(foot, ankle + f * (tip - 0.006 - (tip - 0.006 - bend) * k), across, up, th, 0.0042) for k in along]
    for r, k in zip(rows, along): r[:, 1] *= max(1.0, (0.032 + 0.05 * k) / r[:, 1].max())                                             # a toe box has room above the toes
    c = rows[0].mean(0) * [1, 0, 1] + [0, 0.016, 0]; rows = [c + f * go + (rows[0] - c) * size for go, size in ((0.0125, 0.02), (0.0118, 0.42), (0.0090, 0.74), (0.0046, 0.93))] + rows
    pivot = ankle + f * bend + up * step
    crease = pivot + (up + f) * 0.0034                             # leather folds here when he walks: every ring round the heel starts from this line
    for a in np.linspace(0, np.pi / 2, 6):                         # round the heel: planes that turn about the front of the ankle
        tilt = up * np.cos(a) + f * np.sin(a); r = _ring(q[((q - pivot) @ tilt < 0.004) & (y < step + 0.010)], pivot, across, tilt, th, 0.0042) if a > 0 else rows.pop(); rows.append(r - np.maximum((r - crease) @ tilt, 0)[:, None] * tilt)
    P = m.bind_world()[0][0]; low, knee = P[mx.B[side + " Foot"]], P[mx.B[side + " Calf"]]
    for h in np.concatenate([np.linspace(step, top, 6)[1:-1], [top - 0.004, top]]): rows.append(_ring(q, low + (knee - low) * ((h - low[1]) / (knee[1] - low[1])), across, f, th, 0.0045))
    R = np.stack(rows); R[5:-3] = R[5:-3] * 0.5 + (R[4:-4] + R[6:-2]) * 0.25; R[..., 1] = np.maximum(R[..., 1], 0.001); rim = R[-1]; inner = mx.unit((rim.mean(0) - rim) * [1, 0, 1])
    return np.concatenate([R, [rim + inner * 0.0035 + [0, 0.0008, 0]], [rim + inner * 0.0055 - [0, 0.016, 0]]])

def _sole(m, R, side, thick):
    """A slab of rubber round the foot of the leather R, a little narrower under the arch, the toes lifted by a hair. The leather is let down onto it all round."""
    ankle, f, across = _frame(m, side); up = np.array([0, 1.0, 0]); th = np.linspace(0, 2 * np.pi, EDGE, endpoint=False); low = R[R[..., 1] < 0.036]; mid = ankle + f * 0.06
    edge = _ring(low, mid, across, f, th, 0.0012, thick=9.0) * [1, 0, 1]; F, X = (edge - ankle) @ f, (edge - ankle) @ across; inside = -np.sign(ankle[0])
    edge = edge - across * (inside * 0.0050 * np.exp(-((F - 0.045) / 0.035) ** 2) * (np.sign(X) == inside))[:, None]; c = edge.mean(0); ang = lambda q: np.arctan2((q - c) @ across, (q - c) @ f)
    turn = lambda a, b: np.abs((a - b + np.pi) % (2 * np.pi) - np.pi); flat = (low - c) * [1, 0, 1]; far = np.linalg.norm(edge - c, axis=1); toes = (low - ankle) @ f > 0.12
    need = np.where((turn(ang(edge)[:, None], ang(low)[None]) < 1.2 * np.pi / EDGE) & toes, np.linalg.norm(flat, axis=1) + 0.0010, 0).max(1); edge = c + (edge - c) * (np.maximum(far, need) / far)[:, None]             # no toe may stick out over the rubber
    n = mx.unit(edge - c); a, far = ang(edge), np.linalg.norm(edge - c, axis=1); o = np.argsort(a); flat = (R - c) * [1, 0, 1]; r = np.linalg.norm(flat, axis=-1); wall = np.interp(ang(R), a[o], far[o], period=2 * np.pi) - 0.0030
    k = pt.smooth(0.034, 0.014, R[..., 1]) * (r > 0.45 * wall); R += flat / np.maximum(r, 1e-6)[..., None] * (np.maximum(wall - r, 0) * k)[..., None]; rise = 0.004 * pt.smooth(0.12, 0.20, (edge - ankle) @ f)[:, None] * up
    rows = [edge - n * 0.0030 + up * 0.0150, edge - n * 0.0004 + up * 0.0142, edge + up * 0.0125, edge + n * 0.0004 - up * (thick * 0.55), edge - n * 0.0012 - up * (thick - 0.0008), edge - n * 0.0045 - up * thick]; rows = [r + rise for r in rows]
    return np.stack(rows + [c + (rows[-1] - c) * k for k in (0.55, 0.02)])

def make(p, leather, accent, laces=(206, 197, 178), top=0.200, thick=0.009, rubber=(38, 35, 34), sock=None, seed=7):
    """Put boots on: `top` is the height of the collar above the ground, `thick` the rubber under the foot. sock: colour of a ribbed sock that shows above the collar."""
    m = p.m; verts = m.verts["pos"].astype(float); T = mx.tris(m, "_body").astype(int); w = mx.weights(m); legs = w[:, [mx.B[f"{s} {b}"] for s in "LR" for b in ("Calf", "Foot", "Toe0")]].sum(1) > 0.5
    tri = verts[T[legs[T].all(1)]]; share = np.random.default_rng(seed).dirichlet([1, 1, 1], (len(tri), 60)); q = np.einsum("fnk,fkj->fnj", share, tri).reshape(-1, 3); q = q[q[:, 1] < top + 0.03]
    ids = np.unique(T); feet = ids[legs[ids] & (verts[ids, 1] < top + 0.08)]; src = verts[feet].copy(); sheets = []
    for s, side in (("L", 1), ("R", -1)):
        own = q[q[:, 0] * side > 0]; x0, y0, x1, y1 = BOX[s]; R = _upper(m, own, s, top); S = _sole(m, R, s, thick)
        for rows, a, b in ((R, x0, x1 - SOLE - 0.006), (S, x1 - SOLE, x1)):
            along = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(rows, axis=0), axis=2).max(1))]); u, v = np.meshgrid(np.linspace(y0, y1, rows.shape[1] + 1), a + (b - a) * along / along[-1])
            sheet = props.surface(rows, np.stack([v, u], -1), closed=True); mid = rows.mean((0, 1)); g = sheet[0][sheet[2].reshape(-1, 3)]; outward = np.sum(np.cross(g[:, 1] - g[:, 0], g[:, 2] - g[:, 0]) * (g.mean(1) - mid)) > 0
            sheets.append(sheet if outward else (sheet[0], sheet[1], sheet[2].reshape(-1, 3)[:, ::-1].reshape(-1)))
    parts = {x[0]: mx.tris(m, x[0]) for x in m.subs}; parts[p.name + "_body"] = T[~(legs[T].all(1) & (verts[T][:, :, 1].max(1) < top - 0.012))]; p.m = m = mx.with_tris(m, parts); first = len(m.verts)
    mx.join(m, props.solid(m, sheets, p.name + "_body")); _weigh(m, np.arange(first, len(m.verts)), src, w[feet]); p.sort_islands(); p.changed(); paint(p, leather, accent, laces, rubber, top, sock, seed)

def _weigh(m, ids, src, w):
    """The boot bends where the foot inside it bends."""
    d, j = cKDTree(src).query(m.verts["pos"][ids].astype(float), k=12); k = 1 / np.maximum(d, 0.004); k /= k.sum(1, keepdims=True); mx.set_weights(m, np.einsum("nk,nkj->nj", k, w[j]), ids)


# ---------------------------------------------------------------- the picture
def paint(p, leather, accent, laces, rubber, top, sock, seed):
    """Leather, seams, laces, rubber edge and collar, drawn by place on the boot."""
    cv = p.canvas(); t = p.t["body"]; s = p.size["body"]; col = lambda c: np.array(c, np.float32) / 255; step = pt.smooth; line = lambda a, w: np.exp(-(a / w) ** 2)
    for side in "LR":
        x0, y0, x1, y1 = (int(v * s) for v in BOX[side]); box = np.s_[y0 - 6:y1 + 6, x0 - 6:x1 + 6]; q = cv.pos[box]; on = cv.on[box]; ankle, f, across = _frame(p.m, side)
        F, X, Y = (q - ankle) @ f, (q - ankle) @ across, q[..., 1]; mm = float(np.median(np.linalg.norm(q[:, 1:] - q[:, :-1], axis=2)[on[:, 1:] & on[:, :-1]])) * 1000; big, mid, fine = pt.noise3(q, 0.05, 3, seed), pt.noise3(q, 0.012, 3, seed + 1), pt.noise3(q, 0.0022, 2, seed + 2)
        rub = (np.mgrid[y0 - 6:y1 + 6, x0 - 6:x1 + 6][1] > (BOX[side][2] - SOLE - 0.003) * s).astype(np.float32); up = 1 - rub
        # Laces over a dark tongue, between two rows of eyelets.
        ridge = np.abs(X - 0.004 * np.sign(ankle[0])); zone = ((F > 0.030) & (F < 0.128) | (Y > 0.09) & (F > 0.012)) & (Y > 0.035) & (Y < top - 0.012) * (up > 0); row = np.where(Y > 0.10, Y - 0.10, -(F - 0.050)) / 0.0125; throat = step(0.0165, 0.0150, ridge) * zone
        saw = lambda k: np.abs((row + k * X * 34) % 1 - 0.5); cord = step(0.17, 0.10, 0.5 - np.maximum(saw(1), saw(-1))) * step(0.0205, 0.0195, ridge) * zone; stay = line(ridge - 0.0245, 0.0009) * zone; eyelet = line(np.hypot(((row + 0.5) % 1 - 0.5) * 0.0125, ridge - 0.0200), 0.0016) * zone
        # Panels: a rounded toe cap, a counter round the heel, a collar with a pull tab.
        toe = line(F - 0.150 + 18 * X ** 2, 0.0010) * up; curve = F + 0.010 - 0.75 * np.clip(Y - 0.040, 0, 1) ** 1.5 * 6 + 0.030 * step(0.095, 0.135, Y); heel = line(curve + 0.012 * step(0.06, 0.10, Y), 0.0011) * (Y < 0.100) * up; counter = step(0.0008, -0.0008, curve + 0.012 * step(0.06, 0.10, Y)) * step(0.100, 0.098, Y) * up
        collar = step(top - 0.0140, top - 0.0128, Y) * up; tab = step(0.0085, 0.0075, np.abs(X)) * (F < -0.02) * step(top - 0.045, top - 0.043, Y) * up; seams = np.clip(toe + heel + stay + (line(Y - top + 0.0134, 0.0009) + line(Y - 0.099, 0.0009) * (curve < 0)) * up, 0, 1)
        c = col(leather) * (1 + 0.10 * big + 0.07 * mid + 0.05 * fine)[..., None]; c = pt.mix(c, col(accent) * (1 + 0.06 * mid + 0.03 * fine)[..., None], np.clip(collar + tab + counter, 0, 1)); c = pt.mix(c, c * 0.45, throat); c = pt.mix(c, col(laces) * (0.93 + 0.07 * mid)[..., None], cord)
        welt = line(Y - 0.0085, 0.0010) * rub; c = pt.mix(c, col(rubber) * (1 + 0.12 * mid)[..., None], rub); c = c * (1 - 0.45 * seams - 0.35 * welt)[..., None]; dust = np.clip((0.40 - 0.22 * rub) * np.exp(-np.clip(Y, 0, 1) / 0.020) * (0.6 + 0.6 * big + 0.3 * mid), 0, 0.4); c = pt.mix(c, np.array([0.42, 0.36, 0.29], np.float32), dust)
        creases = np.clip(pt.noise3(np.stack([F * 3.2, X * 0.5, Y * 1.2], -1), 0.03, 2, seed + 4), -1, 1) * np.exp(-((F - 0.115) / 0.022) ** 2) * up
        h = (1.0 * cord - 0.8 * throat - 0.7 * seams - 0.8 * welt + 0.45 * eyelet + 0.35 * collar + 0.4 * counter + (0.10 * fine + 0.30 * mid) * up + 1.3 * creases + rub * 0.10 * np.sin(F * 2 * np.pi / 0.0045) * (Y > -0.006)) / mm; k = on.astype(np.float32); rough = np.clip(0.64 + 0.10 * mid - 0.04 * fine + 0.25 * np.clip(cord + rub, 0, 1) + 0.3 * dust, 0.3, 0.95)
        t["color"][box] = pt.mix(t["color"][box], np.clip(c, 0, 1).astype(np.float32), k); t["normal"][box] = pt.mix(t["normal"][box], pt.bump(h.astype(np.float32), 1.0), k); t["rough"][box] = pt.mix(t["rough"][box], rough.astype(np.float32), k); t["skin"][box] *= 1 - k
        cav = t.setdefault("cavity", np.ones((s, s), np.float32)); cav[box] *= (1 - k * np.clip(0.4 * seams + 0.35 * throat * (1 - cord), 0, 0.6)).astype(np.float32)
    if sock is not None: _sock(p, sock, top)

def _sock(p, rgb, top, tall=0.030):
    """A ribbed cotton sock that shows above the collar: painted on the shin and pushed out a little."""
    cv = p.canvas(); t = p.t["body"]; s = p.size["body"]; q = cv.pos; k = (pt.smooth(top + tall, top + tall - 0.001, q[..., 1]) * cv.on * (t["skin"] > 0.2) * (np.abs(q[..., 0]) < 0.3)).astype(np.float32)
    rib = np.sin(np.arctan2(q[..., 0] - np.where(q[..., 0] > 0, 0.113, -0.113), q[..., 2]) * 60); t["color"] = pt.mix(t["color"], np.array(rgb, np.float32) / 255 * (0.95 + 0.05 * rib)[..., None], k)
    t["normal"] = pt.mix(t["normal"], pt.bump((rib * 0.35 + 1.5 * k).astype(np.float32), 1.0), k); t["rough"] = pt.mix(t["rough"], np.full((s, s), 0.92, np.float32), k); t["skin"] *= 1 - k
    m = p.m; v = m.verts["pos"].astype(float); leg = np.zeros(len(v), bool); leg[mx.tris(m, "_body").ravel()] = True; out = pt.smooth(top + tall + 0.006, top + tall - 0.004, v[:, 1]) * (v[:, 1] > top - 0.02) * leg * (np.abs(v[:, 0]) < 0.3); m.verts["pos"] = v + mx.smooth_normals(m) * (0.0018 * out)[:, None]; p.changed()
