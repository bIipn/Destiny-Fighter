"""Writes assets/env/zalbari/scene.txt: what stands where, the light of the three hours, who watches from where."""

import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from ground import ABOVE, BELOW, LOW, GORGE, HALL, UP  # noqa: E402

OUT = os.path.normpath(os.path.join(HERE, "..", "..", "..", "..", "assets", "env", "zalbari"))

# what stands where: name, x, y, z, yaw, more words. Most models are built in place.
PUTS = [(n, 0, 0, 0, 0) for n in "floor mats tape ring carpets knee_wall hall lane village slopes".split()]
PUTS += [(n, 0, 0, 0, 0, "hours=ns") for n in "hall_room village_lit bulbs_lit".split()]
PUTS += [("far_" + h, 0, 0, 0, 0, "hours=" + h[0]) for h in ("night", "sunset", "day")]
PUTS += [
    ("lamp_glass", -6.25, -0.04, 7.55, 60, "hours=ns"),
    ("walnut", -6.4, -1.2, 15.6, 0),
    ("far_windows", 0, 0, 0, 0, "hours=n"),
]
POPLARS = [(1.9, 31.0, 1.0), (0.3, 33.6, 0.9), (19.5, 27.5, 1.05), (17.6, 30.5, 0.92), (21, 52, 1.0), (23.4, 54.5, 0.9), (9.0, 47, 1.05), (38, 42, 1.0), (40.5, 44.5, 0.9), (57, -24, 1.0)]
PUTS += [("poplar", x, float(LOW.ground(x, z)) - 0.1, z, i * 73 % 360, "scale=%.2f" % k) for i, (x, z, k) in enumerate(POPLARS)]
TREES = [  # apricot trees: side, x, z, scale
    (LOW, 9.0, -6.6, 1.45), (LOW, 12.2, -8.4, 1.3), (LOW, 9.3, 6.4, 1.5), (LOW, 8.9, 10.8, 1.4),  # these four look over the wall (LOW, 15.0, -4.2, 1.05), (LOW, 14.6, 9.6, 1.05), (LOW, 18.0, 4.6, 1.1),
    (LOW, 20.5, -7.5, 1.0), (LOW, 23.0, 11.0, 1.1), (LOW, 15.5, 15.5, 1.1), (LOW, 12.4, 19.5, 1.0), (LOW, 19.5, 21.5, 1.1), (LOW, 27.0, 2.0, 1.1),
    (LOW, 10.6, -11.2, 1.5), (LOW, 13.6, -11.9, 1.35), (LOW, 17.2, -11.4, 1.45), (LOW, 15.6, -15.8, 1.2), (LOW, 22.5, -13.5, 1.3), (LOW, 26.5, -9.5, 1.2), (LOW, 24.5, -18.5, 1.25), (LOW, 31.0, -14.5, 1.2), (LOW, 34.0, -6.0, 1.15), (LOW, 29.0, -24.0, 1.2),  # below the edge of the village
    (LOW, 46, -7, 1.2), (LOW, 50, -3, 1.1), (LOW, 47, 6, 1.2), (LOW, 55, 10, 1.1), (LOW, 61, -13, 1.2), (LOW, 64, 3, 1.1), (LOW, 72, 14, 1.2), (LOW, 78, -6, 1.2), (LOW, 52, 24, 1.1), (LOW, 60, 33, 1.2), (LOW, 44, 38, 1.1),  # the orchards on the shoulder
    (ABOVE, 13.2, -18.3, 1.05), (ABOVE, 17.6, -17.6, 0.95), (ABOVE, 21.5, -21.0, 1.1), (ABOVE, 16.0, -27.5, 1.0), (ABOVE, 25.5, -25.5, 0.95), (ABOVE, 20.5, -36.5, 1.05), (ABOVE, 30.5, -29.0, 1.0), (ABOVE, 27.5, -41.0, 1.1),
    (ABOVE, 3.4, -28.6, 0.9), (ABOVE, 9.3, -31.0, 1.0), (ABOVE, -11.8, -24.5, 1.05), (ABOVE, -17.5, -21.0, 1.1), (ABOVE, -1.4, -43.0, 1.0), (ABOVE, 15.5, -45.0, 1.05), (ABOVE, 36.0, -37.0, 1.0),
]
PUTS += [("apricot_a" if i % 2 else "apricot_b", x, float(side.ground(x, z)) - 0.05, z, i * 77 % 360, "scale=%.2f" % k) for i, (side, x, z, k) in enumerate(TREES)]
HAY = [(19.4, -24.0), (22.4, -23.4), (26.0, -30.5), (32.5, -33.5), (38.0, -42.5), (34.5, -41.0), (-15.0, -38.0), (12.5, -57.0)]
PUTS += [("haystack", x, float(ABOVE.ground(x, z)) - 0.05, z, i * 50, "scale=%.2f" % (0.9 + 0.08 * (i % 4))) for i, (x, z) in enumerate(HAY)]
SHEEP = [(BELOW, 30.0, 57.0), (BELOW, 32.5, 59.3), (BELOW, 29.2, 59.6), (BELOW, 33.6, 56.6), (BELOW, 31.4, 60.4), (ABOVE, 27.6, -27.0), (ABOVE, 29.3, -26.6), (ABOVE, 28.4, -28.4), (ABOVE, 31.8, -31.6), (ABOVE, 24.1, -29.0), (ABOVE, 33.9, -36.3), (ABOVE, 23.0, -27.6)]
PUTS += [("sheep_a" if i % 3 else "sheep_b", x, float(side.ground(x, z)), z, i * 133 % 360) for i, (side, x, z) in enumerate(SHEEP)]
GRASS = [(6.2, 8.7), (-7.9, 8.75), (1.9, 9.25), (-2.3, 9.6), (6.25, -9.2), (-7.95, -9.3), (7.25, 5.0), (7.2, 6.6), (2.2, -9.35), (4.2, -9.35), (-6.9, 9.4), (0.2, 9.5)]
PUTS += [("grass", x, -0.05, z, i * 67 % 360, "scale=%.2f" % (0.8 + 0.1 * (i * 3 % 5))) for i, (x, z) in enumerate(GRASS)]



