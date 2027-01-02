"""Writes assets/env/plaza/scene.txt: what stands where, who stands where, and the light of the three hours."""

import os

import numpy as np

from sizes import *

OUT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), *[".."] * 4, "assets", "env", "plaza"))
out, seats = [], []


def n(x):
    return ("%.3f" % x).rstrip("0").rstrip(".") if isinstance(x, (float, np.floating)) else str(x)


def beside(p, yaw, q):
    """Where something is that stands q = (to its left, before it) metres from p, when p looks along yaw."""
    c, s = np.cos(np.radians(yaw)), np.sin(np.radians(yaw))
    return np.array([p[0] + q[0] * c + q[1] * s, p[1] - q[0] * s + q[1] * c])


def line(*words, **options):
    out.append(" ".join([n(w) for w in words] + ["%s=%s" % (k, n(v)) for k, v in options.items()]))


def title(words):
    out.extend(["", "# " + words])


def put(name, p=(0.0, 0.0), yaw=0.0, y=0.0, **options):
    line("put", name, float(p[0]), float(y), float(p[1]), float(yaw), **options)


def shines(name, p=(0.0, 0.0), yaw=0.0, y=0.0, evening=0.75, noon=0.16, **options):
    """A thing with lamps or lit rooms in it: at sunset they are a little weaker, by day next to nothing."""
    for hours_, k in (("n", 1.0), ("s", evening), ("d", noon)):
        put(name, p, yaw, y, **({} if k == 1 else {"tint": "%g,%g,%g" % (k, k, k)}), hours=hours_, **options)


def seat(kind, p, y=0.0, yaw=None, turn=0.0):
    seats.append((kind, float(p[0]), float(y), float(p[1])))
    line("seat", kind, float(p[0]), float(y), float(p[1]), float((facing(p) if yaw is None else yaw) + turn))


def light(at, to, colour, power, width=1.0, **options):
    line("light", *map(float, at), *map(float, to), *map(float, colour), float(power), float(width), **options)


def glow(at, colour, radius, **options):
    line("glow", *map(float, at), *map(float, colour), float(radius), **options)


# ---------------------------------------------------------------- the light
BULB = (1.0, 0.64, 0.32)  # old bulbs on long strings
HALOGEN = (1.0, 0.82, 0.60)  # the two work lamps somebody hung up for the fight
CANDLE = (1.0, 0.56, 0.24)
COLD = (0.72, 0.85, 1.0)  # a white lamp of the brickworks, too blue for a feast
KEY, RIM, EAVE, SOFT, LAMP_Y = 190, 150, 62, 100, 4.28


def hours():
    title("The three hours")
    line("hour", "night", top="0.004,0.006,0.013", horizon="0.020,0.014,0.012", glowcolor="1.0,0.50,0.20", glowdir="0.05,0.03,-1", moondir="-0.45,0.62,0.55", moon=0.9, stars=0.8, lamps=1, glows=1)
    line("hour", "sunset", top="0.050,0.100,0.340", horizon="0.76,0.40,0.30", ground="0.30,0.20,0.14", sun="-0.80,0.300,-0.45", suncolor="1.0,0.56,0.27", sunpower=3.35, fill=0.70, lamps=0.38, glows=0.8)
    line("hour", "day", top="0.045,0.150,0.500", horizon="0.40,0.58,0.86", ground="0.30,0.22,0.16", sun="-0.46,0.80,0.40", suncolor="1.0,0.95,0.86", sunpower=4.4, fill=0.72, clouds=0.35, lamps=0.05, glows=0.2)


