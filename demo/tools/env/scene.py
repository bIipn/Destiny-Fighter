"""Puts everything in its place and writes assets/env/scene.txt. The format is in demo/CONTRACTS.md.

Directions are given as an azimuth in degrees around the fight: 0 is +Z, 90 is +X (where the icehouse stands).
The usual fight camera looks toward +X: Boone on its left, Truck on its right.
"""

import os

from kit import *
from place import far, horizon, icehouse, litter, props
from place.ground import height, normal
from trucks import fleet

SIT = 0.95  # the crowd's sitting clips expect the surface this far above the person's own origin
WHITE, BLACK, RED, NAVY, TAN, SILVER, GREEN, MAROON, TEAL, ORANGE, YELLOW, GREY, BRONZE = (
    "0.80,0.79,0.76",
    "0.025,0.025,0.028",
    "0.34,0.035,0.028",
    "0.035,0.055,0.14",
    "0.46,0.36,0.23",
    "0.42,0.43,0.44",
    "0.06,0.13,0.075",
    "0.15,0.022,0.026",
    "0.09,0.23,0.25",
    "0.52,0.17,0.035",
    "0.55,0.38,0.08",
    "0.16,0.165,0.17",
    "0.21,0.115,0.055",
)

# The ring: model, azimuth, bumper's distance from the middle, how crooked it is parked, colour, lamps, brightness.
RING = [
    ("pickup_square", 73.5, 7.35, 1.5, TEAL, "warm", 1.00),
    ("pickup_crew", 98.5, 7.60, -1.0, WHITE, "led", 1.05),
    ("pickup_work", 122.5, 7.20, 2.0, RED, "warm", 0.90),
    ("pickup_lifted", 139.5, 8.10, -1.5, BLACK, "led", 1.10),
    ("pickup_square", 156.0, 7.45, 1.0, TAN, "warm", 0.95),
    ("pickup_crew", 173.5, 8.05, -2.0, SILVER, "white", 1.00),
    ("pickup_work", 191.0, 7.10, 1.0, WHITE, "warm", 1.00),
    ("pickup_work", 207.5, 8.20, -1.0, NAVY, "white", 0.90),
    ("pickup_crew", 225.0, 7.55, 2.0, MAROON, "led", 1.00),
    ("pickup_square", 242.5, 8.15, -2.0, WHITE, "warm", 0.95),
    ("pickup_lifted", 260.0, 7.40, 1.0, ORANGE, "white", 1.00),
    ("pickup_work", 277.5, 8.05, -1.5, SILVER, "warm", 1.00),
    ("pickup_crew", 294.5, 7.30, 0.5, BLACK, "led", 1.05),
    ("pickup_square", 312.0, 8.10, 2.0, GREEN, "warm", 0.85),
    ("pickup_work", 329.0, 7.25, -1.0, TAN, "white", 1.00),
    ("pickup_lifted", 346.0, 8.25, 1.5, GREY, "led", 1.00),
    ("pickup_square", 3.5, 7.30, -1.0, RED, "warm", 1.00),
    ("pickup_crew", 21.0, 8.20, 1.0, NAVY, "white", 1.00),
    ("pickup_work", 38.0, 7.15, -2.0, YELLOW, "warm", 0.95),
    ("pickup_crew", 55.5, 8.10, 1.5, BRONZE, "led", 1.00),
]
LIT_CAB = 9  # somebody sits behind this wheel with the roof lamp on
CARGO = {
    "cargo_rack": (2, 6, 7, 11, 14, 18),
    "cargo_toolbox": (0, 5, 9, 12, 19),
    "cargo_drums": (4, 10, 16),
    "cargo_whip": (1, 4, 7, 11, 15, 17),
    "cargo_roof_bar": (3, 8, 15),
    "cargo_spotlight": (10,),  # its light is made by the game: src/game/world.cpp
    "cargo_markers": (1, 12, 17),
    "cargo_cab_light": (LIT_CAB,),
    "cargo_driver": (LIT_CAB,),
}
LANES = {(73.5, 98.5): (1, -1), (98.5, 122.5): (-1,)}  # two wide gaps and the sides people stand on: one shows the lit door, one shows Strother on his tailgate
CORNER = (173.5, 191.0)  # the gap where Boone is taped up
BODY = 0.235  # metres from the middle of somebody standing to the edge of a headlight's line
COOLERS = ((64.0, 6.05, 172), (286.0, 6.35, 200))  # left between the trucks: azimuth, distance, turn
CHAIRS = ((164.0, 5.75, 185), (233.0, 6.55, 160), (28.0, 6.6, 205))