def foot(side, x, k):
    """The z at which the wall between terrace k and k + 1 above the yard stands at this x."""
    z = -np.linspace(12.3, 60, 1200)
    return float(z[np.argmax((side.f(np.full(len(z), float(x)), z) - side.first) / side.step > k + 0.5)])


BUSHES = [(x, foot(ABOVE, x, 0) + 0.45, 0) for x in (10.6, 12.3, 13.2, 15.7, 18.1, 19.0, 22.6, 26.3)] + [(x, foot(ABOVE, x, 0) - 0.55, 1) for x in (11.5, 14.7, 17.0, 20.4, 24.0)] + [(x, foot(ABOVE, x, 1) + 0.5, 1) for x in (12.6, 16.2, 21.3, 25.2)]
PUTS += [("bush", x, float(ABOVE.first + ABOVE.step * k) - 0.05, z, i * 97 % 360, "scale=%.2f" % (0.75 + 0.14 * (i * 5 % 7))) for i, (x, z, k) in enumerate(BUSHES)]
PUTS += [("bush", x, -0.55, z, i * 61 % 360, "scale=%.2f" % k) for i, (x, z, k) in enumerate(((7.6, 9.9, 1.0), (-2.2, 11.6, 0.8), (7.9, 13.6, 1.2), (-1.0, 14.2, 1.0), (8.1, -10.4, 1.1)))]

rng = np.random.default_rng(12)
for i in range(44):  # and wherever nobody mows
    a, r = np.radians(rng.uniform(-58, 78)), rng.uniform(3, 46)
    x, z = GORGE + 1.2 + r * np.cos(a), r * np.sin(a) * 1.1 - 2.0
    PUTS.append(("bush", x, float(LOW.ground(x, z)) - 0.1, z, i * 83 % 360, "scale=%.2f" % rng.uniform(0.7, 1.7)))