def lights():
    """A fight is filmed from the side of the bandstand at first. So the strong warm lamp hangs there, a little to the side, and the cold one behind the two men:
    they have a bright and a dark half and an edge of cold light. When the camera has walked round, the two change their parts."""
    title("Lamps that light the men: the work lamps on the two poles, then the bandstand's eave")
    # A lamp with a shadow is dear on a phone: when a place opens, every group of four draws all shadows 48 times. So: at night six of them, at sunset four, by day none.
    for i, colour, power in ((LAMP_POLES[0], HALOGEN, KEY), (LAMP_POLES[1], COLD, RIM)):
        a = spot(POLES[i], POLE_R - 0.45)
        light((a[0], LAMP_Y, a[1]), (0.0, 1.25, 0), colour, power, 1.3, hours="ns")
        if colour is COLD:  # part of its light throws no shadow: no man is black when the other one stands between him and the lamp
            light((a[0], LAMP_Y, a[1]), (0.0, 1.25, 0), colour, SOFT, 1.3, gap=0, shadow=0, hours="ns")
    light((KIOSKO[0] + KIOSKO_POST - 0.5, KIOSKO_EAVE - 0.38, 0.5), (0.0, 0.6, 0), BULB, EAVE, 1.5, spread=1.5, shadow=0, hours="ns")
    title("The bandstand from inside, the church door and its front, the shops, the food, the street")
    light((KIOSKO[0], KIOSKO_EAVE - 0.55, 0), (KIOSKO[0] + 0.01, 0, 0), BULB, 95, 1.5, spread=2.2, hours="ns")
    light((KIOSKO[0], KIOSKO_Y + 0.5, 0), (KIOSKO[0] + 0.01, KIOSKO_TOP, 0), BULB, 80, 1.5, spread=2.4, shadow=0, hours="ns")
    light((CHURCH + 2.6, ATRIO + 3.2, AXIS), (20, 0.6, AXIS - 0.4), CANDLE, 130, 1.0, hours="ns")
    for z, to in ((AXIS - 5.4, AXIS - 3.6), (AXIS + 5.4, AXIS + 3.6)):
        light((CHURCH - 6.4, ATRIO + 0.4, z), (CHURCH, 5.6, to), BULB, 46, 1.4, spread=1.5, hours="n")
    for x, z, power in ((-10.1, 16.1, 8), (-3.1, 16.1, 8), (3.9, 16.1, 8), (12.8, 16.1, 9)):  # under the arches
        light((x, 2.6, z), (x + 0.01, 0, z - 0.25), BULB, power, 1.5, spread=2.2, shadow=0)
    title("Small lights")
    for az, r, y, k, reach in ((20, 10.4, 4.0, 9, 9.5), (345, 10.6, 4.0, 9, 9.5), (318, 11.0, 4.0, 8, 9.5), (62, 11.5, 4.3, 8, 9.5), (150, 10.0, 3.9, 8, 9.5), (205, 10.0, 3.9, 8, 9.5)):
        p = spot(az, r)
        glow((p[0], y, p[1]), np.array(BULB) * k, reach)
    for x, power in ((-10.1, 15), (0.4, 15), (12.8, 15)):  # the strings of bulbs on the fronts of the arcade
        light((x, 4.4, ARCADE - 4.6), (x, 3.3, ARCADE), BULB, power, 1.6, spread=1.4, shadow=0)
    glow((CHURCH + 3, ATRIO + 2.2, AXIS), np.array(CANDLE) * 9, 9)
    glow((CASTILLO[0], 5.5, CASTILLO[1]), (7, 5, 3), 12)
    for z in (-5, -17):
        glow((0.6, 3.6, ROW + z), np.array(BULB) * 6, 11)
    a, b = beside(STAND, STAND_YAW, (0, 0.2)), beside(STAND, STAND_YAW, (0, 0.6))  # the two bulbs under the roof of the food stand
    light((a[0], 2.15, a[1]), (b[0], 0.9, b[1]), BULB, 15, 1.6, spread=2.0, shadow=0, hours="ns")
    glow((b[0], 1.8, b[1]), np.array(BULB) * 5, 4.5)


# ---------------------------------------------------------------- the people
FRONT = ((14, 3), (62, 3), (98, 3), (122, 2), (140, 3), (168, 1), (197, 2), (217, 2), (240, 1), (300, 2), (322, 2), (345, 2))  # azimuth of the first, how many stand together