HOUSE = icehouse.SPOT  # azimuth and distance of the icehouse wall
FLARE = (120.0, 300.0)

DOOR_SIGNS = (6, 11, 18)
STAYS = lambda i: i % 7 == 0  # the game keeps every seventh truck for the last scene, counted from 1

out, seats, solids = [], [], []
loose = {"left_behind": [], "gone_later": []}  # everything small, gathered into two meshes: gone_later leaves with the trucks


def spot(a, r):
    return np.array([r * np.sin(np.radians(a)), r * np.cos(np.radians(a))])


def facing(p, q=(0, 0)):
    return np.degrees(np.arctan2(q[0] - p[0], q[1] - p[1])) % 360


def n(v):
    return ("%.3f" % v).rstrip("0").rstrip(".") if abs(v) > 5e-4 else "0"


def line(*w):
    out.append(" ".join(n(x) if isinstance(x, (float, int, np.floating)) else x for x in w))


def title(t):
    out.extend(["", "# " + t])


def local(origin, yaw, x, z):
    """A point given in something's own space, on the lot."""
    c, s = np.cos(np.radians(yaw)), np.sin(np.radians(yaw))
    return np.array([origin[0] + x * c + z * s, origin[1] - x * s + z * c])


def put(name, p, yaw=0.0, y=None, **opt):
    line("put", name, p[0], float(height(*p)) if y is None else y, p[1], yaw % 360, *["%s=%s" % kv for kv in opt.items()])


def drop(model, p, yaw=0.0, y=None, on=0):
    """Something small that becomes part of one of the two big meshes. on: the truck it belongs to, counted from 1."""
    up = (0, 1, 0)
    if y is None:  # it lies on the ground, tilted the way the ground goes under all of it
        e = max(0.01, 0.4 * float(np.ptp(model.mesh.verts["pos"][:, [0, 2]], axis=0).min()))
        up = normal(np.array([p[0]]), np.array([p[1]]), e)[0]
        y = float(np.mean(height(p[0] + np.array([e, -e, 0, 0]), p[1] + np.array([0, 0, e, -e]))))
    where = "gone_later" if on and not STAYS(on) else "left_behind"
    loose[where].append((model, (p[0], y, p[1]), yaw % 360, up))


def seat(kind, p, yaw, y=None):
    seats.append((kind, np.asarray(p, float)))
    line("seat", kind, p[0], float(height(*p)) if y is None else y, p[1], yaw % 360)


def mark(name, p, yaw, y=0.0):
    line("mark", name, p[0], y, p[1], yaw % 360)


def house(x, z):
    return local(spot(*HOUSE), HOUSE[0] + 180, x, z)


def stands(model, p, yaw):
    """How high a truck stands: its tyres sink a little into the gravel, and none of them hangs in the air."""
    s = fleet.spec(model)
    return float(min(height(*local(p, yaw, x, z)) for x in (s.track, -s.track) for z in (s.axle_f, s.axle_r))) - 0.004


def outline(name, p, yaw):
    """A truck's footprint: the body and the two mirrors, as corner lists."""
    s = fleet.spec(name)
    w = max(x for _, x in s.flank) + 0.03
    shapes = [[(-w, s.bumper_r), (w, s.bumper_r), (w, s.bumper_f), (-w, s.bumper_f)]]
    z = s.door_f - 0.2
    shapes += [[(k * w, z - 0.1), (k * (w + 0.24), z - 0.1), (k * (w + 0.24), z + 0.1), (k * w, z + 0.1)] for k in (1, -1)]
    return [np.array([local(p, yaw, *c) for c in q]) for q in shapes]


