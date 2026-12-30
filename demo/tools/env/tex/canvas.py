"""The painter's tools: seamless noise, scattered marks, height to normal and shade, and saving.

Pictures are arrays with row 0 at the top. Colours are linear light, 0 to 1, until they are saved.
"""

import os

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage

OUT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..", "assets", "env"))
FONTS = {
    "west": "Rye-Regular",
    "slab": "AlfaSlabOne-Regular",
    "narrow": "SairaExtraCondensed-Bold",
    "marker": "PermanentMarker-Regular",
    "script": "Yellowtail-Regular",
    "road": "Overpass",
}


def clamp(a, lo=0.0, hi=1.0):
    return np.clip(a, lo, hi)


def step(a, b, x):
    t = clamp((x - a) / (b - a))
    return t * t * (3 - 2 * t)


def mix(a, b, t):
    t = np.asarray(t)
    return a + (np.asarray(b) - a) * (t[..., None] if t.ndim == 2 and np.ndim(a) + np.ndim(b) > 0 and max(np.ndim(a), np.ndim(b)) in (1, 3) else t)


def rgb(*c):
    return np.array(c, float)


def srgb(*c):
    """A colour given the way paint programs show it (0 to 255) as linear light."""
    c = np.array(c, float) / 255
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def blur(a, r):
    """Seamless blur, r in pixels."""
    if a.ndim == 3:
        return np.stack([blur(a[..., i], r) for i in range(a.shape[2])], -1)
    return ndimage.gaussian_filter(a.astype(np.float32), r, mode="wrap")


def noise(size, cells, seed, octaves=1, gain=0.5):
    """Seamless cloudy noise from 0 to 1 (average 0.5). cells: how many blobs across, or (down, across)."""
    h, w = (size, size) if np.isscalar(size) else size
    cy, cx = (cells, cells) if np.isscalar(cells) else cells
    f = np.hypot((np.fft.fftfreq(h) * h / cy)[:, None], (np.fft.rfftfreq(w) * w / cx)[None, :]).astype(np.float32) * 1.6
    f[0, 0] = 1
    band = sum(
        gain ** (2 * k) * np.exp(-(((np.log2(f) - k) / 0.55) ** 2)) / 4.0**k for k in range(octaves)
    )  # power falls with the square of the size
    band[0, 0] = 0
    out = np.fft.irfft2(np.fft.rfft2(np.random.default_rng(seed).normal(0, 1, (h, w)).astype(np.float32)) * np.sqrt(band), (h, w))
    return clamp(0.5 + 0.19 * out / (out.std() + 1e-9)).astype(np.float32)


def grain(size, r, seed):
    """Fine speckle, r pixels wide, 0 average and about 1 strong."""
    h, w = (size, size) if np.isscalar(size) else size
    a = blur(np.random.default_rng(seed).normal(0, 1, (h, w)), r) if r > 0 else np.random.default_rng(seed).normal(0, 1, (h, w))
    return (a / (a.std() + 1e-9)).astype(np.float32)


def specks(size, amount, r, seed):
    """Sparse dots: 0 to 1. amount: share of pixels that start one."""
    h, w = (size, size) if np.isscalar(size) else size
    rng = np.random.default_rng(seed)
    a = blur((rng.random((h, w)) < amount) * rng.uniform(0.4, 1.0, (h, w)), r)
    return clamp(a * (r * r * 6.3 + 0.6))


def streaks(size, amount, length, width, seed, angle=0.0, wander=0.0):
    """Fine scratches: 0 to 1. They run across the picture turned by `angle` degrees, each off by up to `wander`."""
    h, w = (size, size) if np.isscalar(size) else size
    rng = np.random.default_rng(seed)
    out = np.zeros((h, w), np.float32)
    for _ in range(int(amount)):
        L, a = length * rng.uniform(0.3, 1.2), np.radians(angle + rng.uniform(-wander, wander))
        n = int(max(3, L * 1.3))
        t = np.linspace(0, 1, n)
        bend = rng.uniform(-0.06, 0.06) * L
        x = rng.uniform(0, w) + t * L * np.cos(a) - bend * np.sin(a) * 4 * t * (1 - t)
        y = rng.uniform(0, h) - t * L * np.sin(a) - bend * np.cos(a) * 4 * t * (1 - t)
        v = rng.uniform(0.35, 1.0) * np.minimum(1, np.minimum(t, 1 - t) * 6)
        np.maximum.at(out, (y.astype(int) % h, x.astype(int) % w), v)
    return clamp(blur(out, width) * (width * 2.6 + 0.5)) if width > 0 else out