def people():
    title("Who watches. First the front row: 26, as many as the game draws, in groups, with gaps toward the food, the church door, the street and the bandstand")
    rng = np.random.default_rng(7)
    for az, many in FRONT:
        for i in range(many):
            seat("stand", spot(az + 7.0 * i + rng.uniform(-0.8, 0.8), rng.uniform(5.68, 5.92)), turn=rng.uniform(-12, 12))
    title("Places that fill up when there are more")
    for a in (62, 118):
        seat("stand", np.array(KIOSKO) + spot(a, 2.45), KIOSKO_Y)
    for i, z in ((2, -2.0), (4, 2.3), (6, -1.5), (1, 3.6)):  # the church steps
        seat("stand", (step(i), AXIS + z), RISE * (i + 1))
    for (x0, x1), i in ((OCHRE, 1), (ROSE, 0), (ROSE, 2)):  # balconies
        x = x0 + (x1 - x0) / 3 * (i + 0.5)
        seat("stand", (x + 0.2, ARCADE - 0.36), 4.61)
    for x in (-11.1, -6.1, 1.2, 8.9, 13.0, 16.6):  # under the arches
        seat("stand", (x, ARCADE + 1.2), 0.155, turn=rng.uniform(-20, 20))


def step(i):
    """x of the middle of the church's step i, counted from below; its top is RISE * (i + 1) high."""
    return CHURCH - PLATFORM - (STEPS - i) * TREAD + 0.17


def guests():
    """The people further back stand still, three to a model. They close the gaps behind the front row and fill steps, arches, benches and the bandstand."""
    title("The people further back")

    def group(kind, p, y=0.0, yaw=None, turn=0.0):
        put("guests_" + kind, p, (facing(p) if yaw is None else yaw) + turn, y)

    rng = np.random.default_rng(12)
    # no "d" beside the strong lamp at 314: the man with both arms up throws a black bar on the ground
    for kind, az, r in (("a", 30, 7.05), ("c", 70, 7.1), ("d", 103, 7.0), ("b", 120, 7.2), ("a", 138, 7.0), ("c", 156, 7.1), ("d", 200, 7.05), ("b", 218, 7.0), ("a", 236, 7.2),
                        ("c", 300, 7.05), ("b", 318, 7.1), ("c", 336, 7.0), ("a", 354, 7.15), ("c", 12, 7.0), ("a", 112, 8.35), ("c", 129, 8.5), ("b", 210, 8.3), ("a", 327, 8.4), ("d", 22, 8.45)):
        group(kind, spot(az, r), turn=rng.uniform(-9, 9))
    for kind, i, z in (("e", 2, -5.0), ("f", 2, -2.7), ("e", 1, 3.0), ("f", 2, 5.3), ("a", 4, -3.9), ("b", 4, 4.0), ("c", 6, -5.4), ("d", 6, 2.6), ("a", 6, 6.0)):  # the church steps
        group(kind, (step(i), AXIS + z), RISE * (i + 1), -90, rng.uniform(-8, 8))
    for kind, z in (("d", -4.4), ("b", -2.1), ("c", 4.5)):
        group(kind, (CHURCH - 1.5, AXIS + z), ATRIO, -90, rng.uniform(-12, 12))
    for kind, x, z, y in (("b", -13.4, ARCADE + 1.3, 0.155), ("c", -8.7, ARCADE + 1.2, 0.155), ("d", -1.6, ARCADE + 1.3, 0.155), ("a", 3.3, ARCADE + 1.2, 0.155), ("c", 10.9, ARCADE + 1.2, 0.155), ("b", 14.9, ARCADE + 1.3, 0.155), ("b", -2.4, 12.4, 0), ("d", 11.6, 11.9, 0)):
        group(kind, (x, z), y, turn=rng.uniform(-15, 15))
    for kind, q, y in (("c", (1.45, 1.4), KIOSKO_Y), ("b", (1.6, -1.45), KIOSKO_Y)):
        group(kind, np.add(KIOSKO, q), y, 90)
    for kind, i, z in (("e", 2, -0.42), ("f", 5, 0.42)):
        group(kind, (KIOSKO[0] + KIOSKO_R * 0.924 + 0.3 * (6.3 - i), z), KIOSKO_Y / 7 * (i + 1), 90)
    for kind, i in (("e", 0), ("f", 2), ("e", 3)):
        x, z, yaw = BENCHES[i]
        group(kind, beside((x, z), yaw, (0, 0.04)), 0.45, yaw)
    group("g", beside(STAND, STAND_YAW, (0.05, -0.68)), 0, STAND_YAW)
    group("b", beside(STAND, STAND_YAW, (-2.9, 1.3)), 0, STAND_YAW + 150)