def apart(a, b):
    """Smallest gap between two convex shapes along the edges' directions (negative: they overlap)."""
    best = -9.0
    for q in (a, b):
        e = np.roll(q, -1, 0) - q
        for d in np.stack([e[:, 1], -e[:, 0]], -1) / np.linalg.norm(e, axis=1, keepdims=True):
            u, v = a @ d, b @ d
            best = max(best, v.min() - u.max(), u.min() - v.max())
    return best


# ---------------------------------------------------------------- the parts of the scene
def ring():
    title("Twenty pickups, nose-in, headlights on")
    trucks = []
    for name, a, r, crooked, tint, lamp, power in RING:
        p = spot(a, r + fleet.spec(name).bumper_f)
        yaw = a + 180 + crooked
        trucks.append((name, a, p, yaw))
        solids.append((name + " %g" % a, outline(name, p, yaw)))
        line("truck", name, p[0], stands(name, p, yaw), p[1], yaw % 360, "tint=" + tint, "lamp=" + lamp, "power=" + n(power))
    return trucks


def plates(i, model, p, yaw, on=0):
    """Every vehicle has a number of its own: 0 to 19 in the ring, 20 on Strother's (in fleet.py), 21 and 22 on the two that wait outside."""
    for x, y, z, turn in fleet.plates(model):
        drop(props.number_plate("plate_%d" % i), local(p, yaw, x, z), yaw + turn, stands(model, p, yaw) + y, on)


def cargo(trucks):
    for i, (model, _, p, yaw) in enumerate(trucks):
        plates(i, model, p, yaw, i + 1)
    for i in DOOR_SIGNS:
        model, _, p, yaw = trucks[i]
        drop(fleet.door_sign(""), p, yaw, stands(model, p, yaw), i + 1)
    title("What they carry. on=7: this belongs to the seventh truck above and leaves with it")
    for name, rows in CARGO.items():
        for i in rows:
            model, _, p, yaw = trucks[i]
            s = fleet.spec(model)
            side = (1 if i % 2 else -1) * (max(x for _, x in s.flank) - 0.07)
            x, y, z = {
                "cargo_rack": (0, s.rail, s.bed_f - 0.09),
                "cargo_toolbox": (0, s.rail - 0.026, s.bed_f - 0.32),
                "cargo_drums": (0, s.floor + 0.012, s.bed_f - 0.62),
                "cargo_whip": (side, s.rail, s.bed_f - 0.06),
                "cargo_roof_bar": (0, s.roof + 0.085, s.ws_top + 0.02),
                "cargo_spotlight": (0.52, 2.20, 0.35),
            }.get(name, (0, 0, 0))
            put(name, local(p, yaw, x, z), yaw, stands(model, p, yaw) + y, on=i + 1)


def headlight(truck, side):
    """Where one of a truck's headlights is on the lot. side 1: the truck's own left."""
    name, _, p, yaw = truck
    s = fleet.spec(name)
    return local(p, yaw, side * s.lamp[0], s.nose)


