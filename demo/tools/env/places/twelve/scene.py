"""Writes assets/env/twelve/scene.txt: what stands where, who stands where, and the light of the night."""

import os

import numpy as np

from sizes import *

OUT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), *[".."] * 4, "assets", "env", "twelve"))
out, seats = [], []
SIDE_AT = [30 * k for k in range(SIDES)]  # the middle of every side


def n(x):
    return ("%.3f" % x).rstrip("0").rstrip(".").replace("-0", "-0") if isinstance(x, (float, np.floating)) else str(x)


def line(*words, **options):
    out.append(" ".join([n(w) for w in words] + ["%s=%s" % (k, n(v)) for k, v in options.items()]))


def title(words):
    out.extend(["", "# " + words])


def put(name, azimuth=0.0, r=0.0, y=0.0, yaw=None, **options):
    """Something r metres out in this direction; it looks outward unless told otherwise."""
    x, z = spot(azimuth, r)
    line("put", name, float(x), float(y), float(z), float(azimuth if yaw is None else yaw), **options)


def seat(azimuth, r, y=0.0, turn=0.0, kind="stand", **options):
    x, z = spot(azimuth, r)
    seats.append((kind, float(x), float(y), float(z)))
    line("seat", kind, float(x), float(y), float(z), float(facing((x, z)) + turn), **options)


def light(azimuth, r, y, to, colour, power, width, **options):
    """A lamp out there that shines at a place (x, y, z). width below 0: a round beam, its edge at the tangent of that angle."""
    x, z = spot(azimuth, r)
    line("light", float(x), float(y), float(z), *map(float, to), *map(float, colour), float(power), float(width), **options)


def glow(azimuth, r, y, colour, radius):
    x, z = spot(azimuth, r)
    line("glow", float(x), float(y), float(z), *map(float, colour), float(radius))


def models():
    title("Models")
    for f in sorted(os.listdir(OUT)):
        if f.endswith(".dfm"):
            line("mesh", f[:-4], f)


# ---------------------------------------------------------------- what stands where
def cage():
    title("The cage")
    put("canvas")
    put("platform")
    for a in SIDE_AT:
        put("fence", a, FLAT)
        put("rail", a, FLAT)
    for a in POSTS:
        put("post_mark" if a in (15, 75, 135, 195, 255, 315) else "post", a, POST_R)
    for a in GATES:
        put("gate", a, FLAT - 0.01)
        put("steps", a, APRON * np.cos(np.pi / 12) + 0.01)


def hall():
    title("The hall: floor, way in, tables, seats")
    put("hall")
    put("stand_rows")
    put("led")
    put("shell")
    for a in SIDE_AT:
        put("stand_lower", a, 0, yaw=a)
    for k in range(24):
        put("stand_upper", 15 * k + 7.5, 0)
    put("stage", 90, STAGE_R, yaw=-90)
    put("tunnel", 90, STAGE_R + 0.3, HALL, yaw=-90)
    put("screen", SCREEN["az"], SCREEN["r"], SCREEN["y"], yaw=SCREEN["az"] + 180)
    for a in (244, 257, 283, 296):  # officials, close to the cage
        put("table", a, TABLES[0] + 0.35, HALL, yaw=a + 180)
    for a in (238, 250, 262, 278, 290, 302, 20, 340, 160, 200):  # the press behind them
        put("table", a, TABLES[1], HALL, yaw=a + 180)
    for a in np.arange(0, 360, 11.25):  # what keeps the seats away from the cage, with a gap for the way in
        if abs((a - 90 + 180) % 360 - 180) > 12:
            put("barrier", a, 11.30, HALL)
    for r in np.arange(12.4, 22.5, 2.02):
        for z in (-1, 1):
            a = np.degrees(np.arctan2(r, z * (WALK + 0.1)))
            put("barrier", a, np.hypot(r, WALK + 0.1), HALL, yaw=90 - 90)


def bowl():
    title("The thousands: blue light on one half of the hall, copper on the other, half as much every ten metres")

    def wash(a, level):
        c = lerp3((0.55, 0.85, 1.60), (1.60, 0.90, 0.50), 0.5 + 0.5 * np.cos(np.radians(a - 45)))
        return "%.3g,%.3g,%.3g" % tuple(np.array(c) * level)

    for q in range(4):
        put("fans_rows_%d" % q, 0, 0, tint=wash(90 + 90 * q, 0.32))
    for k, a in enumerate(SIDE_AT):
        put("fans_lower_%d" % (1 if a == 90 else (0, 2)[k % 2]), a, 0, yaw=a, tint=wash(a, 0.20))
    for k in range(24):
        a = 15 * k + 7.5
        put("fans_upper_%d" % (k % 3), a, 0, tint=wash(a, 0.20))


def lerp3(a, b, t):
    return np.array(a) + (np.array(b) - np.array(a)) * t


def above():
    title("Above: the truss with its lamps, and thin beams from it out over the seats")
    put("truss")
    for a in np.arange(0, 360, 15):
        put("lamp", a, flat_radius(a, TRUSS_R) - 0.30, TRUSS_Y - 0.55, yaw=a + 180)
    for k, a in enumerate(np.arange(10, 360, 22.5)):
        put("beam_%d" % (12, 44, 27, 12, 27)[k % 5], a, TRUSS_R + 0.45, TRUSS_Y + 0.15, yaw=a + (k % 3 - 1) * 9)
    for name, deg, s in (("beam_12", 5, 11), ("beam_27", 7, 14), ("beam_44", 6, 9)):
        line("move", name, "sway", deg, s)
    title("Telephones held up")
    for v, s in enumerate((3.7, 5.3, 8.9)):
        put("phones_%d" % v)
        line("move", "phones_%d" % v, "blink", s)