# ---------------------------------------------------------------- what stands where
MODELS = "floor church castillo castillo_fire_pig castillo_fire_flower castillo_wheel castillo_wheel_fire castillo_small castillo_small_fire kiosko kiosko_post kiosko_rail kiosko_lace arcade town laurel bench balloons kilns hills bulbs papel_b papel_c papel_d papel_e pole worklamp stand litter confetti guests_a guests_b guests_c guests_d guests_e guests_f guests_g".split()
STAND = spot(55.5, 10.2)  # the food: between two poles, seen past the front row when a fight begins, in the gap between church and arcade
STAND_YAW = facing(STAND)
PHONE = {"bulbs": 5600, "church": 12500, "town": 12000, "arcade": 11500, "guests_e": 1200, "guests_f": 1200}  # triangles of the phone's small copy, where the tool's own choice is not good
LAMP_POLES = (10, 4)  # the two that carry the work lamps: the warm one beside the bandstand, the cold one across from it


def castle():
    """The castle of fireworks looks toward the circle. Its wheels turn about their own middle, so each is put where it hangs."""
    yaw = facing(CASTILLO)
    c, s = np.cos(np.radians(yaw)), np.sin(np.radians(yaw))
    at = lambda p: ((CASTILLO[0] + p[0] * c + p[2] * s, CASTILLO[1] - p[0] * s + p[2] * c), yaw, p[1])
    for name in ("castillo", "castillo_fire_pig", "castillo_fire_flower"):
        put(name, CASTILLO, yaw, **({} if name == "castillo" else {"hours": "n"}))
    for name, places in (("castillo_wheel", (WHEEL,)), ("castillo_small", SMALL)):
        for p in places:
            put(name, *at(p))
            put(name + "_fire", *at(p), hours="n")


def fire():
    """Every half minute the big wheel of the castle runs, then the two small ones, then a fountain on its top; rockets burst far behind the roofs.
    What burns on a wheel is a model that is only there while the sparks with the same times fly."""
    title("What burns")
    yaw = facing(CASTILLO)
    face = "%s,0,%s" % (n(float(np.sin(np.radians(yaw)))), n(float(np.cos(np.radians(yaw)))))
    for mesh, places, turns, when, colour, size in (("castillo_wheel", (WHEEL,), 1.15, dict(every=30, lasts=11, phase=0.04), (1.0, 0.72, 0.34), 1.0), ("castillo_small", SMALL, 1.15, dict(every=30, lasts=9, phase=0.46), (0.45, 1.0, 0.42), 0.62)):
        line("move", mesh, "spin", 0, 0, 1, turns, **when)
        line("move", mesh + "_fire", "spin", 0, 0, 1, turns, **when, burn=1)
        for i, q in enumerate(places):
            p = beside(CASTILLO, yaw, (q[0], q[2] + 0.05))
            line("sparks", float(p[0]), q[1], float(p[1]), "wheel", 220 if i + len(places) == 1 else 130, *colour, **when, size=size, axis=face, hours="n", **({"sound": "plaza_wheel"} if i == 0 else {}))
    line("sparks", CASTILLO[0], 12.7, CASTILLO[1], "fountain", 150, 1.0, 0.80, 0.50, every=30, lasts=6, phase=0.80, size=2.6, hours="n")
    for x, y, z, colour, every, phase, size in ((62, 34, -46, (1.0, 0.70, 0.32), 19, 0.30, 11), (88, 42, 30, (0.42, 1.0, 0.52), 27, 0.62, 13), (-46, 36, -70, (1.0, 0.42, 0.55), 33, 0.45, 11), (30, 38, 84, (1.0, 0.86, 0.62), 41, 0.15, 12)):
        line("sparks", x, y, z, "burst", 110, *colour, every=every, phase=phase, size=size, hours="n", sound="plaza_rocket")
    title("Smoke: the birria and the hot plate, the castle, the kiln that is being fired")
    for q, y, size, rate, rise, colour in (((-0.86, 0.0), 1.33, 0.15, 8.0, 0.44, 2.6), ((-0.18, 0.0), 1.10, 0.09, 6.0, 0.42, 1.7)):  # steam in front of a bulb is brighter than a wall
        p = beside(STAND, STAND_YAW, q)
        line("smoke", float(p[0]), y, float(p[1]), size, rate, rise, colour, colour, colour)
    line("smoke", CASTILLO[0], 3.6, CASTILLO[1], 0.8, 1.3, 0.55, 0.55, 0.52, 0.50, hours="n")
    line("smoke", 1.6, 9.0, -78.0, 1.5, 1.2, 0.95, 0.60, 0.57, 0.54)