def crowd(trucks):
    title("Where the crowd can be. y is where the person's own origin goes: under the feet of someone standing,")
    out.append("# and 0.95 m below the surface for someone sitting (what the sitting clips expect).")
    rng = np.random.default_rng(12)
    for i, truck in enumerate(trucks):
        # Seen from the fight, people stand between the last headlight of one truck and the first of the next, never in front of one.
        after = trucks[(i + 1) % len(trucks)]
        a0, a1 = (facing((0, 0), headlight(t, k)) for t, k in ((truck, -1), (after, 1)))
        half = ((a1 - a0) % 360) / 2
        mid, pair = a0 + half, (truck[1], after[1])
        near = float(np.clip(BODY / np.sin(np.radians(half)), 5.45, 5.90))
        if pair == CORNER:  # only behind the cooler
            seat_near(mid, 6.52, rng)
        elif pair in LANES:  # by the trucks' corners, the middle left open
            for k in LANES[pair]:
                seat_near(mid + k * (half - 2.7), 6.35, rng)
                seat_near(mid + k * (half - 2.8), 5.50, rng)
        else:
            near += rng.uniform(0, 0.28)
            seat_near(mid, min(near + 0.66, 6.53), rng)
            if half > 2.5:  # else there is only room for one
                seat_near(mid, near, rng)
    for i, side in ((0, -1), (4, 1), (6, -1), (9, 1), (11, -1), (14, 1), (16, -1), (18, 1)):  # on hoods, beside the lamps' light, legs over the front
        name, a, p, yaw = trucks[i]
        s = fleet.spec(name)
        q = local(p, yaw, side * 0.47, s.nose - 0.20)
        seat("hood", q, facing(q), stands(name, p, yaw) + s.hood_f + 0.012 - SIT)
    for i, sides in (
        (3, (-1, 1)),
        (6, (-1,)),
        (7, (1,)),
        (8, (-1,)),
        (11, (-1, 1)),
        (13, (1,)),
        (15, (-1,)),
        (17, (1,)),
        (18, (-1, 1)),
    ):  # standing in beds, over the cab; none on the trucks before the icehouse, he would hide a neon sign from the fight
        name, a, p, yaw = trucks[i]
        s = fleet.spec(name)
        for k in sides:
            q = local(p, yaw, k * 0.40, s.bed_f - 0.42)
            seat("bed", q, facing(q), stands(name, p, yaw) + s.floor + 0.012)
    for i, x in ((5, -0.2), (12, 0.25)):  # two who climbed onto a cab
        name, a, p, yaw = trucks[i]
        s = fleet.spec(name)
        q = local(p, yaw, x, (s.ws_top + s.roof_r) / 2)
        seat("roof", q, facing(q), stands(name, p, yaw) + s.roof - 0.012)
    for x, z, turn in ((-1.0, 1.5, 0), (-0.3, 1.15, 40), (3.2, 1.6, -15), (4.0, 1.9, -60)):  # by the icehouse doors, dark against the light
        q = house(x, z)
        seat("stand", q, facing(q) + turn)


def seat_near(a, r, rng):
    p = spot(a + rng.uniform(-0.15, 0.15), r + rng.uniform(-0.06, 0.06))
    if all(np.linalg.norm(p - spot(*q[:2])) > 0.55 for q in COOLERS + CHAIRS):
        seat("stand", p, facing(p) + rng.uniform(-14, 14))


def corner(trucks):
    title("Boone's corner")
    c = spot(182.0, 5.45)
    put("cooler_red", c, facing(c) + 2)
    mark("cooler", c, facing(c), float(height(*c)))
    mark("tape", c * (5.45 - 0.90) / 5.45, facing(c) + 180)
    lonnie = c * (5.45 - 0.90) / 5.45
    for name, p, look in (("wyatt", c + (-1.10, 0.80), c), ("ofelia", c + (1.45, 0.95), lonnie)):
        mark(name, p, facing(p, look))
    name, a, p, yaw = trucks[6]
    s = fleet.spec(name)
    mark("bumper", local(p, yaw, 0.0, s.bumper_f - 0.075), yaw, stands(name, p, yaw) + s.bumper_y + 0.112)
    mark("corner_boone", (0.25, -4.45), 0)
    mark("corner_lonnie", (-0.28, -3.86), facing((-0.28, -3.86), (0.25, -4.45)))
    mark("corner_truck", (0.0, 4.35), 180)
    mark("boone_start", (0.0, -1.6), 0)
    mark("truck_start", (0.0, 1.6), 180)