# ---------------------------------------------------------------- the light
WARM, WHITE, COOL = (1.0, 0.90, 0.78), (1.0, 0.965, 0.92), (0.88, 0.94, 1.0)


def lights():
    """Television light, all of it at the men: one strong warm side behind the first camera, a cooler and weaker one across from it that draws their edge, little from the other sides."""
    title("The night of the fight")
    line("hour", "night", top="0.0025,0.0035,0.006", horizon="0.012,0.014,0.019", glowcolor="0.40,0.60,1.0", glowdir="1,0.25,0", ground="0.17,0.16,0.14", moon=0, stars=0, clouds=0, lamps=1, glows=1, haze=0.6, beams=0.03)
    for a, colour, power, width in ((236, WARM, 200, -0.60), (58, COOL, 130, -0.60), (128, COOL, 62, -0.62), (312, WHITE, 46, -0.62), (4, WHITE, 30, -0.62), (182, WHITE, 30, -0.62)):
        light(a, flat_radius(a, TRUSS_R) - 0.45, TRUSS_Y - 0.45, (0, 0.5, 0), colour, power, width)
    light(40, 0.4, 8.6, (0, 0, 0), WHITE, 52, -0.66)  # straight above the ring: short shadows under the feet, and the middle of the canvas brighter than its edge
    glow(90, STAGE_R - 1.5, 0.4, (1.9, 2.2, 2.7), 11)
    for a in (244, 257, 283, 296):
        glow(a, TABLES[0] + 0.1, -0.05, (0.34, 0.30, 0.24), 2.2)
    for a, k in ((49, 1.0), (229, 1.15), (7, 0.7), (187, 0.7), (127, 0.8), (157, 0.6), (303, 0.8), (338, 0.6)):  # what the white canvas throws at those who stand close to it
        glow(a, FLAT + 0.15, 1.15, tuple(k * c for c in (0.80, 0.76, 0.69)), 2.9)


# ---------------------------------------------------------------- who stands there
BLACK, TEAM_A, TEAM_B = "0.10,0.105,0.12", "0.16,0.42,0.34", "0.62,0.28,0.15"


def people():
    title("On the walkway: two corner teams with their things, officials in black, two cameras. They are at work and stay calm")
    edge = lambda a: float(flat_radius(a, POST_R))
    for middle, colour, who in ((49, TEAM_A, (1, 7, 6)), (229, TEAM_B, (14, 5, 8))):
        for d, w, turn in zip((-5.5, 0, 5.5), who, (8, 0, -9)):
            seat(middle + d, edge(middle + d) + 0.50, 0, turn, calm=1, who="crowd%02d" % w, tint=colour)
        put("corner", middle + 11.5, edge(middle + 11.5) + 0.55, 0)
    for a, w, turn in ((124, 8, 6), (130, 12, -4), (303, 1, 5), (157, 5, 0), (338, 9, 0)):
        seat(a, edge(a) + 0.50, 0, turn, calm=1, who="crowd%02d" % w, tint=BLACK)
    for a, w in ((7, 2), (187, 6)):
        put("camera", a, edge(a) + 0.42, 0)
        seat(a, edge(a) + 1.06, 0, 0, calm=1, who="crowd%02d" % w, tint=BLACK)
    title("On the floor of the hall, between the tables and the barrier")
    for a, turn in ((28, 5), (66, -5), (83, 10), (99, -8), (118, 6), (147, 0), (171, 8), (212, 0), (270, 6), (309, -5), (326, 9), (351, 0), (188, 0)):
        seat(a, 9.3 if a != 270 else 9.7, HALL, turn)


if __name__ == "__main__":
    out.append("# The Twelve: the cage in the Silver Mesa Arena on the night of a championship. Written by tools/env/places/twelve/scene.py: change that, not this.")
    out.append("# +X is the way in with its tunnel, -X the officials and the hanging screen. Metres, yaw in degrees; the canvas is y = 0, the floor of the hall lies 1.20 m lower.")
    line("title", '"THE TWELVE"', '"Silver Mesa Arena, Neon Basin, Nevada"')
    line("under", "carpet", dust=0.04, gravel=0, wet=0)
    line("people", *["crowd%02d" % k for k in (1, 2, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14)])
    lights()
    models()
    cage()
    hall()
    bowl()
    above()
    people()
    title("What one hears: the hall, and now and then a wave of noise, a whistle or a horn far up")
    line("sounds", bed="twelve_hall", far="twelve_swell", every=38)
    line("sounds", far="twelve_whistle,twelve_horn", every=27)
    title("The picture of this place")
    line("view", -5.0, 1.45, -2.9, 4.0, 1.95, 1.5, 56)
    path = os.path.join(OUT, "scene.txt")
    with open(path + ".tmp", "w") as f:
        f.write("\n".join(out) + "\n")
    os.replace(path + ".tmp", path)
    near = min(np.hypot(a[1] - b[1], a[3] - b[3]) for i, a in enumerate(seats) for b in seats[:i])
    print("scene.txt: %d lines, %d places for people, the closest two %.2f m apart" % (len(out), len(seats), near))