for k in range(26):  # orchards on the shoulder far below: seen from sixty metres a thorn bush three times its size is a tree
    a, r = np.radians(rng.uniform(-60, 74)), rng.uniform(34, 112)
    for i in range(4):  # in rows along the slope
        x, z = GORGE + 1.0 + r * np.cos(a) - (i - 1.5) * 6.4 * np.sin(a) + rng.normal(0, 0.9), r * np.sin(a) * 1.25 + (i - 1.5) * 6.4 * np.cos(a) + rng.normal(0, 0.9)
        if x > 24:
            PUTS.append(("bush", x, float(LOW.ground(x, z)) - 0.3, z, rng.integers(360), "scale=%.2f" % rng.uniform(2.3, 3.6)))

for i in range(22):  # bushes on the bank under the first terrace
    x, z = rng.uniform(8.6, 30), rng.uniform(-11.6, -5.5)
    PUTS.append(("bush", x, float(LOW.ground(x, z)) - 0.1, z, i * 131 % 360, "scale=%.2f" % rng.uniform(0.7, 1.7)))
for i in range(34):  # young trees on the slope right under the wall
    a, r = np.radians(rng.uniform(-52, -4)), rng.uniform(15, 36)
    x, z = GORGE + 1.0 + r * np.cos(a), r * np.sin(a) * 1.15
    PUTS.append(("bush", x, float(LOW.ground(x, z)) - 0.2, z, i * 67 % 360, "scale=%.2f" % rng.uniform(1.5, 2.7)))

# The hours. The suns and the sky are those of far/vista.cpp: the painted view and the yard must agree.
HOURS = """
hour night top=0.0050,0.0076,0.0165 horizon=0.0180,0.0235,0.0370 ground=0.20,0.20,0.20 moondir=-0.46,0.50,0.62 moon=3.4 stars=3 clouds=0.10 fill=2.0 lamps=1 glows=1 haze=0.05 beams=0.35 exposure=1.25
hour sunset top=0.085,0.17,0.42 horizon=0.92,0.60,0.40 ground=0.34,0.29,0.22 sun=0.27,0.165,0.94 suncolor=1.0,0.476,0.176 sunpower=4.1 fill=0.80 lamps=0.05 glows=0.45 clouds=0.22 haze=0.05 exposure=1.08
hour day top=0.11,0.26,0.62 horizon=0.60,0.74,0.92 ground=0.95,0.84,0.68 sun=0.30,0.66,-0.69 suncolor=1.0,0.935,0.82 sunpower=3.2 fill=1.30 lamps=0.0 glows=0.0 clouds=0.30 haze=0.05 exposure=1.22
"""
PHONE = {"hall": 24000, "village": 31400, "slopes": 27400}  # triangles the phone keeps, where its own choice is not good
VIEW = (-5.0, 2.35, 3.4, 6.0, 2.25, -2.75, 48)  # the postcard: mats, wall, the edge of the village, the gorge and the white peaks

SOUNDS = """
sounds hours=n bed=zalbari_night far=zalbari_dog every=45
sounds hours=sd bed=zalbari_day far=zalbari_bird,zalbari_dog every=30
sounds hours=sd far=zalbari_bells every=32 at=31,-16,58
sounds hours=sd far=zalbari_hammer every=50 at=14,4,-30
source zalbari_brook -5.3 0.9 9.6 gain=0.7
source zalbari_tarp -10 4.5 -1.2 every=32
source zalbari_men -8.1 0.9 5.2 every=42 hours=sd
"""