def left_over():
    """What a feast leaves on the ground: little where they fight, more where people stand, most along the edge."""
    title("Cut paper on the ground, burnt out rockets, bottle tops")
    rng = np.random.default_rng(23)
    placed = []
    for many, r0, r1, apart in ((9, 0.6, 4.4, 1.9), (64, 4.9, 10.6, 1.05)):
        for _ in range(many):
            for _ in range(60):
                q = spot(rng.uniform(0, 360), np.sqrt(rng.uniform(r0**2, r1**2)))
                if all(np.hypot(*(q - w)) > apart for w in placed) and np.hypot(*(q - KIOSKO)) > 5.4 - 0.9 * (q[0] > -7):
                    break
            placed.append(q)
            put("confetti", q, rng.uniform(0, 360), 0.005, scale=float(rng.uniform(0.62, 1.2)))
    for az in (5, 27, 44, 58, 81, 95, 118, 133, 151, 177, 190, 208, 231, 247, 296, 311, 333, 349):
        put("litter", spot(az + rng.uniform(-4, 4), rng.uniform(6.2, 8.9)), rng.uniform(0, 360), 0.002, scale=float(rng.uniform(0.9, 1.08)))


def rows():
    """Cut paper: between the poles, across the circle, and in layers toward the church, the shops and down the street."""
    title("Cut paper, poles")
    poles = [spot(a, POLE_R) for a in POLES]

    def hang(name, size, p, q, y, **options):
        p, q = np.asarray(p, float), np.asarray(q, float)
        put(name, (p + q) / 2, np.degrees(np.arctan2(-(q - p)[1], (q - p)[0])), y, scale=np.linalg.norm(q - p) / size, **options)

    for i, p in enumerate(poles):
        if i in (2, 3):
            continue  # nothing between the fight and the church, the fight and the castle
        q = poles[(i + 1) % len(poles)]
        hang("papel_b", 5.8, *((p, q) if i % 2 else (q, p)), HOOK_PAPER)
    over = [(poles[2], poles[8], 4.56), (poles[9], poles[3], 4.46), (poles[5], poles[11], 4.62), (poles[6], poles[0], 4.50)] + [(OUTER[0], OUTER[1], 5.05), (OUTER[3], OUTER[2], 5.45)]
    for p, q, y in over:
        for piece in ("papel_c", "papel_d", "papel_e"):
            hang(piece, 2 * POLE_R, p, q, y)
    wall = ARCADE - 0.12
    for p, q in ((poles[0], (4.9, wall)), ((0.4, wall), poles[0]), (poles[11], (-4.9, wall))):
        hang("papel_b", 5.8, p, q, 4.02)
    for z, y in ((ROW - 2.0, 4.2), (ROW - 8.4, 4.4), (ROW - 16.0, 4.6)):
        hang("papel_b", 5.8, (STREET[0], z), (STREET[1], z + 0.3), y)
    for i, p in enumerate(poles):
        put("pole", p, facing(p) + 60 + 77 * i)
        if i in LAMP_POLES:
            shines("worklamp", p, facing(p), LAMP_Y, noon=0.02)
    for i, p in enumerate(OUTER):
        put("pole", p, 50 + 95 * i, scale=OUTER_H / POLE_H)


