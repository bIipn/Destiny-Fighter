"""Tyres and rims. Built standing up: the axle runs along X and the outside faces +X."""

import kit
from kit import *

# Where things sit in the tyre picture (truck_rubber): tread on top, sidewall underneath.
TREAD, WALL = (0.02, 0.46), (0.52, 0.98)
LUG = (0.10, 0.25)  # a plain piece of tread for the raised blocks


def tyre(R, W, rim, lugs=0, n=36, repeats=6, low=False):
    """R: outer radius, W: width, rim: rim radius. lugs: raised blocks for mud tyres. low: for the rear wheels,
    with sharp edges and without the blocks down the shoulders."""
    w = W / 2
    sh = R - 0.035
    bulge = w * 1.02
    side = [
        (rim - 0.012, w * 0.80),
        (rim + 0.012, w * 0.90),
        (lerp(rim, sh, 0.35), bulge),
        (lerp(rim, sh, 0.7), bulge * 0.995),
        (sh, w * 0.965),
        (R - 0.012, w * 0.90),
    ]
    crown = [(R - 0.012, -w * 0.90), (R, -w * 0.72), (R, w * 0.72), (R - 0.012, w * 0.90)]
    back = [side[1], side[3], side[5]]
    if kit.LIGHT:
        n, side, crown, back = 46, [side[1], side[3], side[5]], [crown[0], crown[3]], [side[1], side[5]]
    outer = lathe(side[::-1], n, 60, uv=(-2, WALL[0], WALL[1]))  # -2: so that the lettering reads the right way
    inner = lathe(back[::-1], n, 60, uv=(2, WALL[0], WALL[1])).turned("x", 180)
    tread = lathe(crown, n, 60, uv=(repeats, TREAD[1], TREAD[0]))
    g = [outer, inner, tread]
    for i in range(lugs):
        for sd in (1, -1):
            a = 360 * (i + (0.25 if sd > 0 else 0.75)) / lugs
            lean = sd * (17 - 6 * (i % 2))  # the blocks point to the middle like the bones of a herring
            g.append(box(0.052 + 0.014 * (i % 2), w * 0.80, 0.026, 0 if low else 0.006).mapped_flat(*LUG).turned("z", lean).at(0, sd * w * 0.58, R).turned("y", a))
            if low:
                continue
            g.append(
                box(0.040, 0.058, 0.020, 0).mapped_flat(*LUG).turned("x", -sd * 62).at(0, sd * w * 0.965, R - 0.045 - 0.010 * (i % 2)).turned("y", a)
            )
    return join(g).turned("z", -90)


def _dished(xs, ys):
    """Push a flat rim face in and out depending on the distance from the axle."""
    return lambda p: p + np.stack([np.interp(np.hypot(p[:, 1], p[:, 2]), xs, ys), 0 * p[:, 0], 0 * p[:, 0]], -1)


def _windows(k, ri, ro, spread, r=0.012):
    """k openings around a rim, between two radii, each `spread` degrees wide."""
    out = []
    for i in range(k):
        m, d = 2 * np.pi * i / k, np.radians(spread) / 2
        c = lambda a, q: (q * np.cos(m + a), q * np.sin(m + a), r)
        out.append(rounded([c(-d * 0.62, ri), c(d * 0.62, ri), c(d, ro), c(0, ro * 1.02), c(-d, ro)], 2))
    return out