# lamps: from, toward, colour, power, width, more words
LIGHTS = [
    ((-5.95, 4.21, 7.27), (0.2, 1.05, -0.2), (1.0, 0.86, 0.66), 230, 1.35, "gap=0 spread=1.15 flicker=0.004 hours=ns"),  # the work lamp: the strong one
    ((-0.3, 5.0, -10.9), (0.4, 1.0, 0.0), (1.0, 0.66, 0.34), 95, 1.3, "spread=1.3 flicker=0.01 hours=n"),  # from the gallery of house A: the other side of the men
    ((17.5, 13.2, -3.0), (0.0, 1.1, 0.2), (0.54, 0.68, 1.0), 500, 1.6, "spread=1.0 flicker=0 shadow=0 hours=n"),  # the cold night over the gorge; so high that no picture shows where it comes from
    ((-7.6, 2.75, -8.9), (-3.6, 0.0, -6.6), (1.0, 0.72, 0.40), 9, 1.3, "spread=2 flicker=0.01 shadow=0 hours=ns"),  # the bulbs along the hall
    ((-7.6, 2.75, -2.0), (-3.2, 0.2, -1.6), (1.0, 0.72, 0.40), 9, 1.3, "spread=2 flicker=0.01 shadow=0 hours=ns"),
    ((-7.6, 2.75, 4.4), (-3.2, 0.2, 3.6), (1.0, 0.72, 0.40), 9, 1.3, "spread=2 flicker=0.01 shadow=0 hours=ns"),
    ((-8.0, 1.9, 1.65), (-2.0, 0.0, 1.8), (1.0, 0.78, 0.48), 12, 1.0, "spread=1.4 flicker=0.01 hours=ns"),  # out of the open door
    ((-2.0, 6.2, -8.2), (-2.0, 3.6, -12.0), (1.0, 0.70, 0.38), 14, 1.5, "spread=2 flicker=0.01 shadow=0 hours=n"),  # on the gallery itself and its carpets
    ((6.2, 5.0, -8.6), (6.2, 2.4, -13.0), (1.0, 0.76, 0.50), 11, 1.5, "spread=2 flicker=0.01 shadow=0 hours=n"),  # house B
    ((3.0, 4.5, 9.5), (11.5, 0.5, 21.0), (1.0, 0.72, 0.42), 30, 1.4, "spread=1.6 flicker=0.01 shadow=0 hours=n"),  # down the lane: the car and the house beside it
]
GLOWS = [((HALL + 0.5, 2.75, z), (1.0, 0.72, 0.40), 2.6) for z in (-9.0, -5.9, -2.6, 0.6, 3.9, 7.0)] + [((HALL - 0.4, 1.2, 1.65), (1.0, 0.76, 0.46), 2.2), ((-2.1, 4.9, -11.6), (1.0, 0.74, 0.44), 2.8), ((5.0, 2.6, -13.0), (1.0, 0.78, 0.5), 2.4), ((11.5, 1.6, 20.0), (1.0, 0.72, 0.42), 3.0)]
SMOKE = [(x, y, z, size * 1.5, rate * 2.6, rise, 0.66, 0.66, 0.68, "") for x, y, z, size, rate, rise in ((0.8, 8.15, -14.1, 0.34, 1.0, 0.8), (11.6, 10.0, -24.0, 0.45, 0.8, 0.9), (-9.4, 12.5, -23.5, 0.45, 0.7, 0.9), (15.6, 4.2, 21.75, 0.42, 1.0, 0.8), (-5.2, 2.6, 28.9, 0.45, 0.8, 0.8), (-11.5, 5.4, 17.8, 0.42, 0.9, 0.8))]


def toward(x, z):
    """The yaw of somebody at (x, z) who looks at the fight."""
    return float(np.degrees(np.arctan2(-x, -z)))


