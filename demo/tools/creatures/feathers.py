"""Feathers: how a cell of the coat's picture is filled with them, and how long ones are set in a row along a wing or a tail."""
import cv2
import numpy as np

import bake as bk
from noise import mix, step


def vane(t, bare, tip): return np.sin(np.clip((t - bare) / .30, 0, 1) * np.pi / 2) ** .7 * np.sqrt(np.clip(1 - (1 - np.clip((1 - t) / tip, 0, 1)) ** 2, 0, 1))


def shadow(C, shaft, st, wide, W, H, over):
    """The dark line a feather throws on the ones under it, so that every single one can be seen."""
    t = np.linspace(0, 1, 24); h = vane(t, st.get("bare", .04), st.get("tip", .28)) * wide * W; q = np.stack([shaft(a) for a in t]); drop = h * st.get("rake", .75) * (1 - .8 * t ** 5); l = q + np.stack([-h * st.get("narrow", 1.0), drop], 1); g = q + np.stack([h, drop], 1); M = np.zeros((H, W), np.float32)
    cv2.fillPoly(M, [np.round(np.concatenate([l, g[::-1]]) + [0, 5 * over]).astype(np.int32)], 1.0); C *= 1 - st.get("deep", .55) * cv2.GaussianBlur(M, (0, 0), 3.2 * over)[..., None]


def draw(C, A, Z, st, r, over):
    """Fill one cell (colour, cover, height). st["feather"]: rows of (x, top, bottom, half width, lean), the ones on top last. tones: colours at root and tip; dark, bars, spot, edge: its markings; bare, tip: shape; down: how woolly it is near the root."""
    H, W = A.shape; root, tip, dark = (np.array(c, float) for c in (*st["tones"], st.get("dark", (.05, .04, .035)))); edge = np.array(st.get("edge", tip), float); n = len(st["feather"]); s = np.linspace(0, 1, 7)
    for j, (x0, y0, y1, wide, lean) in enumerate(st["feather"]):
        L = (y1 - y0) * H; m = int(L / (1.15 * over)); own = r.normal() * .10; bend = r.normal() * .02; phase = r.uniform(0, 6.28); base = .25 + .55 * j / n; cuts = [(r.uniform(.25, .95), r.choice([-1, 1]), r.uniform(.006, .016)) for _ in range(st.get("cuts", 4))]
        shaft = lambda t: (np.array([x0 + lean * t + bend * np.sin(t * 3.1), y0 + (y1 - y0) * t]).T * [W, H])  # noqa: E731
        shadow(C, shaft, st, wide, W, H, over)
        for i in r.permutation(m):
            t = (i + r.random()) / m; o = shaft(t)
            for d in (-1, 1):
                h = vane(t, st.get("bare", .04), st.get("tip", .28)) * wide * W * (st.get("narrow", 1.0) if d < 0 else 1.0) * (1 + .05 * r.normal())
                if h < 1.2: continue
                end = 1.0
                for c, side, w in cuts:
                    if side == d and abs(t - c) < w: end = .35 + .65 * abs(t - c) / w
                wool = step(st.get("down", .28), 0, t); u = s * end; px = o[0] + d * h * u + wool * r.normal() * 5 * over * u; py = o[1] + h * st.get("rake", .75) * (1 - .8 * t ** 5) * u ** 1.25 + wool * r.normal(size=7) * 3 * over; tt = np.clip((py / H - y0) / (y1 - y0), 0, 1.05)
                k = mix(root, tip, (tt ** 1.1)[:, None]); mark = np.zeros(7)
                if st.get("bars"): mark = step(.52, .80, .5 + .5 * np.sin(6.283 * st["bars"] * tt + phase * st.get("loose", 0) + .5 * np.sin(u * 3 + d))) * st.get("strong", .8) * step(.02, .2, tt)
                if st.get("spot"): mark = np.maximum(mark, np.exp(-((tt - .84) / .055) ** 2 - (u * h / (.20 * wide * W)) ** 2) * st["spot"])
                k = mix(k, dark, mark[:, None]); k = mix(k, edge, (np.maximum(step(.80, .98, u), step(.93, 1.0, tt)) * st.get("rim", .5))[:, None]) * (1 + own + .13 * r.normal() + st.get("fleck", .0) * r.normal(size=7))[:, None]; q = np.stack([np.clip(px, 2, W - 3), np.clip(py, 2, H - 3)], 1); th = max(1, int(round(st.get("thick", 1.35) * over * (1 - .3 * wool))))
                for a in range(6):
                    p, e = tuple(int(v * 8) for v in q[a]), tuple(int(v * 8) for v in q[a + 1]); cv2.line(C, p, e, np.clip(k[a], 0, 1).tolist(), th, cv2.LINE_AA, 3); cv2.line(A, p, e, 1.0, th, cv2.LINE_AA, 3); cv2.line(Z, p, e, float(base + .16 * (1 - u[a]) + .05 * r.random()), th, cv2.LINE_AA, 3)
        t = np.linspace(0, .97, 20); q = np.stack([shaft(a) for a in t]); quill = mix(np.array(st.get("quill", (.55, .47, .34)), float), dark, .35)
        for a in range(19): p, e = tuple(int(v * 8) for v in q[a]), tuple(int(v * 8) for v in q[a + 1]); th = max(1, int(round(2.6 * over * (1 - t[a] * .75) * min(1, wide * 5)))); cv2.line(C, p, e, (quill * (1.1 - .3 * t[a])).tolist(), th, cv2.LINE_AA, 3); cv2.line(A, p, e, 1.0, th, cv2.LINE_AA, 3); cv2.line(Z, p, e, float(min(base + .26, 1)), th, cv2.LINE_AA, 3)