def rim(style, r, W, low=False):
    """Returns {material: shape}. Styles: steel, spoke, alloy, mesh, beadlock. low: for wheels nobody looks at."""
    w, n, edge = W / 2, 40 if kit.LIGHT else 22 if low else 30, r - 0.022
    spin = lambda profile, m, soft=50: lathe(profile[::-1], m, soft).turned("z", -90)
    inner = np.concatenate([circle(q, 10) for q in (0.055, 0.075, 0.11, 0.14)]) if low else None  # points for the dish where there are no holes
    face = lambda holes, thick, bevel: plate(circle(edge, n), thick, bevel, holes, back=False, both=False, extra=None if holes else inner).turned(
        "y", 90
    )
    bright = [spin([(r - 0.030, w * 0.42), (r - 0.011, w * 0.58), (r + 0.004, w * 0.86), (r + 0.004, w * 0.90), (r - 0.012, w * 0.90)], n)]
    dark = [lathe([(r - 0.03, -w * 0.8), (r - 0.03, w * 0.42)], n, 60).inside_out().turned("z", -90)]
    if style == "steel":
        x = w * 0.40
        holes = [] if low else [circle(0.011, 6, 0.142 * np.cos(a), 0.142 * np.sin(a)) for a in np.arange(12) * np.pi / 6]
        bright += [
            face(holes, 0.012, 0.003).bent(_dished([0, 0.055, 0.075, 0.11, edge], [0.030, 0.030, 0.008, 0.018, -0.006])).at(x),
            spin([(0, 0.052), (0.030, 0.049), (0.048, 0.024), (0.048, 0.0)], 14).at(x + 0.02),
        ]
        nuts = x + 0.026
    elif style == "spoke":
        x = w * 0.35
        bright.append(
            face(_windows(8, 0.098, edge - 0.024, 27), 0.016, 0.004).bent(_dished([0, 0.06, 0.09, edge], [0.035, 0.035, 0.020, -0.012])).at(x)
        )
        dark.append(spin([(0, 0.075), (0.036, 0.072), (0.040, 0.060), (0.040, 0)], 12).at(x + 0.02))
        nuts = x + 0.039
    elif style in ("alloy", "mesh"):
        x = w * 0.52
        bright.append(
            face(_windows(*((6, 0.088, edge - 0.016, 40) if style == "alloy" else (8, 0.088, edge - 0.016, 30))), 0.036, 0.007)
            .bent(_dished([0, 0.05, 0.12, edge], [0.0, 0.0, 0.016, 0.034]))
            .at(x)
        )
        dark.append(spin([(0, 0.030), (0.034, 0.028), (0.038, 0.018), (0.038, 0)], 12).at(x + 0.008))
        nuts = x + 0.004
    else:
        x = w * 0.30
        dark += [
            face(_windows(8, 0.085, edge - 0.03, 24), 0.022, 0.005).at(x),
            spin([(r + 0.006, w * 0.84), (r + 0.006, w * 0.94), (r - 0.022, w * 0.94), (r - 0.026, w * 0.86)], n, 30),
            spin([(0, 0.05), (0.04, 0.045), (0.045, 0)], 12).at(x + 0.008),
        ]
        bright = (
            []
            if low
            else [box(0.012, 0.013, 0.013, 0).at(w * 0.95, (r - 0.008) * np.cos(a), (r - 0.008) * np.sin(a)) for a in np.arange(16) * np.pi / 8]
        )
        nuts = x + 0.004
    if not low and style != "mesh":
        nut = spin([(0, 0.027), (0.006, 0.026), (0.0095, 0.018), (0.0095, 0)], 6, 30)
        bright += [nut.at(nuts, 0.064 * np.cos(a), 0.064 * np.sin(a)) for a in np.arange(5) * 2 * np.pi / 5]
    dark.append(spin([(0, 0.0), (0.145, 0.0), (0.150, -0.01), (0.150, -0.03)], 14, 40).at(w * 0.12))  # brake disc
    return {"truck_chrome": bright, "truck_trim": dark}


def wheel(model, s, x, z, low=False):
    """One wheel on each side of the truck."""
    low = low or kit.LIGHT
    t = tyre(s.tyre_r, s.tyre_w, s.rim_r, 0 if kit.LIGHT else s.lugs, 26 if low else 36, low=low)
    for sd in (1, -1):
        place = lambda g: (g if sd > 0 else g.turned("y", 180)).turned("x", 37 * sd + z * 50).at(sd * x, s.tyre_r - 0.008, z)
        model.add("truck_rubber", place(t))
        for m, gs in rim(s.rim, s.rim_r, s.tyre_w, low).items():
            if gs:
                model.add(m, place(join(gs)))