def seats():
    """Who watches from where: (kind, x, y, z, yaw). The game fills what is nearer than 6.3 m first, and then the rest, 26 people in all: so the front row is short, and the wall, the bench and the steps are lived on. Gaps stay open toward the gorge and down the lane."""
    out, rng = [], np.random.default_rng(3)
    sit = lambda x, top, z, yaw: out.append(("hood", x, top - 0.95, z, yaw))
    stand = lambda x, z, y=0.0: out.append(("stand", x, y, z, toward(x, z) + rng.uniform(-9, 9)))
    for x, z in ((-4.6, -4.15), (-3.35, -5.2), (-2.1, -5.85), (1.95, -5.85), (3.3, -5.3), (-3.35, 5.2), (-2.2, 5.8), (2.15, 5.85), (3.2, 5.3), (-5.55, 2.85)):  # the front row
        stand(x, z)
    for z in (-7.8, -5.9, -4.95, -4.15, -2.55, -1.3, -0.45, 1.0, 1.85, 2.65, 3.45, 4.9, 5.8, 7.1, 8.0):  # on the knee wall, the gorge behind them: half of all, for that is the best place
        sit(GORGE + 0.20, 0.42, z, -90 + z * 2.0)
    for z in (3.35, 4.15, 5.5, 6.3):  # the old men on the bench
        sit(HALL + 0.36, 0.46, z, 90 + z * 2.4)
    for x, top, z in ((HALL + 1.28, 0.44, -7.0), (HALL + 1.28, 0.44, -3.0), (HALL + 0.56, 0.86, -6.0), (HALL + 0.56, 0.86, -3.9)):  # the two steps along the hall
        sit(x, top, z, 90 + rng.uniform(-8, 8) + z * 2.0)
    for x, z in ((-4.3, 8.8), (-4.8, 7.4), (3.5, 8.9)):  # by the spring, under the lamp, in front of the car
        stand(x, z, -0.048)
    for x in (-1.15, -3.45):  # on the balcony, behind the rail
        stand(x, -11.72, 4.025)
    sit(-1.5, 1.20, UP - 0.1, 2)  # on the retaining wall, legs down
    sit(3.2, 0.12 + 0.17 * 4, UP - 0.30 * 4 + 0.1, -6)  # on the stair
    return out


def main():
    L = ["# The high yard of Zalbari, over the gorge. Written by tools/env/places/zalbari/scene.py: change that, not this.", "# +X is the gorge, -X the wrestling hall, -Z the village going up, +Z the lane, the spring and the mosque below. Metres, yaw in degrees.", 'title "THE HIGH YARD" "Zalbari, Dagestan, Russia"', "under carpet dust=0.35 gravel=0 wet=0", "people crowd20 crowd21 crowd22 crowd23 crowd24 crowd06 crowd07 crowd08 crowd11 crowd13 crowd14", HOURS, "view %g %g %g  %g %g %g  %g" % VIEW, SOUNDS]
    names = list(dict.fromkeys(p[0] for p in PUTS))
    there = [n for n in names if os.path.exists(os.path.join(OUT, n + ".dfm"))]
    L += ["mesh %s %s.dfm%s" % (n, n, " phone=%d" % PHONE[n] if n in PHONE else "") for n in there] + [""]
    L += ["put %s %s" % (p[0], " ".join(("%.3f" % v).rstrip("0").rstrip(".") if not isinstance(v, str) else v for v in p[1:])) for p in PUTS if p[0] in there] + [""]
    L += ["light %.2f %.2f %.2f  %.2f %.2f %.2f  %.2f %.2f %.2f %.1f %.2f %s" % (*a, *b, *c, power, width, more) for a, b, c, power, width, more in LIGHTS] + [""]
    L += ["glow %.2f %.2f %.2f  %.2f %.2f %.2f %.1f hours=ns" % (*a, *c, r) for a, c, r in GLOWS] + [""]
    L += ["smoke %s" % " ".join(str(q) for q in s) for s in SMOKE] + [""]
    L += ["seat %s %.2f %.2f %.2f %.0f" % s for s in seats()] + [""]
    L += ["mark corner_a 0 0 4.4 180", "mark corner_b 0 0 -4.4 0"]
    missing = [n for n in names if n not in there]
    open(os.path.join(OUT, "scene.txt"), "w").write("\n".join(L) + "\n")
    text = open(os.path.join(HERE, "materials.txt")).read()
    open(os.path.join(OUT, "materials.txt"), "w").write(text)
    print("scene.txt: %d things, %d seats, %d lights, %d glows%s" % (len(PUTS), len(seats()), len(LIGHTS), len(GLOWS), "; not built yet: " + " ".join(missing) if missing else ""))


if __name__ == "__main__":
    main()