def cells(size, count, seed):
    """Seamless cracked-mud cells: distance to the nearest edge (pixels) and the number of each cell."""
    h, w = (size, size) if np.isscalar(size) else size
    from scipy.spatial import cKDTree

    rng = np.random.default_rng(seed)
    p = rng.random((count, 2)) * [h, w]
    q = np.concatenate([p + [i * h, j * w] for i in (-1, 0, 1) for j in (-1, 0, 1)])
    yy, xx = np.mgrid[0:h, 0:w]
    d, k = cKDTree(q).query(np.stack([yy, xx], -1).reshape(-1, 2) + 0.5, 2)
    return ((d[:, 1] - d[:, 0]) / 2).reshape(h, w).astype(np.float32), (k[:, 0] % count).reshape(h, w)


def stamp(a, y, x, r, fn, how=np.maximum):
    """Combine fn(distance 0..1, dy, dx) into picture `a` around a point, r pixels wide each way. Wraps round the edges."""
    k, (h, w) = int(np.ceil(r)), a.shape
    iy, ix = int(y), int(x)
    yy, xx = np.mgrid[iy - k : iy + k + 1, ix - k : ix + k + 1]
    dy, dx = (yy + 0.5 - y) / r, (xx + 0.5 - x) / r
    d = np.hypot(dy, dx)
    v = np.where(d < 1, fn(np.minimum(d, 1), dy, dx), 0)
    q = np.ix_((yy[:, 0]) % h, (xx[0]) % w)
    a[q] = how(a[q], v)


# ---------------------------------------------------------------- lettering and flat shapes
def text(size, words, font, px, x, y, anchor="mm", wide=1.0, turn=0.0, weight=None, spacing=0.0, fit=None):
    """Words as a mask, 0 to 1, on a picture of size (height, width). px: letter height; wide: stretch; spacing: extra gap in px; fit: greatest width."""
    h, w = size
    f = ImageFont.truetype(os.path.join(os.path.dirname(__file__), "..", "fonts", FONTS[font] + ".ttf"), int(round(px * 4 / 3)))
    if weight is not None:
        f.set_variation_by_axes([weight])
    parts = list(words) if spacing else [words]
    widths = [f.getlength(p) + spacing for p in parts]
    pad = int(px)
    im = Image.new("L", (int(sum(widths)) + 2 * pad, int(px * 2.6)), 0)
    d, cx = ImageDraw.Draw(im), pad
    for p, k in zip(parts, widths):
        d.text((cx, px * 1.3), p, 255, f, anchor="lm")
        cx += k
    if wide != 1.0:
        im = im.resize((max(1, int(im.width * wide)), im.height), Image.LANCZOS)
    box = im.getbbox() or (0, 0, 1, 1)
    im = im.crop(box)
    if fit and im.width > fit:
        im = im.resize((int(fit), max(1, round(im.height * fit / im.width))), Image.LANCZOS)
    if turn:
        im = im.rotate(turn, Image.BICUBIC, expand=True)
    out = Image.new("L", (w, h), 0)
    ax = {"l": 0, "m": im.width / 2, "r": im.width}[anchor[0]]
    ay = {"t": 0, "m": im.height / 2, "b": im.height}[anchor[1]]
    out.paste(im, (int(round(x - ax)), int(round(y - ay))))
    return np.asarray(out, np.float32) / 255


def shape(size, points, soft=4):
    """A filled polygon as a mask with clean edges."""
    h, w = size
    im = Image.new("L", (w * soft, h * soft), 0)
    ImageDraw.Draw(im).polygon([(x * soft, y * soft) for x, y in points], fill=255)
    return np.asarray(im.resize((w, h), Image.BOX), np.float32) / 255


def frame(size, x0, y0, x1, y1, r=0.0, line=0.0):
    """A rectangle with round corners as a mask; with `line`, only its outline."""
    h, w = size
    yy, xx = np.mgrid[0:h, 0:w] + 0.5
    cx, cy, hx, hy = (x0 + x1) / 2, (y0 + y1) / 2, (x1 - x0) / 2 - r, (y1 - y0) / 2 - r
    dx, dy = np.abs(xx - cx) - hx, np.abs(yy - cy) - hy
    d = np.hypot(np.maximum(dx, 0), np.maximum(dy, 0)) + np.minimum(np.maximum(dx, dy), 0) - r
    return clamp(0.5 - d) if not line else clamp(0.5 - np.abs(d + line / 2) + line / 2)