def outsiders():
    """The three trucks that aren't part of the ring. Returns where the first and the last stand."""
    story = {}
    title("Strother's truck, tailgate down, just outside the light; Truck's own; Lonnie's water truck")
    a = 110.5
    s = fleet.spec("strother_truck")
    p = spot(a, 18.3)
    y = stands("strother_truck", p, a)
    put("strother_truck", p, a, y)
    put("strother_window", p, a, y)  # the game winds it down an inch and up again
    put("strother_lamp", p, a, y)  # the lamp over the bed, and puts it out when he leaves
    story["strother_truck"] = p, a
    solids.append(("strother_truck", outline("strother_truck", p, a)))
    q = local(p, a, 0.05, s.bed_r - 0.32)
    mark("strother", q, facing(q), y + s.floor - 0.005 - 0.80)
    put("seed_shells", q, a + 30)
    q = local(p, a, 1.55, 0.95)
    mark("driver", q, a + 60, float(height(*q)))
    a = 331.0
    s = fleet.spec("tackett_truck")
    p = spot(a, 18.2)
    y = stands("tackett_truck", p, a - 4)
    put("tackett_truck", p, a - 4, y, tint="0.11,0.13,0.16")
    plates(21, "tackett_truck", p, a - 4)
    solids.append(("tackett_truck", outline("tackett_truck", p, a - 4)))
    q = local(p, a - 4, -0.10, s.bed_r - 0.30)
    mark("payoff_truck", q, facing(q), y + s.floor - 0.005 - 0.75)
    a = 41.0
    s = fleet.spec("water_truck")
    p, yaw = spot(a, 17.6), a + 180 + 8
    y = stands("water_truck", p, yaw)
    put("water_truck", p, yaw, y, tint="0.30,0.37,0.40")
    story["water_truck"] = p, yaw
    plates(22, "water_truck", p, yaw)
    solids.append(("water_truck", outline("water_truck", p, yaw)))
    mark("payoff_boone", local(p, yaw, -0.18, s.bumper_f - 0.05), yaw, y)
    q = local(p, yaw, 1.13, s.nose - 0.42)
    mark("payoff_lonnie", q, facing(q, local(p, yaw, 0.0, s.nose - 0.50)), y)
    return story


def building():
    title("The Flare Stack Icehouse")
    c, yaw = spot(*HOUSE), HOUSE[0] + 180
    put("icehouse", c, yaw, 0.0)
    solids.append(("icehouse", [np.array([house(x, z) for x, z in ((-7.5, -8.5), (7.5, -8.5), (7.5, 0.05), (-7.5, 0.05))])]))
    p = house(-3.1, -0.55)
    h = icehouse.H + 0.10 + 0.52 * (0.75 + 0.55) / (0.75 + icehouse.D + 0.2)
    mark("kid", p, yaw + 118, h)


def stones():
    """Loose rock: small in the fight circle, bigger outside it, the biggest by the berm. The game scatters the pebbles itself."""
    rng = np.random.default_rng(31)
    for count, near, far_, odds, small, big in (
        (34, 1.6, 5.2, (0.80, 0.20, 0.0), 0.50, 0.85),
        (18, 5.2, 6.4, (0.60, 0.40, 0.0), 0.70, 1.15),
        (72, 6.4, 17.0, (0.45, 0.40, 0.15), 0.70, 1.20),
        (55, 17.4, 19.6, (0.15, 0.45, 0.40), 0.70, 1.20),
    ):
        for _ in range(count):
            kind = 1 + rng.choice(3, p=odds)
            put("rock_%d" % kind, spot(rng.uniform(0, 360), rng.uniform(near, far_)), rng.uniform(0, 360), scale=n(rng.uniform(small, big)))


def clutter(trucks):
    title("Things left lying about")
    put("phone_cup", spot(158.5, 5.15), 158.5)
    put("spare_tire", spot(270.0, 9.2), 30)
    for a, r, turn in COOLERS:
        drop(props.cooler("", "blue"), spot(a, r), a + turn)
    for a, r, turn in CHAIRS:
        drop(props.folding_chair(""), spot(a, r), a + turn)
    rng = np.random.default_rng(21)
    drinks = [
        props.bottles("", "label_a"),
        props.can("", "can_a"),
        props.bottles("", "label_b", "green_glass"),
        props.can("", "can_b"),
        props.bottles("", "label_a", lying=True),
        props.can("", "can_b", crushed=True),
    ]
    for i in range(20):
        a, r = rng.uniform(0, 360), rng.uniform(5.3, 7.2)
        if min(abs((a - t[1] + 180) % 360 - 180) for t in trucks) < 4.5 and r > 6.6:
            continue
        drop(drinks[(0, 1, 2, 3, 4, 5, 4, 5)[i % 8]], spot(a, r), rng.uniform(0, 360))
    dropped(rng)
    for i, x in ((0, 0.45), (10, -0.5)):  # hard hats on hoods, up by the windshield
        model, _, p, yaw = trucks[i]
        s = fleet.spec(model)
        on_hood = stands(model, p, yaw) + lerp(s.hood_c, s.hood_f, 0.22) + 0.005
        drop(props.hard_hat(""), local(p, yaw, x, s.cowl + 0.30), yaw + 25, on_hood, i + 1)
    for i in (6, 16):  # gloves over a mirror
        model, _, p, yaw = trucks[i]
        s = fleet.spec(model)
        drop(
            props.gloves(""),
            local(p, yaw, max(x for _, x in s.flank) + 0.13, s.door_f - 0.17),
            yaw + 80,
            stands(model, p, yaw) + s.belt + 0.265,
            i + 1,
        )