def bunch(seed=3, wide=.128):
    """A handful of small feathers in one cell, each row over the one below it. They end at different heights and lean a little, so that the end of a strip is neither straight nor scalloped."""
    r = np.random.default_rng(seed); rows = (((.47,), .52, .985), ((.27, .68), .46, .93), ((.13, .50, .86), .36, .82), ((.31, .72), .26, .70), ((.12, .49, .87), .15, .59), ((.30, .70), .04, .46), ((.14, .50, .85), .0, .33))
    return [(x + r.normal() * .022, y0 + r.normal() * .015, y1 + r.uniform(-.055, .012), wide * r.uniform(.78, 1.16) * (.80 if x < .15 or x > .84 else 1), (x - .5) * .12 + r.normal() * .045) for xs, y0, y1 in rows for x in xs]


def fine(seed=3, wide=.074):
    """The same with many narrow feathers: for a bird that is meant to be looked at from near."""
    r = np.random.default_rng(seed); out = []
    for j, top in enumerate(np.linspace(.66, .0, 10)): n = 5 if j else 3; out += [((i + .5 + .5 * (j % 2) * (n > 3)) / n * (.86 if j else .5) + (.05 if j else .25) + r.normal() * .02, top + r.normal() * .012, top + r.uniform(.24, .34), wide * r.uniform(.8, 1.15), r.normal() * .05) for i in range(n)]
    return [(min(max(x, .08), .92), max(a, 0), min(b_, .985), w * (.8 if x < .15 or x > .85 else 1), l) for x, a, b_, w, l in out]


def row(p, way, face, long, wide, bend, cell, grid, turned=False, narrow=.55):
    """Long feathers set one by one: where they grow, which way they point, the side they show, how far their end bends away. Same answer as fur.grow. turned: the picture the other way round, for the other wing."""
    t = np.array([.0, .34, .67, 1.0]); way = bk.unit(way); face = bk.unit(face - way * (way * face).sum(1, keepdims=True)); P = p[:, None] + (way[:, None] * t[:, None] + bend[:, None] * (t * t)[:, None]) * long[:, None, None]; D = bk.unit(np.gradient(P, axis=1)); N = bk.unit(face[:, None] - D * (face[:, None] * D).sum(-1, keepdims=True)); X = np.cross(N, D); w = (wide[:, None] / 2 * np.array([narrow, 1, 1, .92]))[..., None]; v = np.stack([P - X * w, P + X * w], 2)
    cx, cy = cell % grid[0], cell // grid[0]; u0, u1 = (cx + .03) / grid[0], (cx + .97) / grid[0]; u0, u1 = (u1, u0) if turned else (u0, u1); vv = (cy[:, None] + .01 + .98 * t) / grid[1]; uv = np.stack([np.stack([np.repeat(u0[:, None], 4, 1), vv], -1), np.stack([np.repeat(u1[:, None], 4, 1), vv], -1)], 2); return v, uv, bk.unit(N[:, :, None] + np.stack([-X, X], 2) * .12)