def bandstand():
    """One side of its iron is a model, and stands there eight times."""
    shines("kiosko", KIOSKO, noon=0.05)
    for i in range(8):
        a, out_ = np.radians(22.5 + 45 * i), KIOSKO_POST * np.cos(np.pi / 8)
        m = np.radians(45 * (i + 1))
        put("kiosko_post", (KIOSKO[0] + KIOSKO_POST * np.cos(a), KIOSKO[1] + KIOSKO_POST * np.sin(a)), 22.5 - np.degrees(a), KIOSKO_Y)
        for name, y in (("kiosko_lace", KIOSKO_EAVE - 0.10), ("kiosko_rail", KIOSKO_Y)):
            if name == "kiosko_lace" or i != 7:
                put(name, (KIOSKO[0] + out_ * np.cos(m), KIOSKO[1] + out_ * np.sin(m)), 90 - 45 * (i + 1), y)


def build():
    out.extend(["# The plaza of Tierra Quemada on the night of the feast. Written by tools/env/places/plaza/scene.py: change that, not this.", "# +X is the church, -X the bandstand, +Z the arcade, -Z the laurels and the street to the kilns. Metres, yaw in degrees."])
    line("title", '"THE PLAZA"', '"Tierra Quemada, Jalisco, Mexico"')
    line("under", "stone", dust=0.25, gravel=0, wet=0)
    line("people", *("crowd%02d" % i for i in (15, 16, 17, 18, 19, 24, 6, 8, 11, 13)))
    hours()
    title("Models")
    for name in MODELS:
        line("mesh", name, name + ".dfm", **({"phone": PHONE[name]} if name in PHONE else {"phone": 2000} if name.startswith("guests") else {}))
    title("The place")
    put("floor")
    for name in ("town", "kilns", "hills"):
        shines(name)
    shines("bulbs", evening=0.8, noon=0.03)
    shines("arcade", (0, ARCADE), 180)
    shines("church", (CHURCH, AXIS), -90, ATRIO, noon=0.35)
    castle()
    bandstand()
    title("The food")
    shines("stand", STAND, STAND_YAW, evening=0.8, noon=0.04)
    title("Trees, benches, the man with the balloons")
    for i, p in enumerate(LAURELS):
        shines("laurel", p, 67 * i, scale=(1.0, 0.94, 1.04, 0.98, 1.05, 0.92)[i], noon=0.02)
    for x, z, yaw in BENCHES:
        put("bench", (x, z), yaw)
    put("balloons", BALLOONS, 20)
    line("move", "balloons", "sway", 3.5, 5.5)
    rows()
    left_over()
    fire()
    lights()
    title("What one hears: a loop all the time, far sounds now and then")
    line("sounds", hours="n", bed="plaza_night")
    line("sounds", hours="s", bed="plaza_night", far="plaza_rocket", every=45)
    line("sounds", hours="ns", far="plaza_bell", every=80, at="31,17,1.6")
    line("sounds", hours="d", bed="plaza_day", far="plaza_broom,plaza_knife", every=30)
    line("sounds", hours="d", far="plaza_bell", every=120, at="31,17,1.6")
    line("source", "plaza_band", KIOSKO[0], 2.2, KIOSKO[1], gain=0.8, hours="ns")
    line("source", "plaza_generator", -15.5, 0.8, 8.8, gain=0.5, hours="ns")
    title("The best look at it, for its postcard")
    line("view", -4.7, 1.5, 2.5, 30, 5.2, -3.0, 36)
    people()
    guests()
    path = os.path.join(OUT, "scene.txt")
    with open(path + ".tmp", "w") as f:
        f.write("\n".join(out) + "\n")
    os.replace(path + ".tmp", path)
    print("scene.txt: %d lines, %d seats" % (len(out), len(seats)))


if __name__ == "__main__":
    build()
