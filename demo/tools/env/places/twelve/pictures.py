"""Paints the pictures of the Twelve into assets/env/twelve. All of it is ours: numbers, noise and the lettering that comes with the lot's tools.

    pictures.py [canvas] [fence] [fans] ...     only these
"""

import os
import sys

import numpy as np
from PIL import Image
from scipy import ndimage

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.normpath(os.path.join(HERE, "..", ".."))]

from sizes import *
from tex import canvas as tex
from tex.canvas import blur, clamp, frame, grain, mix, noise, normals, rgb, save_color, save_normal, save_orm, specks, srgb, step, streaks, text

tex.OUT = os.path.normpath(os.path.join(HERE, *[".."] * 4, "assets", "env", "twelve"))

# the colours of the house: bone, slate, copper, and copper gone green
BONE, COPPER, GREEN = rgb(0.325, 0.306, 0.268), rgb(0.44, 0.185, 0.075), rgb(0.115, 0.275, 0.215)
EVENING = "HARD GROUND"  # what this night is called
FRIENDS = ("DUNMARROW TOOLS", "ORRAVEL WATER", "TARROWBY BOOTS", "SABLEWICK FEED & SEED")  # who pays for it: nobody one could know


def polar(size, cx, cy):
    yy, xx = np.mgrid[0 : size[0], 0 : size[1]] + 0.5
    return np.hypot(xx - cx, yy - cy), np.degrees(np.arctan2(xx - cx, cy - yy)) % 360  # clockwise from the top