# ---------------------------------------------------------------- from height to light
def normals(height, unit, strength=1.0, steepest=3.0):
    """Normal map from a height picture. height and unit (one pixel) in the same measure. Green points up the picture."""
    gx = (np.roll(height, -1, 1) - np.roll(height, 1, 1)) / (2 * unit) * strength
    gy = (np.roll(height, -1, 0) - np.roll(height, 1, 0)) / (2 * unit) * strength
    k = np.sqrt(gx * gx + gy * gy)
    k = np.where(k > 1e-6, steepest * np.tanh(k / steepest) / np.maximum(k, 1e-6), 1)
    n = np.stack([-gx * k, gy * k, np.ones_like(gx)], -1)
    return n / np.linalg.norm(n, axis=-1, keepdims=True)


def shade(height, unit, reach=(1, 2, 4, 8, 16, 32), ways=12):
    """How much open sky each spot sees, 0 to 1, from the horizon in every direction."""
    total = np.zeros_like(height)
    for i in range(ways):
        a = 2 * np.pi * i / ways
        best = np.zeros_like(height)
        for r in reach:
            dx, dy = int(round(r * np.cos(a))), int(round(r * np.sin(a)))
            if dx or dy:
                rise = np.roll(height, (dy, dx), (0, 1)) - height
                np.maximum(best, rise / (unit * np.hypot(dx, dy)), out=best)
        total += best / np.sqrt(1 + best * best)
    return 1 - total / ways


# ---------------------------------------------------------------- saving
def _put(image, name, **options):
    path = os.path.join(OUT, name)
    image.save(path + ".tmp", **options)
    os.replace(path + ".tmp", path)
    print("%-26s %4d x %-4d %5.0f KB" % (name, *image.size, os.path.getsize(path) / 1024))


def _bytes(a):
    return (clamp(a) * 255 + np.random.default_rng(1).random(a.shape)).clip(0, 255).astype(np.uint8)


def save_color(name, a, quality=88, alpha=None, colours=0):
    """A JPEG, or with alpha a PNG. colours: keep only so many of them (at most 256), which makes a PNG less than half as big."""
    a = clamp(np.broadcast_to(a, a.shape[:2] + (3,)) if a.ndim == 3 else np.repeat(a[..., None], 3, -1))
    s = np.where(a <= 0.0031308, a * 12.92, 1.055 * a ** (1 / 2.4) - 0.055)
    if alpha is None:
        _put(Image.fromarray(_bytes(s)), name + ".jpg", format="JPEG", quality=quality, optimize=True, subsampling=1)
    else:
        im = Image.fromarray(np.concatenate([_bytes(s), (clamp(alpha) * 255).astype(np.uint8)[..., None]], -1))
        _put(im.quantize(colours, method=Image.Quantize.FASTOCTREE) if colours else im, name + ".png", format="PNG", optimize=True)


def halved(a):
    """Half as wide and high: enough for roughness and for gentle bumps, and a quarter of the memory on the console."""
    h, w = a.shape[:2]
    return a.reshape(h // 2, 2, w // 2, 2, -1).mean((1, 3)).reshape(h // 2, w // 2, *a.shape[2:])


def save_normal(name, n, quality=92, half=False):
    if half:
        n = halved(n)
        n = n / np.linalg.norm(n, axis=-1, keepdims=True)
    _put(
        Image.fromarray(((n * 0.5 + 0.5) * 255 + 0.5).clip(0, 255).astype(np.uint8)),
        name + "_n.jpg",
        format="JPEG",
        quality=quality,
        optimize=True,
        subsampling=0,
    )


def save_orm(name, occlusion, rough, metal=0.0, quality=88, half=False):
    shape = np.broadcast_shapes(np.shape(occlusion), np.shape(rough), np.shape(metal))
    a = np.stack([np.broadcast_to(x, shape) for x in (occlusion, rough, metal)], -1)
    _put(
        Image.fromarray(_bytes(halved(a) if half else a)),
        name + "_orm.jpg",
        format="JPEG",
        quality=quality,
        optimize=True,
        subsampling=0,
    )