def dropped(rng):
    """Flat and small: some of it inside the circle, where the camera lies on the ground beside two men."""
    ends = [litter.cigarette_end(k) for k in range(4)]
    caps = [litter.bottle_cap(c, u) for c, u in (("tin_red", False), ("cap", True), ("tin_blue", False), ("cap", False))]
    anywhere = lambda near, far_: spot(rng.uniform(0, 360), near + (far_ - near) * rng.random() ** 0.7)
    for i in range(34):
        drop(ends[i % 4], anywhere(0.9, 6.6), rng.uniform(0, 360))
    for i in range(14):
        drop(caps[i % 4], anywhere(1.5, 6.6), rng.uniform(0, 360))
    for i in range(6):
        drop(litter.nut(), anywhere(2.0, 6.5), rng.uniform(0, 360))
    for art, seed_, a, r, turn in (
        ("can_a", 1, 128.0, 2.75, 40),
        ("can_b", 2, 305.0, 3.3, 200),
        ("can_b", 3, 38.0, 4.1, 120),
        ("can_a", 4, 214.0, 4.7, 300),
    ):
        drop(litter.flat_can(art, seed_), spot(a, r), turn)
    for k, (a, r) in enumerate(((176.0, 4.35), (189.0, 5.0), (171.0, 5.2), (3.0, 4.6), (12.0, 5.3))):  # tape at both corners
        drop(litter.tape_strip(k, rng.uniform(0.10, 0.18)), spot(a, r), rng.uniform(0, 360))
    for k, (a, r) in enumerate(((95.0, 4.4), (247.0, 5.6), (331.0, 5.2))):
        drop(litter.paper(k, swatch=("bone", "tape", "bone")[k]), spot(a, r), rng.uniform(0, 360))
    for crushed, a, r in ((0.0, 142.0, 5.6), (0.75, 266.0, 4.9), (0.75, 52.0, 5.7)):
        drop(litter.cup_lying(crushed), spot(a, r), rng.uniform(0, 360))
    drop(litter.snuff_tin("green"), spot(199.0, 5.9), 0)
    drop(litter.broken_bottle(), spot(116.0, 8.6), 0)