def strokes(size, cx, cy, r, thick, gap=5.0, soft=1.0):
    """Our mark: a thin ring of twelve strokes. Gives one mask for eleven of them and one for the last, which has gone green."""
    d, a = polar(size, cx, cy)
    ring = clamp((thick / 2 - np.abs(d - r)) / soft + 0.5)
    k = (a % 30) - 15
    ring = ring * clamp((np.radians(15 - gap / 2 - np.abs(k)) * r) / soft + 0.5)
    last = (a // 30).astype(int) == 11
    return ring * ~last, ring * last


# ---------------------------------------------------------------- what they stand on
def threads(size, seed):
    """The weave of duck: fine threads along and across, some thicker than others."""
    rng, out = np.random.default_rng(seed), 0
    for k in ((0.5, 6), (6, 0.5)):
        g = ndimage.gaussian_filter(rng.standard_normal((size, size)).astype(np.float32), k, mode="wrap")
        out = out + g / g.std()
    return out * 0.5


def cloth(seed, px, size=2048):
    """Bone-white duck over foam after a long evening: colour, height in metres, roughness."""
    weave = threads(size, seed)
    height = 0.00008 * weave + 0.0016 * noise(size, 7, seed + 1, 3)
    col = BONE * (0.95 + 0.10 * noise(size, 5, seed + 2, 4)[..., None]) * (1 + 0.040 * weave[..., None])
    trodden = step(0.42, 0.80, noise(size, 4, seed + 3, 5, 0.55))  # a soft gray where most of the walking was
    col = col * (1 - trodden[..., None] * rgb(0.15, 0.15, 0.14))
    soles, rng = np.zeros((size, size), np.float32), np.random.default_rng(seed + 10)
    for _ in range(60):  # the balls of bare feet turning on it
        y, x, r, a0 = rng.uniform(0, size), rng.uniform(0, size), rng.uniform(0.03, 0.085) * px, rng.uniform(0, 360)
        tex.stamp(soles, y, x, r * 1.5, lambda d, dy, dx: 0.6 * np.exp(-(((d - 0.55) / 0.20) ** 2)) * (np.cos(np.arctan2(dy, dx) - np.radians(a0)) > 0.1))
    soles = blur(soles, 2.5) * step(0.30, 0.62, noise(size, 90, seed + 11, 2))
    col = mix(col, col * rgb(0.66, 0.645, 0.63), 0.42 * soles)
    faint, dark = streaks(size, 260, 110, 0.9, seed + 12, 20, 180), streaks(size, 46, 150, 1.5, seed + 13, 0, 180) * step(0.25, 0.6, noise(size, 120, seed + 14, 2))
    col = mix(col, rgb(0.22, 0.21, 0.20), 0.36 * faint + 0.66 * dark)
    for k in range(6):  # old blood, scrubbed until it was pink and the brush showed
        y, x, r, along = rng.uniform(0, size), rng.uniform(0, size), rng.uniform(0.07, 0.24) * px, int(rng.integers(2))
        spot = np.zeros((size, size), np.float32)
        tex.stamp(spot, y, x, r * 1.6, lambda d, dy, dx: np.exp(-3.2 * d * d) * (1 - d))
        brush = ndimage.gaussian_filter(rng.standard_normal((size, size)).astype(np.float32), (1.2, 26) if along else (26, 1.2), mode="wrap")
        col = mix(col, col * rgb(0.91, 0.62, 0.59), clamp(spot * 1.9 * clamp(0.72 + 0.22 * brush / brush.std())) * 0.72)
    drops = np.zeros((size, size), np.float32)
    for _ in range(3):  # and where it only dripped
        y, x, a0 = rng.uniform(0, size), rng.uniform(0, size), rng.uniform(0, 2 * np.pi)
        for _ in range(26):
            d, a = rng.exponential(0.16) * px, a0 + rng.normal(0, 0.35)
            tex.stamp(drops, y + d * np.sin(a), x + d * np.cos(a), rng.uniform(1.1, 3.4), lambda d, dy, dx: clamp(1.6 - 1.6 * d * d))
    col = mix(col, rgb(0.27, 0.120, 0.095), 0.62 * drops)
    return col, height, 0.90 - 0.10 * dark - 0.05 * soles


def taped(col, height, rough, px, strips, seed):
    """Strips of white tape over a seam: cx, cy, length, width in metres, degrees."""
    size = col.shape[0]
    yy, xx = np.mgrid[0:size, 0:size] + 0.5
    for i, (cx, cy, long, wide, turn_) in enumerate(strips):
        a = np.radians(turn_)
        u, v = ((xx / px - cx) * np.cos(a) + (yy / px - cy) * np.sin(a)), (-(xx / px - cx) * np.sin(a) + (yy / px - cy) * np.cos(a))
        d = np.minimum(long / 2 - np.abs(u) + 0.004 * (noise(size, 200, seed + i) - 0.5), wide / 2 - np.abs(v)) * px
        on, rim = clamp(d + 0.5), np.exp(-((np.maximum(-d, 0) / 3) ** 2)) * (d < 0.5)
        col = mix(col, col * 0.66, 0.7 * rim)
        col = mix(col, BONE * 1.16 * (0.88 + 0.18 * noise(size, (40, 8), seed + 20 + i)[..., None]) - 0.05 * np.exp(-(d / 5)[..., None] ** 2), 0.94 * on)
        height, rough = height + 0.0006 * on, rough * (1 - on) + 0.46 * on
    return col, height, rough


def sewn(col, height, d, along):
    """A seam where d (metres) is 0: a dark line, a row of stitches on both sides, and the small puckers the thread makes."""
    line, stitch = np.exp(-((d / 0.0030) ** 2)), np.exp(-(((np.abs(d) - 0.012) / 0.0022) ** 2)) * (np.sin(along * 2 * np.pi / 0.016) > -0.3)
    col = mix(col, col * 0.50, 0.85 * line) * (1 - 0.20 * stitch[..., None])
    return col, height - 0.0012 * np.exp(-((d / 0.006) ** 2)) - 0.0003 * stitch + 0.0006 * np.sin(along * 2 * np.pi / 0.045 + 5 * d / 0.05) * np.exp(-np.abs(d) / 0.035)


def folds(across, along, seed, count=10):
    """Soft creases that run to the post, where the cloth is pulled tight. Metres, from the middle of the cage."""
    rng, high = np.random.default_rng(seed), np.zeros(across.shape, np.float32)
    down = np.maximum(POST_R - 0.03 - along, 1e-3)
    r, a = np.hypot(across, down), np.arctan2(across, down)
    for _ in range(count):
        a0, r0, long, wide, tall, bow = rng.uniform(-0.62, 0.62), rng.uniform(0.10, 0.8), rng.uniform(1.0, 3.6), rng.uniform(0.010, 0.032), rng.uniform(0.0012, 0.0034), rng.uniform(-0.12, 0.12)
        d = (a - a0 - bow * r / 3) * r + 0.012 * np.sin(r * rng.uniform(2, 5) + rng.uniform(0, 6))
        high += tall * np.exp(-((np.where(d > 0, d / wide, d / (2.6 * wide))) ** 2)) * step(r0, r0 + 0.35, r) * (1 - step(r0 + long * 0.45, r0 + long, r))
    return high


def lit_folds(col, high):
    """A little of the light and dark of the creases belongs to the picture: so they are there from afar too."""
    soft = blur(high, 14)
    return col * (1 + clamp((high - soft) * 110, 0, 0.07) - clamp((soft - high) * 260, 0, 0.13))[..., None]


def printed(col, rough, ink, paint, seed):
    """Ink in the cloth, whole in most places, rubbed down to the threads where feet turn."""
    size = ink.shape
    fine = ndimage.gaussian_filter(np.random.default_rng(seed).standard_normal(size).astype(np.float32), 0.9, mode="wrap")
    left = clamp((0.5 + 0.22 * fine / fine.std() - (0.66 * step(0.40, 0.78, noise(size, 5, seed + 1, 4)) - 0.16)) / 0.24) * (1 - 0.55 * streaks(size[0], 380, 80, 0.8, seed + 2, 0, 180))
    on = clamp(ink) * (0.16 + 0.76 * left)
    return mix(col, paint * (0.88 + 0.24 * noise(size, 60, seed + 3)[..., None]), on), rough * (1 - on) + 0.66 * on


def saved(name, col, height, rough, px, strength=1.0):
    save_color(name, col, 88)
    save_normal(name, normals(height, 1 / px, strength), 86, half=True)
    save_orm(name, 1.0, np.broadcast_to(rough, height.shape), 0.0, 80, half=True)


INK, SEA = rgb(0.050, 0.058, 0.068), rgb(0.050, 0.120, 0.094)


def gores(name, seed, words=(None, None), strips=()):
    """Two of the twelve gores that are sewn round the middle, one upright, one upside down. Up is outward, to the post."""
    size, px = 2048, 2048 / GORE
    col, height, rough = cloth(seed, px)
    yy, xx = (np.mgrid[0:size, 0:size] + 0.5) / px
    slope, pieces = np.tan(np.radians(15)), []
    for k in (0, 1):
        x = (xx - GORE * (0.25 + 0.5 * k) + GORE / 2) % GORE - GORE / 2
        pieces.append((x, GORE_TOP - yy) if k == 0 else (-x, GORE_TOP - GORE + yy))
    mine = np.abs(pieces[0][0]) - pieces[0][1] * slope < np.abs(pieces[1][0]) - pieces[1][1] * slope
    across, along = (np.where(mine, a, b) for a, b in zip(*pieces))
    high = np.where(mine, folds(*pieces[0], seed + 40), folds(*pieces[1], seed + 41))
    col, height = lit_folds(col, high), height + high
    fence_ = FLAT - (along * np.cos(np.radians(15)) + np.abs(across) * np.sin(np.radians(15)))  # metres to the foot of the fence
    col = col * (1 - 0.20 * np.exp(-np.maximum(fence_, 0) / 0.14) * (0.5 + noise(size, 90, seed + 50, 4)))[..., None]
    for d, t in (((along * slope - np.abs(across)) * np.cos(np.radians(15)), along), (np.hypot(across, along) - MIDDLE, across)):
        col, height = sewn(col, height, d, t)
    for k, word in enumerate(words):
        if word:
            ink = text((size, size), word[0], "road", 0.170 * px, size / 4, (GORE_TOP - 4.36) * px, weight=900, spacing=0.016 * px) + text((size, size), word[1], "road", 0.062 * px, size / 4, (GORE_TOP - 4.13) * px, weight=700, spacing=0.034 * px)
            col, rough = printed(col, rough, ink if k == 0 else ink[::-1, ::-1], word[2], seed + 60 + 5 * k)
    col, height, rough = taped(col, height, rough, px, strips, seed + 30)
    saved(name, col, height, rough, px)


def canvas():
    gores("canvas", 100, strips=[(1.16 - 1.02, 2.62, 0.95, 0.060, 90 - 15), (3.10, 0.98, 0.42, 0.050, 28)])


def canvas_names():
    gores("names", 200, (("DUNMARROW", "TOOLS", INK), ("ORRAVEL", "WATER", SEA)), strips=[(2.24, 1.52, 0.70, 0.060, 75)])


def mark():
    """The round piece in the middle: the word in a ring of twelve strokes, printed once and danced on for years."""
    size, px = 2048, 512
    col, height, rough = cloth(300, px)
    yy, xx = (np.mgrid[0:size, 0:size] + 0.5) / px - 2
    high = np.zeros((size, size), np.float32)
    for k in range(3):
        a = np.radians((20, 140, 265)[k])
        x, y = xx * np.cos(a) - yy * np.sin(a), xx * np.sin(a) + yy * np.cos(a)
        high += folds(x, y + 3.9, 340 + k, 3)
    col, height = lit_folds(col, high), height + high
    d, a = polar((size, size), size / 2, size / 2)
    col, height = sewn(col, height, d / px - MIDDLE, np.radians(a) * MIDDLE)
    eleven, last = strokes((size, size), size / 2, size / 2, 1.70 * px, 0.062 * px, 4.6)
    word = text((size, size), "IRONSPIRE", "road", 0.335 * px, size / 2, size / 2 - 0.03 * px, weight=900, fit=2.94 * px)
    small = text((size, size), "THE TWELVE", "road", 0.092 * px, size / 2, size / 2 + 0.395 * px, weight=700, spacing=0.040 * px) + text((size, size), "NEON BASIN  NEVADA", "road", 0.058 * px, size / 2, size / 2 - 0.39 * px, weight=600, spacing=0.022 * px)
    for i, (ink, paint) in enumerate(((word, INK), (small, rgb(0.075, 0.084, 0.095)), (eleven, rgb(0.270, 0.105, 0.042)), (last, rgb(0.060, 0.165, 0.125)))):
        col, rough = printed(col, rough, ink, paint, 320 + 4 * i)
    col, height, rough = taped(col, height, rough, px, [(0.66, 3.05, 0.52, 0.055, -38)], 330)
    saved("mark", col, height, rough, px)


def carpet():
    """The walkway round the cage, 2 m: short dark pile, a little trodden."""
    size = 512
    h = noise(size, 120, 400, 2) + 0.5 * grain(size, 0.8, 401)
    col = rgb(0.040, 0.046, 0.055) * (0.75 + 0.5 * noise(size, 7, 402, 5)[..., None]) * (1 + 0.16 * grain(size, 0.7, 403)[..., None])
    col = mix(col, rgb(0.085, 0.088, 0.092), 0.5 * clamp(streaks(size, 26, 60, 1.0, 404, 0, 180)) + 0.5 * specks(size, 0.0004, 0.9, 405))
    save_color("carpet", col, 84)
    save_normal("carpet", normals(h * 0.0012, 2 / size), 84, half=True)


# ---------------------------------------------------------------- the cage
def fence():
    """Woven wire in slate plastic, 0.40 m square: 4.4 mm thick, diamonds of 5 cm, one wire over the next. Where there is no wire the picture has its colour all the same, so that small copies of it stay clean."""
    size, soft = 512, 4
    n = size * soft
    yy, xx = (np.mgrid[0:n, 0:n] + 0.5) / n * WIRE
    px, py, half = WIRE / 6, WIRE / 5, 0.0022
    k = 1 / np.hypot(1 / px, 1 / py)
    f, g = xx / px + yy / py, xx / px - yy / py
    a, b = (f % 1 - 0.5) * k, (g % 1 - 0.5) * k  # how far from the middle of the nearest wire of each kind
    over = (np.floor(f) + np.floor(g)) % 2 == 0
    bend = 0.0016 * np.cos(np.pi * (g % 1 - 0.5) * 2)
    on_a, on_b = np.abs(a) < half, np.abs(b) < half
    top = on_a & (~on_b | over)
    across = np.where(top, a, b) / half
    alpha = (on_a | on_b).astype(np.float32)
    nx, ny = np.where(top, 1 / px, 1 / px) * k, np.where(top, 1 / py, -1 / py) * k
    shine = np.sqrt(clamp(1 - across**2))
    light = np.where(alpha > 0, 0.55 + 0.45 * shine, 0.80)
    small = lambda q: q.reshape(size, soft, size, soft, *q.shape[2:]).mean((1, 3))
    cover = small(alpha)
    col = small((light * alpha)[..., None] * np.ones(3)) / np.maximum(cover, 1e-3)[..., None]
    col = np.where(cover[..., None] > 0.02, col, 0.80) * rgb(0.118, 0.132, 0.150) * (0.9 + 0.2 * noise(size, 20, 410, 3)[..., None])
    save_color("fence", col, alpha=cover)
    nrm = np.stack([across * nx * 0.9 * alpha, -across * ny * 0.9 * alpha, np.where(alpha > 0, np.maximum(shine, 0.25), 1)], -1)
    nrm = small(nrm)
    save_normal("fence", nrm / np.linalg.norm(nrm, axis=-1, keepdims=True), 88)


def pad():
    """The pads of two posts side by side, each once round and from its foot to its top: smooth vinyl in the green of old copper, bound with copper, two straps round it. The second one carries our ring."""
    h, w = size = (1024, 512)
    u, high = (np.arange(w)[None, :] + 0.5) / w * np.ones((h, 1)), (1 - (np.arange(h)[:, None] + 0.5) / h) * 1.86 * np.ones((1, w))
    x, parts = (u - 0.5) * 0.72, []  # metres from the line that looks at the ring
    for k in (0, 1):
        slow, fine, rng = noise(size, (10, 5), 420 + k, 4), noise(size, (200, 100), 422 + k, 2), np.random.default_rng(424 + k)
        col = rgb(0.038, 0.098, 0.080) * (0.80 + 0.40 * slow)[..., None]
        rubbed = step(0.42, 0.72, noise(size, (6, 3), 426 + k, 4)) * np.exp(-(((high - 1.15) / 0.50) ** 2)) * np.exp(-((x / 0.20) ** 2))
        col = mix(col, rgb(0.070, 0.150, 0.125), 0.60 * rubbed + 0.25 * streaks(size[0], 60, 60, 1.0, 428 + k, 50, 130)[:, :w])
        bump, rough = 0.0003 * fine + 0.0022 * noise(size, (8, 4), 430 + k, 3), 0.40 + 0.10 * fine + 0.10 * rubbed
        binding = clamp((0.024 - np.minimum(high - 0.03, 1.855 - high)) / 0.002) + clamp((0.0045 - np.abs(np.abs(x) - 0.315)) / 0.0015)
        for s in (0.44, 1.40):
            d = high - s
            bump = bump + 0.0022 * (np.sin(u * 2 * np.pi * 11 + 3 * np.sin(u * 2 * np.pi * 3 + s)) * np.exp(-np.abs(d) / 0.07)) * (np.abs(d) > 0.022)
            on, edge = clamp((0.0225 - np.abs(d)) / 0.0018), np.exp(-(((np.abs(d) - 0.017) / 0.0016) ** 2)) * (np.sin(u * w * 1.1) > -0.2)
            col = col * (1 - 0.55 * np.exp(-((np.maximum(np.abs(d) - 0.0225, 0) / 0.008) ** 2)) * (1 - on))[..., None]
            col = mix(col, rgb(0.010, 0.014, 0.015) * (0.85 + 0.3 * np.sin(u * w * 2.1) * np.sin(high * 2400))[..., None] + 0.03 * edge[..., None], on)
            buckle = clamp((0.030 - np.maximum(np.abs(x - 0.155), np.abs(d) * 0.95)) / 0.0015) * (1 - clamp((0.021 - np.maximum(np.abs(x - 0.155), np.abs(d) * 0.95)) / 0.0015))
            binding, bump = binding + buckle, bump + 0.004 * on
        binding = clamp(binding)
        col = mix(col, rgb(0.34, 0.140, 0.058) * (0.70 + 0.6 * slow)[..., None], binding)
        col = mix(col, rgb(0.070, 0.180, 0.145), (binding * step(0.56, 0.70, slow) * 0.7))
        if k:
            r, a = np.hypot(x, high - 1.02), np.degrees(np.arctan2(x, high - 1.02)) % 360
            ring = clamp((0.0062 - np.abs(r - 0.066)) / 0.0012) * clamp((np.radians(12.2 - np.abs(a % 30 - 15)) * r) / 0.0012 + 0.5)
            first = (a // 30).astype(int) == 11
            col = mix(mix(col, rgb(0.42, 0.178, 0.072), ring * ~first * 0.9), rgb(0.40, 0.385, 0.34), ring * first * 0.9)
        parts.append((col * (1 - 0.5 * np.exp(-(0.36 - np.abs(x)) / 0.006))[..., None], bump + 0.002 * binding, rough * (1 - binding) + 0.34 * binding, binding))
    col, bump, rough, metal = (np.concatenate(q, 1) for q in zip(*parts))
    save_color("pad", col, 88)
    save_normal("pad", normals(bump, 1.86 / h), 86)
    save_orm("pad", 1.0, rough, 0.6 * metal, 82, half=True)


def vinyl():
    size = 256
    h = noise(size, 60, 430, 2)
    save_color("vinyl", rgb(0.014, 0.018, 0.019) * (0.8 + 0.4 * noise(size, 8, 431, 4)[..., None]) + 0.010 * streaks(size, 20, 40, 0.8, 432, 0, 180)[..., None], 86)
    save_normal("vinyl", normals(h * 0.0008, 0.6 / size), 86)


def skirt():
    """Printed cloth round the foot of the cage, one side of it: 3.9 x 1.08 m."""
    size = (284, 1024)
    col = mix(rgb(0.018, 0.021, 0.026), rgb(0.034, 0.040, 0.048), np.linspace(1, 0, size[0])[:, None] * np.ones(size))
    a, b = strokes(size, 142, 142, 78, 9, 6)
    word = text(size, "IRONSPIRE", "road", 74, 250, 128, "lm", weight=900)
    under = text(size, "THE TWELVE", "road", 24, 254, 194, "lm", weight=700, spacing=8) + text(size, "SILVER MESA ARENA", "road", 24, 548, 194, "lm", weight=500, spacing=3)
    col = mix(mix(mix(col, COPPER * 0.55, a), GREEN * 0.9, b), rgb(0.30, 0.29, 0.265), word)
    col = mix(col, COPPER * 0.50, under)
    col = col * (0.86 + 0.28 * noise(size, (3, 24), 440, 3)[..., None]) * (1 - 0.35 * np.exp(-np.arange(size[0])[::-1, None] / 22))[..., None]
    save_color("skirt", col, 86)


# ---------------------------------------------------------------- the hall
def floor():
    """Black matting on the floor of the hall, 3 m: joints, gaffer tape, dust."""
    size = 1024
    yy, xx = np.mgrid[0:size, 0:size]
    joint = np.minimum(np.abs((xx % 341) - 170.5), 999) * 0 + np.minimum(xx % 512, 512 - xx % 512)
    line = np.exp(-((joint / 2.0) ** 2)) + np.exp(-((np.minimum(yy % 512, 512 - yy % 512) / 2.0) ** 2))
    col = rgb(0.026, 0.028, 0.032) * (0.7 + 0.6 * noise(size, 5, 450, 5)[..., None]) * (1 + 0.10 * grain(size, 0.7, 451)[..., None])
    col = mix(col, rgb(0.060, 0.060, 0.062), 0.5 * streaks(size, 120, 90, 1.1, 452, 0, 180) + 0.4 * specks(size, 0.0005, 1.1, 453))
    for x0, y0, x1, y1 in ((180, 0, 198, 1024), (600, 300, 900, 318), (602, 318, 620, 520)):
        col = mix(col, rgb(0.085, 0.088, 0.094) * (0.8 + 0.4 * noise(size, 50, 454)[..., None]), 0.8 * frame((size, size), x0, y0, x1, y1, 1))
    save_color("floor", col * (1 - 0.6 * clamp(line))[..., None], 82)
    save_orm("floor", 1.0, 0.62 + 0.25 * noise(size, 12, 455, 4), 0.0, 80, half=True)


def concrete():
    size = 512
    col = rgb(0.060, 0.064, 0.072) * (0.66 + 0.68 * noise(size, 4, 460, 6, 0.6)[..., None]) * (1 + 0.07 * grain(size, 0.8, 461)[..., None])
    save_color("concrete", mix(col, col * 0.5, specks(size, 0.0006, 1.3, 462)), 82)


def drape():
    size = (256, 256)
    save_color("drape", rgb(0.020, 0.024, 0.032) * (0.8 + 0.4 * noise(256, (4, 60), 470, 2)[..., None]) * (1 + 0.1 * grain(256, 0.6, 471)[..., None]), 84)


# ---------------------------------------------------------------- what shines by itself
def ray(size, cx, cy, count=12, turn_=0.0):
    d, a = polar(size, cx, cy)
    return 0.5 + 0.5 * np.cos(np.radians((a + turn_) * count)), d


def panels(col, size, step_):
    """The faint grid of a wall made of boards full of lamps."""
    yy, xx = np.mgrid[0 : size[0], 0 : size[1]]
    return col * (1 - 0.16 * ((xx % step_ == 0) | (yy % step_ == 0)))[..., None]


def led():
    """What the boards between the tiers show, a line for each of eight boards of 8.6 x 1.1 m: dark, with words in turn bone, copper and green. Nearly square as a whole: the phone keeps all its pictures square."""
    lines = (("IRONSPIRE", 900, rgb(0.74, 0.70, 0.62)), ("DUNMARROW TOOLS", 700, rgb(0.50, 0.49, 0.45)), (EVENING, 900, COPPER * 1.6), ("SILVER MESA ARENA", 600, rgb(0.36, 0.44, 0.52)), ("THE TWELVE", 900, GREEN * 2.0), ("ORRAVEL WATER", 700, rgb(0.34, 0.50, 0.62)), ("TARROWBY BOOTS", 700, rgb(0.52, 0.42, 0.33)), ("SABLEWICK FEED & SEED", 600, rgb(0.50, 0.49, 0.45)))
    rows = []
    for word, weight, c in lines:
        size = (128, 1024)
        col = mix(rgb(0.006, 0.009, 0.014), rgb(0.022, 0.032, 0.048), np.linspace(0, 1, 128)[:, None] * np.ones(size))
        ink = text(size, word, "road", 54, 556, 64, weight=weight, spacing=5, fit=800)
        x = int(np.nonzero(ink.max(0) > 0.2)[0].min()) - 54
        a, b = strokes(size, x, 64, 28, 7, 8)
        col = mix(mix(mix(col, c, ink), COPPER * 1.3, a), GREEN * 1.9, b) + 0.10 * c * blur(ink, 9)[..., None]
        col[4:7], col[-7:-4] = COPPER * 0.55, COPPER * 0.55
        rows.append(panels(col, size, 32))
    save_color("led", np.concatenate(rows), 88)


def title(size, cx, cy, r, big=1.0, back=True):
    """The evening's picture: the ring of twelve with rays behind it, and its name."""
    h, w = size
    k, d = ray(size, cx, cy, 12, 0)
    fall = np.exp(-d / (w * 0.30))
    col = mix(rgb(0.008, 0.012, 0.020), rgb(0.030, 0.050, 0.080), fall) * (0.75 + 0.5 * step(0.55, 0.95, k) * fall)[..., None]
    col = col + COPPER * (0.30 * np.exp(-((np.arange(h)[:, None] / h - 1.05) / 0.28) ** 2) * (0.6 + 0.4 * noise(size, (3, 9), 480, 4)))[..., None]
    a, b = strokes(size, cx, cy, r, r * 0.085, 5.5)
    glow = blur(np.pad(a + b, 40), r * 0.10)[40:-40, 40:-40]
    col = col + COPPER * (0.5 * glow)[..., None]
    return mix(mix(col, COPPER * 1.75, a), GREEN * 2.2, b)


def screen():
    """The big hanging screen, 16:9."""
    size = (576, 1024)
    col = title(size, 512, 228, 178)
    col = mix(col, rgb(0.80, 0.77, 0.70), text(size, "IRONSPIRE", "road", 62, 512, 228, weight=900, fit=330) * 1.0)
    col = mix(col, rgb(0.74, 0.71, 0.64), text(size, EVENING, "road", 74, 512, 470, weight=900, spacing=10))
    col = mix(col, COPPER * 1.5, text(size, "THE MAIN EVENT   FIVE ROUNDS", "road", 22, 512, 538, weight=600, spacing=5))
    save_color("screen", panels(col, size, 64), 88)


def wall():
    """The wall of light over the tunnel, 15 x 5 m: dark enough to stand behind two heads."""
    size = (683, 2048)
    col = title(size, 1024, 330, 262)
    col = mix(col, rgb(0.70, 0.67, 0.60), text(size, "XII", "road", 190, 1024, 330, weight=900, spacing=14))
    for x, a, b in ((450, "HARD", "IRONSPIRE"), (1598, "GROUND", "SILVER MESA ARENA")):
        col = mix(col, rgb(0.56, 0.53, 0.47), text(size, a, "road", 150, x, 318, weight=900, spacing=8, fit=600))
        col = mix(col, COPPER * 1.3, text(size, b, "road", 34, x, 440, weight=700, spacing=9))
    col = panels(col, size, 68)
    save_color("wall", np.concatenate([col[:, :1024], col[:, 1024:]]), 88)  # its halves one above the other: nearly square


def tunnel():
    """The walls of the corridor get lighter toward its end (left half, from left to right); the end itself is white (right half)."""
    size = 256
    u = np.arange(size) / size
    lit = np.interp(u, (0.0, 0.10, 0.28, 0.48, 0.5), (0.012, 0.035, 0.13, 0.55, 0.6))
    col = np.ones((size, 1, 1)) * lit[None, :, None] * rgb(0.72, 0.86, 1.0) * (0.85 + 0.3 * noise(size, (40, 6), 490, 3)[..., None])
    yy, xx = np.mgrid[0:size, 0:size] / size
    end = np.exp(-(((xx - 0.75) / 0.17) ** 2)) * np.interp(yy, (0, 0.2, 0.8, 1.0), (0.75, 1.0, 0.95, 0.55))
    col = np.where((xx >= 0.5)[..., None], rgb(0.84, 0.94, 1.0) * (0.45 + 0.55 * end[..., None]), col)
    save_color("tunnel", col, 90)


def monitor():
    """What the people at the tables look at: a clock, bars, a small picture. No words one could read."""
    size = (144, 256)
    col = np.ones((*size, 1)) * rgb(0.020, 0.032, 0.050)
    rng = np.random.default_rng(6)
    col = mix(col, rgb(0.34, 0.33, 0.30), frame(size, 8, 8, 150, 92, 2))
    col = mix(col, rgb(0.05, 0.06, 0.07), frame(size, 8, 8, 150, 40, 2))
    for x, c in ((60, rgb(0.28, 0.12, 0.07)), (98, rgb(0.08, 0.12, 0.20))):
        col = mix(col, c, frame(size, x - 7, 34, x + 7, 84, 5))
    for i in range(9):
        y, k = 12 + i * 14, rng.uniform(20, 78)
        col = mix(col, COPPER * 1.4 if i % 3 else rgb(0.55, 0.60, 0.62), frame(size, 164, y, 164 + k, y + 7, 1))
    for i in range(4):
        col = mix(col, rgb(0.22, 0.30, 0.36), frame(size, 8, 102 + i * 10, 8 + rng.uniform(60, 140), 107 + i * 10, 1))
    save_color("monitor", col, 88)


def cells(name):
    a = np.asarray(Image.open(os.path.join(WORK, name)).convert("RGBA"), np.float32) / 255
    w, h = a.shape[1] // COLS, a.shape[0] // LINES
    return np.where(a[..., :3] <= 0.04045, a[..., :3] / 12.92, ((a[..., :3] + 0.055) / 1.055) ** 2.4), a[..., 3], [(slice(i // COLS * h, (i // COLS + 1) * h), slice(i % COLS * w, (i % COLS + 1) * w)) for i in range(COLS * LINES)]


def cut_out(name, col, alpha):
    """Save people with the colours of their edge spread over what is clear: so no dark rim shows round them."""
    near = ndimage.distance_transform_edt(alpha < 0.5, return_distances=False, return_indices=True)
    save_color(name, clamp(np.where((alpha > 0.5)[..., None], col, col[near[0], near[1]])), alpha=alpha, colours=0)


def fans():
    """The people in the seats near the cage: the photographs people.py took, in the clothes of a night out: mostly dark, a few light shirts, little colour."""
    col, alpha, where = cells("fans.png")
    rng = np.random.default_rng(13)
    for cell in where:
        c, on = col[cell], alpha[cell] > 0.5
        gray = c.mean(-1, keepdims=True)
        skin = (step(0.10, 0.30, (c[..., 0] - c[..., 2]) / (gray[..., 0] + 0.02) - 0.35) * (c[..., 0] > c[..., 1] * 1.12))[..., None]
        plain, kind = gray + (c - gray) * rng.uniform(0.12, 0.42), rng.random()
        wanted = rng.uniform(0.020, 0.050) if kind < 0.72 else rng.uniform(0.060, 0.11) if kind < 0.90 else rng.uniform(0.12, 0.20)
        plain = np.minimum(plain * np.clip(wanted / max(plain[on & (skin[..., 0] < 0.5)].mean(), 1e-3), 0.1, 3), 0.40) * (1 + 0.10 * rng.uniform(-1, 1, 3))
        col[cell] = np.minimum(c * 0.85, 0.24) * skin + plain * (1 - skin)
    cut_out("fans", col, alpha)


def fans_far():
    """And those far up: shapes with an edge of light."""
    col, alpha, where = cells("fans_far.png")
    gray = col.mean(-1, keepdims=True)
    col = np.minimum((gray + (col - gray) * 0.7) * 1.5, 0.34)
    cut_out("fans_far", ndimage.gaussian_filter(col, (0.8, 0.8, 0)), alpha)  # softer: hard little lights would flicker that far away


def beam():
    """The air in the light of a thin lamp: across from side to side, along from the lamp (top) to where it is lost."""
    h, w = size = (512, 128)
    x, t = (np.arange(w)[None, :] + 0.5) / w * 2 - 1, (np.arange(h)[:, None] + 0.5) / h
    a = np.exp(-((x / 0.46) ** 2)) * clamp(1.6 * (1 - np.abs(x))) * (0.30 + 0.70 * (1 - t) ** 2.2) * step(0, 0.5, 1 - t) * clamp(t / 0.02) * (0.85 + 0.30 * noise(size, (5, 2), 500, 3))
    save_color("beam", np.ones((h, w, 3)), alpha=clamp(0.62 * a), colours=0)


def halo():
    """The glare round a lamp one looks into: a soft disc and a few short rays."""
    d, a = polar((256, 256), 128, 128)
    r = d / 128
    rays = sum(np.maximum(np.cos(np.radians((a - k) * 1)), 0) ** 900 for k in (18, 78, 138, 198, 258, 318))
    glare = 0.50 * np.exp(-((r / 0.20) ** 2)) + 0.17 * np.exp(-r / 0.26) + 0.22 * rays * np.exp(-r / 0.30)
    save_color("halo", np.ones((256, 256, 3)), alpha=clamp(glare * clamp((1 - r) / 0.35)), colours=0)


PICTURES = (canvas, canvas_names, mark, carpet, fence, pad, vinyl, skirt, floor, concrete, drape, led, screen, wall, tunnel, monitor, fans, fans_far, beam, halo)

if __name__ == "__main__":
    os.makedirs(tex.OUT, exist_ok=True)
    for f in PICTURES:
        if len(sys.argv) < 2 or f.__name__ in sys.argv[1:]:
            f()