def beyond():
    title("Past the trucks: highway, power line, fence, brush and the oilfield")
    a = HOUSE[0]
    along = np.array([np.sin(np.radians(a + 90)), np.cos(np.radians(a + 90))])
    road = horizon.ROAD
    base = spot(a, road)
    put("highway", base, a + 90, -0.05)
    line1 = spot(a, road - 9.5)
    for k in range(-5, 6):
        q = line1 + along * (k * 38.0 + 11)
        put("power_pole" if k in (0, -2, 3) else "power_pole_plain", q, a + 90, -0.05)
        put("pole_span", q, a + 90, -0.05)
    for a0, r0, turn, count in ((190.0, 27.0, 100.0, 5), (300.0, 26.0, 212.0, 4), (142.0, 30.0, 55.0, 2)):  # fence lines
        p = spot(a0, r0)
        d = np.array([np.cos(np.radians(turn)), -np.sin(np.radians(turn))])
        for k in range(count):
            q = p + d * 12.0 * k
            put("fence", q, turn)
    rng = np.random.default_rng(5)
    names = ["creosote_1", "creosote_2", "grass", "grass", "mesquite", "creosote_1", "grass", "creosote_2"]
    placed = 0
    while placed < 120:
        az, r = rng.uniform(0, 360), 21.0 + 70.0 * rng.random() ** 1.6
        p = spot(az, r)
        x, z = p @ along, p @ spot(a, 1.0)
        if z > 14 and abs(x) < 24 or abs(z - road) < 8.5:  # not in the yard or on the highway
            continue
        name = names[placed % len(names)]
        if name == "grass" and r > 40:
            name = "creosote_2"
        t = rng.uniform(0.75, 1.1)
        put(name, p, rng.uniform(0, 360), scale=n(rng.uniform(0.75, 1.25)), tint="%.2f,%.2f,%.2f" % (t, t * 0.98, t * 0.92))
        placed += 1
    for az, r in ((201.0, 16.2), (246.0, 19.5), (318.0, 17.6), (131.0, 17.2)):
        put("tumbleweed", spot(az, r), rng.uniform(0, 360), scale=n(rng.uniform(0.8, 1.15)))
    for az, r in (
        (168, 15.6),
        (199, 15.2),
        (215, 16.4),
        (251, 15.8),
        (268, 16.8),
        (286, 15.2),
        (303, 16.2),
        (320, 15.3),
        (355, 16.4),
        (13, 15.8),
        (30, 16.6),
        (133, 15.4),
        (150, 16.0),
    ):
        put("grass", spot(az, r), rng.uniform(0, 360), scale=n(rng.uniform(0.8, 1.3)))
    put("horizon", (0, 0), 0, 0)
    put("horizon_lamps", (0, 0), 0, 0)  # by themselves: the game puts them out by day
    put("tower_lamps", spot(*horizon.TOWER[:2]), 0, 0)  # and these blink
    for s in (1, -1):  # where they come from; the game drives them along the highway
        put("far_car", base - along * (s * 200) + spot(a, 1.85 * s), a + 90 * s, 0.10)
    for az, r, turn in horizon.PUMPS:  # the game makes the first one nod
        put("oil_pump", spot(az, r), turn, 0)
        for part, (y, z) in (("pump_beam", far.PIVOT), ("pump_arms", np.add(far.PIVOT, far.TAIL)), ("pump_crank", far.SHAFT)):
            put(part, local(spot(az, r), turn, 0, z), turn, float(y))
    put("tank_battery", spot(*horizon.TANKS), horizon.TANKS[0] + 160, 0)
    put("flare_stack", spot(*FLARE), 20, 0)
    f = spot(*FLARE)
    line("flare", f[0], far.FLARE_TOP, f[1])


def lights(story, trucks):
    title("Small lights without shadows, the most important first (the renderer takes sixteen)")

    def glow(x, y, z, colour, radius):
        p = house(x, z)
        line("glow", p[0], y, p[1], *[float(c) for c in colour], float(radius))

    colours = {
        "neon_red": (2.6, 0.20, 0.08),
        "neon_blue": (0.16, 0.45, 2.6),
        "neon_white": (1.3, 1.4, 1.6),
        "neon_green": (0.14, 1.5, 0.40),
        "neon_amber": (3.4, 1.15, 0.18),
    }
    glow(-0.6, 3.0, -4.2, (62, 62, 52), 9.5)  # the strip lights in the room
    for c, w in icehouse.DOORS:  # and what comes out of the doors
        glow(c, 2.2, 1.0, (3.4, 3.3, 2.7), 8)
    for x, y, z, colour in icehouse.NEON:
        glow(x, y, z + 0.25, colours[colour], 6)
    for name, x, z, up, colour, radius in (
        ("strother_truck", 0.0, -1.00, 1.70, (2.6, 2.0, 1.25), 4.5),  # the lamp over the back window
        ("water_truck", 0.32, 0.95, 1.62, (2.1, 1.55, 0.88), 3.8),  # the work lamp clamped to the roof
    ):
        p, yaw = story[name]
        q = local(p, yaw, x, z)
        line("glow", q[0], stands(name, p, yaw) + up, q[1], *colour, radius)
    for x in (-2.6, 1.5):
        glow(x, icehouse.SIGN_Y + 0.55, 1.25, (2.6, 1.9, 1.1), 4.5)
    glow(-5.9, 2.35, 0.45, (1.2, 0.82, 0.40), 4)
    glow(-3.2, 3.60, 1.1, (1.3, 0.90, 0.45), 5.5)
    glow(5.0, 3.60, 1.1, (1.3, 0.90, 0.45), 5.5)
    name, _, p, yaw = trucks[LIT_CAB]
    x, y, z = fleet.roof_lamp(name)
    q = local(p, yaw, x, z)
    line("glow", q[0], stands(name, p, yaw) + y - 0.07, q[1], 1.9, 1.35, 0.72, 1.7)


# ---------------------------------------------------------------- rules the layout has to keep
def check(trucks):
    bad = []
    for i, (na, a) in enumerate(solids):
        for nb, b in solids[i + 1 :]:
            d = min(apart(p, q) for p in a for q in b)
            if d < 0.12:
                bad.append("%s and %s are %.2f m apart" % (na, nb, d))
    for kind, p in seats:
        r = np.hypot(*p)
        if kind == "stand" and r < 9 and not 5.2 <= r <= 6.6:
            bad.append("someone stands %.2f m from the middle" % r)
        for truck in trucks if kind == "stand" else ():  # both headlights must be seen from the fight, and the game's light, between the two, must reach it
            for k, room in ((1, 0.21), (-1, 0.21), (0, 0.42)):
                l = headlight(truck, k)
                along = np.clip(np.dot(p, l) / np.dot(l, l), 0, 1)
                if r < np.hypot(*l) and np.linalg.norm(p - l * along) < room:
                    bad.append("a seat at %.1f,%.1f blocks %s %g" % (*p, truck[0], truck[1]))
    for i, (ka, p) in enumerate(seats):
        for kb, q in seats[i + 1 :]:
            if np.linalg.norm(p - q) < 0.42 and ka == kb:
                bad.append("two people share %.1f,%.1f" % tuple(p))
    return bad


def build():
    for q in (out, seats, solids, *loose.values()):
        q.clear()
    out.extend(
        [
            "# The back lot of the Flare Stack Icehouse. Written by tools/env/scene.py: change that, not this.",
            "# +Z is where Truck starts, -Z is Boone's side, +X is the icehouse. Metres, yaw in degrees.",
        ]
    )
    title("Models")
    from build import MODELS

    for name in [*MODELS, *loose]:
        line("mesh", name, name + ".dfm")
    title("Left headlight of each pickup, in its own space")
    for name in fleet.SPECS:
        s = fleet.spec(name)
        line("lamp", name, s.lamp[0], s.lamp[1], s.nose - 0.01)
    title("The ground")
    line("put", "ground", 0, 0, 0, 0)
    line("put", "tracks", 0, 0, 0, 0, "tint=0.643,0.643,0.643")
    line("put", "desert", 0, 0, 0, 0)
    line("put", "worn", 0, 0, 0, 0)
    line("put", "wet", 0, 0, 0, 0)
    title("Number plates, door signs, cans, chairs and all the litter, in two meshes. The second leaves with the first truck")
    line("put", "left_behind", 0, 0, 0, 0)
    line("put", "gone_later", 0, 0, 0, 0, "on=1")
    title("Loose rock")
    stones()
    trucks = ring()
    cargo(trucks)
    crowd(trucks)
    corner(trucks)
    story = outsiders()
    building()
    clutter(trucks)
    beyond()
    lights(story, trucks)
    for name, things in loose.items():
        for model in {id(q[0]): q[0] for q in things}.values():  # each kind once: nobody sees its underside
            model.trim(around(model, (0.3, 1.0, 3.0), (0.1, 0.5, 1.6)))
        gather(name, things).save()
    bad = check(trucks)
    path = os.path.join(OUT, "scene.txt")
    with open(path + ".tmp", "w") as f:
        f.write("\n".join(out) + "\n")
    os.replace(path + ".tmp", path)
    print("scene.txt: %d trucks, %d seats, %d lines%s" % (len(trucks), len(seats), len(out), "".join("\n  CHECK: " + b for b in bad)))
