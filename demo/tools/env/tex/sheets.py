"""The two shared sheets: everything with words on it (signs.jpg) and the swatches and labels of small things (props.jpg).
Where each piece sits is written in place/atlas.py. Every name, brand and phone number is made up.
"""

from place.atlas import CELLS, GRID, PIECES, SIGNS
from tex.canvas import *

RUST, MUD = srgb(112, 62, 34), srgb(176, 156, 126)
WHITE, BLACK, RED, CREAM = srgb(226, 222, 210), srgb(26, 25, 24), srgb(168, 34, 26), srgb(222, 206, 166)


class Board:
    """One sign while it is being painted. Sizes in pixels."""

    def __init__(self, name, back, seed):
        x0, y0, x1, y1 = SIGNS[name]
        self.w, self.h, self.size, self.seed = x1 - x0, y1 - y0, (y1 - y0, x1 - x0), seed
        self.at = (slice(y0, y1), slice(x0, x1))
        self.c = np.ones(self.size + (3,), np.float32) * back
        self.rough = np.full(self.size, 0.55, np.float32)

    def put(self, mask, colour, k=1.0):
        self.c = mix(self.c, colour, clamp(mask * k))
        return self

    def words(self, t, font, px, x, y, colour, **o):
        return self.put(text(self.size, t, font, px, x, y, **{"fit": 2 * min(x, self.w - x) * 0.84, **o}), colour)

    def border(self, colour, inset, line, r=0):
        return self.put(frame(self.size, inset, inset, self.w - inset, self.h - inset, r, line), colour)

    def worn(self, dirt=0.35, chips=0.0, under=RUST, fade=0.0, runs=0.3):
        """Sun, dust, water and time."""
        s, n = self.seed * 11, self.size
        big = max(1, self.w // 90), max(1, self.h // 90)
        cloud = noise(n, (big[1], big[0]), s, 5, 0.65)
        if fade:
            l = np.mean(self.c, -1, keepdims=True)
            self.c = mix(self.c, l * 0.5 + self.c * 0.5 + 0.06, fade * (0.5 + 0.7 * cloud))
        water = clamp(noise(n, (2, max(4, self.w // 9)), s + 1, 3) * 2 - 0.9)
        self.c = self.c * (1 - 0.5 * runs * water)[..., None]
        if chips:
            edge = 1 - frame(n, 9, 9, self.w - 9, self.h - 9, 6)
            gone = step(
                0.86 - 0.10 * chips,
                0.91 - 0.10 * chips,
                noise(n, (max(2, self.h // 26), max(2, self.w // 26)), s + 2, 5, 0.75) + 0.30 * (cloud - 0.5) + 0.12 * blur(edge, 5),
            )
            self.c = mix(self.c, under * (0.7 + 0.6 * cloud)[..., None], gone)
            self.rough = np.maximum(self.rough, 0.85 * gone)
        dust = clamp(dirt * (0.35 + 0.9 * cloud) + 0.6 * dirt * specks(n, 0.004, 1.1, s + 3))
        self.c = mix(self.c, MUD * 0.9, dust * 0.55)
        self.rough = clamp(self.rough + 0.4 * dust)
        return self


# ---------------------------------------------------------------- number plates
NAVY, INK, OXBLOOD = srgb(22, 32, 74), srgb(24, 24, 26), srgb(82, 20, 18)
PLATES = (  # number, what it is for, colour, how dirty
    ("TKR 4091", "ROCK AND OIL", NAVY, 0.35),
    ("HB9 2716", "WORK TRUCK", INK, 0.75),
    ("WLP 7753", "ROCK AND OIL", NAVY, 0.20),
    ("DR4 1938", "FARM TRUCK", OXBLOOD, 0.60),
    ("KMV 3305", "ROCK AND OIL", NAVY, 0.50),
    ("RBT 6142", "WORK TRUCK", INK, 0.30),
    ("GNK 8870", "ROCK AND OIL", NAVY, 0.85),
    ("PDL 1526", "FARM TRUCK", OXBLOOD, 0.40),
    ("JSW 4417", "ROCK AND OIL", NAVY, 0.25),
    ("FYH 9083", "WORK TRUCK", INK, 0.65),
    ("CXR 2269", "ROCK AND OIL", NAVY, 0.45),
    ("MVT 5734", "FARM TRUCK", OXBLOOD, 0.90),
    ("BND 5520", "ROCK AND OIL", NAVY, 0.55),
    ("HC2 4075", "WORK TRUCK", INK, 0.35),
    ("LHM 6618", "ROCK AND OIL", NAVY, 0.70),
    ("DT7 8316", "FARM TRUCK", OXBLOOD, 0.45),
    ("QTZ 3847", "ROCK AND OIL", NAVY, 0.30),
    ("VRN 1183", "WORK TRUCK", INK, 0.55),
    ("ZKR 7291", "ROCK AND OIL", NAVY, 0.65),
    ("DN3 2904", "FARM TRUCK", OXBLOOD, 0.35),
    ("SGL 9942", "ROCK AND OIL", NAVY, 0.15),  # Strother's
    ("CWB 6057", "WORK TRUCK", INK, 0.50),  # Truck's own
    ("PHG 4463", "WORK TRUCK", INK, 0.80),  # the water truck
)


def number_plate(i):
    code, note, ink, dirt = PLATES[i]
    b = Board("plate_%d" % i, srgb(214, 214, 206), 60 + i)
    b.border(ink, 5, 3.5, 11).words("SORREL COUNTY", "slab", 11.5, 128, 20, ink, wide=1.15, spacing=1.5)
    b.words(code, "narrow", 48, 128, 70, ink, spacing=3).words(note, "narrow", 10, 128, 113, ink, spacing=1.5)
    for x in (39, 217):  # the bolt holes
        b.put(frame(b.size, x - 7, 9, x + 7, 15, 3), INK)
    return b.worn(dirt, 0.10 * dirt, RUST, 0.1, 0.25)


# ---------------------------------------------------------------- the signs
def flame(size, x, y, h):
    """The house mark: a flame leaning in the wind on a thin pipe."""
    p = np.array(
        [
            (0.00, 0.00),
            (-0.20, 0.16),
            (-0.24, 0.36),
            (-0.10, 0.62),
            (0.06, 0.76),
            (0.10, 1.00),
            (0.24, 0.80),
            (0.30, 0.62),
            (0.44, 0.70),
            (0.38, 0.44),
            (0.30, 0.18),
            (0.12, 0.02),
        ]
    )
    t = np.linspace(0, len(p), 90, endpoint=False)
    k = lambda i: p[np.asarray(i).astype(int) % len(p)]
    f = (t % 1)[:, None]
    a, b, c, d = (k(np.floor(t) + i) for i in (-1, 0, 1, 2))
    q = 0.5 * (2 * b + (c - a) * f + (2 * a - 5 * b + 4 * c - d) * f**2 + (3 * b - a - 3 * c + d) * f**3)
    return shape(size, [(x + u * h, y - v * h) for u, v in q])


def signs():
    n = 2048
    boards = []

    b = Board("flare_stack", CREAM, 1)  # painted by hand on boards, long ago
    red, navy = srgb(176, 44, 24), srgb(32, 44, 70)
    b.border(navy, 14, 9, 10).border(red, 32, 5, 6)
    for dx, col in ((7, navy), (0, red)):
        b.words("FLARE STACK", "west", 176, 1030 + dx, 158 + dx, col, spacing=4, fit=1390)
    b.words("ICEHOUSE", "west", 82, 1030, 318, navy, spacing=26)
    for x in (480, 1580):
        b.put(frame(b.size, x - 150, 313, x + 150, 322, 3), red)
    b.put(frame(b.size, 192, 268, 208, 372, 2), navy)
    b.put(flame(b.size, 190, 270, 215), red).put(flame(b.size, 194, 262, 140), srgb(236, 146, 34)).put(
        flame(b.size, 198, 256, 74), srgb(248, 214, 120)
    )
    b.words("BEER", "slab", 54, 1892, 120, navy, fit=200).words("ICE", "slab", 54, 1892, 200, red, fit=200).words(
        "GRUB", "slab", 54, 1892, 280, navy, fit=200
    )
    seams = sum(np.exp(-(((np.arange(b.h) - y) / 1.6) ** 2)) for y in (100, 200, 300))[:, None] * np.ones((1, b.w))
    boards.append(b.worn(0.30, 0.55, srgb(132, 118, 100), 0.45, 0.45).put(seams, BLACK, 0.7))

    b = Board("ice_front", WHITE, 2)
    blue = srgb(28, 78, 150)
    b.put(frame(b.size, 0, 0, 640, 640), srgb(208, 222, 232)).words("ICE", "slab", 250, 320, 290, blue)
    b.words("10 LB BAG", "narrow", 62, 320, 500, RED, wide=1.1, spacing=3).words("PAY INSIDE", "narrow", 40, 320, 575, blue, spacing=4)
    boards.append(b.worn(0.35, 0.10, RUST, 0.25, 0.4))

    b = Board("ice_head", blue, 3)
    b.words("ICE", "slab", 150, 512, 123, WHITE, spacing=30)
    for x in (190, 834):
        for a in range(6):  # a snowflake
            q = np.radians(a * 60)
            d, e = np.array([np.cos(q), np.sin(q)]), np.array([-np.sin(q), np.cos(q)])
            c0 = np.array([x, 123.0])
            b.put(shape(b.size, [c0 + e * 5, c0 + d * 80 + e * 5, c0 + d * 80 - e * 5, c0 - e * 5]), WHITE)
            for s in (1, -1):
                f = d * 0.6 + e * 0.8 * s
                g = np.array([-f[1], f[0]])
                p = c0 + d * 46
                b.put(shape(b.size, [p + g * 4, p + f * 30 + g * 4, p + f * 30 - g * 4, p - g * 4]), WHITE)
    boards.append(b.worn(0.30, 0.15, RUST, 0.35, 0.3))

    b = Board("propane", WHITE, 4)
    b.border(RED, 8, 8, 10).words("PROPANE", "slab", 74, 256, 78, RED).words("EXCHANGE ONLY", "narrow", 44, 256, 146, BLACK, spacing=4).words(
        "NO SMOKING WITHIN 25 FEET", "narrow", 30, 256, 204, BLACK, spacing=2
    )
    boards.append(b.worn(0.35, 0.25, RUST, 0.2))

    b = Board("road_name", srgb(12, 84, 58), 5)
    b.border(WHITE, 12, 9, 30)
    for y, name, miles in ((128, "Saltcedar", "4"), (262, "Caliche Flats", "11")):
        b.words(name, "road", 78, 60, y, WHITE, anchor="lm", weight=700, fit=720).words(
            miles, "road", 78, 836, y, WHITE, anchor="rm", weight=700, fit=200
        )
    boards.append(b.worn(0.30, 0.05, srgb(150, 150, 145), 0.2, 0.2))

    b = Board("route", BLACK, 6)
    y, x = (np.mgrid[0 : b.h, 0 : b.w] + 0.5) / b.w
    half = 0.40 + 0.045 * np.sin((y - 0.12) * 6.2) - 0.55 * np.maximum(y - 0.62, 0) ** 1.25 * 2.0  # a plain shield
    top = 0.10 + 0.05 * np.abs(np.cos((x - 0.5) * 9))
    shield = step(0.004, -0.004, np.abs(x - 0.5) - half) * step(-0.004, 0.004, y - top) * step(0.95, 0.94, y)
    b.put(shield, WHITE).words("285", "road", 104, 160, 172, BLACK, weight=700)
    boards.append(b.worn(0.35, 0.10, srgb(150, 150, 145), 0.1, 0.2))

    b = Board("beer_banner", srgb(20, 52, 128), 7)
    b.put(frame(b.size, 0, 118, 512, 192), RED).words("Lone Mesa", "script", 84, 256, 62, WHITE).words(
        "$2 TALLBOYS", "slab", 40, 256, 156, WHITE, spacing=2
    )
    boards.append(b.worn(0.30, 0.0, RUST, 0.35, 0.3))

    b = Board("no_parking", WHITE, 8)
    b.border(RED, 8, 7, 8)
    for i, t in enumerate(("NO GLASS", "NO TABS", "NO WHINING")):
        b.words(t, "narrow", 48, 128, 62 + i * 66, (RED, BLACK, RED)[i], wide=1.0, spacing=2)
    b.words("- the management", "marker", 19, 128, 270, BLACK)
    boards.append(b.worn(0.30, 0.30, RUST, 0.2))

    b = Board("cash_only", srgb(226, 190, 70), 9)
    b.words("CASH", "slab", 62, 128, 66, BLACK).words("ONLY", "slab", 52, 128, 134, BLACK)
    boards.append(b.worn(0.25, 0.10, srgb(190, 180, 160), 0.2))

    b = Board("menu", srgb(24, 26, 25), 10)
    b.border(srgb(120, 84, 52), 0, 18, 0).words("GRUB", "west", 44, 192, 58, CREAM)
    for i, (what, cost) in enumerate(
        (("brisket plate", "12"), ("sausage wrap", "6"), ("chili pie", "5"), ("burger", "8"), ("jalapenos", "1"), ("pickled egg", "1"))
    ):
        b.words(what, "marker", 25, 38, 130 + i * 50, WHITE, anchor="lm", fit=260).words(
            cost, "marker", 25, 346, 130 + i * 50, srgb(236, 180, 60), anchor="rm", fit=80
        )
    b.words("ask Ofelia", "marker", 22, 192, 458, srgb(220, 120, 100))
    boards.append(b.worn(0.25, 0.0, RUST, 0.15, 0.1))

    for name, back, ink, lines, seed in (
        (
            "door_strother",
            srgb(18, 19, 22),
            srgb(196, 178, 128),
            (("STROTHER", "slab", 58, 62), ("WELL SERVICES", "narrow", 44, 118), ("SORREL COUNTY, TEXAS   432-555-0142", "narrow", 21, 164)),
            11,
        ),
        (
            "door_roustabout",
            srgb(224, 222, 212),
            srgb(150, 30, 24),
            (("TRES PIEDRAS", "slab", 48, 58), ("ROUSTABOUT CREWS", "narrow", 42, 114), ("24 HOURS   432-555-0168", "narrow", 24, 162)),
            12,
        ),
        (
            "door_water",
            srgb(218, 220, 214),
            srgb(24, 74, 122),
            (("PRUITT WATER", "west", 44, 62), ("WE HAUL IT", "marker", 38, 116), ("432-555-0117", "narrow", 30, 163)),
            13,
        ),
    ):
        b = Board(name, back, seed)
        b.border(ink, 8, 4, 12)
        for t, font, px, y in lines:
            b.words(t, font, px, 256, y, ink, spacing=2)
        clean = name == "door_strother"
        boards.append(b.worn(0.05 if clean else 0.45, 0.0 if clean else 0.10, srgb(170, 170, 165), 0.0 if clean else 0.25, 0.0 if clean else 0.3))

    for name, back, ring, word, small, seed in (
        ("beer_red", srgb(150, 26, 20), srgb(232, 190, 84), "Rio Polvo", "CERVEZA DEL DESIERTO", 14),
        ("beer_blue", srgb(20, 50, 118), srgb(226, 226, 220), "Lone Mesa", "WEST TEXAS LAGER", 15),
    ):
        b = Board(name, BLACK, seed)
        y, x = (np.mgrid[0 : b.h, 0 : b.w] + 0.5) / b.w * 2 - 1
        r = np.hypot(x, y)
        b.put(step(0.985, 0.970, r), back).put(step(0.02, 0.012, np.abs(r - 0.90)), ring).put(step(0.012, 0.006, np.abs(r - 0.60)), ring)
        if name == "beer_blue":  # the flat-topped hill
            b.put(shape(b.size, [(82, 176), (110, 140), (124, 98), (196, 98), (208, 138), (240, 176)]) * step(0.6, 0.59, r), srgb(206, 110, 60))
        else:
            sun = np.hypot(x, y + 0.24)
            b.put(step(0.20, 0.19, sun), ring)
        b.words(word, "script", 66, 160, 196, WHITE, fit=236)
        for i, ch in enumerate(small):  # words round the rim
            a = np.radians(-90 + (i - (len(small) - 1) / 2) * (170 / len(small)))
            b.words(ch, "narrow", 24, 160 + 0.75 * 160 * np.cos(a), 160 + 0.75 * 160 * np.sin(a), WHITE, turn=-np.degrees(a) - 90)
        b.rough[:] = 0.35
        boards.append(b.worn(0.25, 0.30, RUST, 0.15, 0.2))

    b = Board("clock", srgb(230, 226, 210), 16)
    y, x = (np.mgrid[0 : b.h, 0 : b.w] + 0.5) / b.w * 2 - 1
    r, a = np.hypot(x, y), np.degrees(np.arctan2(x, -y)) % 360
    b.put(step(0.90, 0.92, r), BLACK).put(step(0.012, 0.004, np.abs((a + 15) % 30 - 15) * r / 57) * step(0.76, 0.78, r) * step(0.88, 0.86, r), BLACK)
    for angle, length, w in ((348, 0.50, 0.040), (240, 0.72, 0.025)):  # twenty to midnight
        q = np.radians(angle)
        along, off = x * np.sin(q) - y * np.cos(q), np.abs(x * np.cos(q) + y * np.sin(q))
        b.put(step(w, w * 0.7, off) * (along > -0.08) * (along < length), BLACK)
    b.words("LONE MESA", "narrow", 26, 128, 168, RED, spacing=2)
    boards.append(b.worn(0.15, 0.0, RUST, 0.0, 0.0))

    b = Board("gas_meter", srgb(196, 198, 194), 17)
    for x in (34, 64, 94):
        y0, x0 = np.mgrid[0:128, 0:128] + 0.5
        d = np.hypot(x0 - x, y0 - 44)
        b.put(step(14, 13, d), WHITE).put(step(1.6, 0.8, np.abs(d - 13)), BLACK)
        b.put(shape(b.size, [(x - 1.5, 44), (x + 1.5, 44), (x + 8 - x % 7, 34)]), BLACK)
    b.words("CU FT", "narrow", 16, 64, 88, BLACK)
    boards.append(b.worn(0.4, 0.1))

    b = Board("high_voltage", srgb(228, 196, 40), 18)
    b.put(frame(b.size, 0, 0, 128, 40), RED).words("DANGER", "slab", 20, 64, 20, WHITE).words("HIGH", "narrow", 27, 64, 64, BLACK, spacing=2).words(
        "VOLTAGE", "narrow", 27, 64, 98, BLACK, spacing=1
    )
    boards.append(b.worn(0.4, 0.2, RUST, 0.3))

    boards.append(Board("post", srgb(136, 134, 126), 20).worn(0.45, 0.25))  # the back of a road sign and its posts
    boards += [number_plate(i) for i in range(len(PLATES))]
    c, rough = np.full((n, n, 3), 0.05, np.float32), np.full((n, n), 0.7, np.float32)
    for b in boards:
        c[b.at], rough[b.at] = b.c, b.rough
    save_color("signs", c, 81)
    save_orm("signs", 1.0, rough, 0.0, 84, half=True)


# ---------------------------------------------------------------- swatches and labels
def swatch(colour, seed, kind):
    """A square of one material, 256 pixels: scuffed plastic, metal, wood, leather."""
    s = 256
    c = np.ones((s, s, 3), np.float32) * colour
    rough, metal = np.full((s, s), 0.5, np.float32), np.zeros((s, s), np.float32)
    cloud = noise(s, 4, seed, 5, 0.6)
    if kind == "plastic":
        scratch = clamp(streaks(s, 160, 26, 0.0, seed + 1, 0, 80) * 0.6 + streaks(s, 9, 70, 0.4, seed + 2, 10, 40))
        scratch *= step(0.42, 0.66, noise(s, 5, seed + 3, 3))  # scuffed where it rubs, not everywhere
        c = mix(c * (0.90 + 0.16 * cloud)[..., None], np.mean(c, -1, keepdims=True) * 0.5 + 0.5 * c + 0.10, scratch * 0.5)
        rough = 0.42 + 0.25 * cloud + 0.3 * scratch
    elif kind == "metal":
        rust = step(0.70, 0.84, noise(s, 9, seed + 1, 5, 0.75))
        c = mix(c * (0.85 + 0.25 * cloud)[..., None], RUST, rust * 0.8)
        c = c * (1 - 0.25 * streaks(s, 200, 60, 0.0, seed + 2, 0, 60))[..., None]
        rough, metal = 0.34 + 0.2 * cloud + 0.45 * rust, 1 - rust
    elif kind == "enamel":  # painted steel, chipped down to the metal
        chip = step(0.71, 0.75, noise(s, 14, seed + 1, 5, 0.75)) + 0.7 * step(0.6, 0.9, streaks(s, 26, 50, 0.3, seed + 2, 0, 60))
        c = mix(c * (0.86 + 0.22 * cloud)[..., None], srgb(132, 124, 112), clamp(chip))
        rough, metal = 0.40 + 0.22 * cloud, clamp(chip) * 0.8
    elif kind == "bright":
        rough, metal = 0.16 + 0.14 * cloud + 0.2 * streaks(s, 160, 60, 0.0, seed, 0, 60), np.ones((s, s))
    elif kind == "glass":
        c = c * (0.7 + 0.6 * cloud)[..., None]
        rough = 0.10 + 0.25 * step(0.5, 0.8, cloud)
    elif kind == "wood":
        g = noise((s, s), (90, 4), seed, 3, 0.7)
        c = c * (0.6 + 0.8 * g)[..., None]
        rough[:] = 0.85
    elif kind == "leather":
        crease = step(1.2, 0.2, cells(s, 2600, seed)[0])
        c = c * (0.70 + 0.55 * cloud)[..., None] * (1 - 0.22 * crease)[..., None]
        c = mix(c, c * 0.28, step(0.52, 0.80, noise(s, 5, seed + 1, 4)))  # grease
        rough = 0.62 + 0.22 * cloud
    elif kind == "cloth":
        w = 0.5 + 0.25 * np.sin(np.arange(s) * np.pi / 3)[None, :] + 0.25 * np.sin(np.arange(s) * np.pi / 3)[:, None]
        c = c * (0.7 + 0.35 * w + 0.2 * (cloud - 0.5))[..., None]
        rough[:] = 0.92
    return c, rough, metal


SWATCHES = {
    "red": ((156, 24, 20), "plastic"),
    "blue": ((26, 72, 140), "plastic"),
    "white": ((206, 204, 194), "plastic"),
    "green": ((40, 92, 60), "plastic"),
    "yellow": ((214, 168, 36), "plastic"),
    "orange": ((214, 96, 28), "plastic"),
    "black": ((34, 34, 36), "plastic"),
    "grey": ((128, 130, 128), "plastic"),
    "rust": ((120, 70, 42), "metal"),
    "galv": ((160, 162, 160), "metal"),
    "steel": ((150, 146, 136), "metal"),
    "chrome": ((214, 214, 214), "bright"),
    "alu": ((206, 208, 210), "bright"),
    "brown_glass": ((74, 34, 8), "glass"),
    "green_glass": ((26, 66, 28), "glass"),
    "cap": ((180, 170, 120), "bright"),
    "enamel": ((92, 78, 60), "enamel"),
    "wood_old": ((130, 116, 98), "wood"),
    "leather": ((166, 128, 84), "leather"),
    "denim": ((62, 78, 104), "cloth"),
    "canvas": ((150, 136, 104), "cloth"),
    "rope": ((170, 146, 102), "cloth"),
    "rubber": ((38, 37, 36), "plastic"),
    "foam": ((196, 188, 164), "plastic"),
    "ice": ((190, 208, 216), "glass"),
    "cup": ((166, 22, 20), "plastic"),
    "cork": ((176, 134, 90), "leather"),
    "tin_red": ((146, 32, 24), "metal"),
    "tin_blue": ((36, 70, 116), "metal"),
    "insulator": ((92, 60, 44), "glass"),
    "tape": ((206, 200, 184), "cloth"),
    "bone": ((206, 194, 164), "leather"),
}


def can_art(which):
    size = (256, 512)
    a = Art(size, srgb(196, 199, 202) if which == "can_a" else srgb(214, 178, 82))
    if which == "can_a":  # Lone Mesa: blue hills on silver
        a.put(
            shape(
                size,
                [
                    (0, 256),
                    (0, 170),
                    (40, 164),
                    (58, 124),
                    (130, 124),
                    (148, 160),
                    (250, 172),
                    (268, 140),
                    (330, 140),
                    (344, 170),
                    (430, 160),
                    (512, 170),
                    (512, 256),
                ],
            ),
            srgb(24, 58, 130),
        )
        for x in (128, 384):
            a.words("Lone Mesa", "script", 58, x, 76, srgb(24, 58, 130)).words("LAGER", "narrow", 24, x, 214, WHITE, spacing=5)
    else:  # Rio Polvo: a red river of dust on gold
        yy, xx = np.mgrid[0:256, 0:512]
        a.put(step(26, 22, np.abs(yy - 190 - 16 * np.sin(xx * 2 * np.pi / 256))), srgb(160, 34, 22))
        for x in (128, 384):
            a.words("Rio Polvo", "script", 60, x, 84, srgb(150, 28, 20)).words("CERVEZA", "narrow", 22, x, 134, srgb(80, 40, 20), spacing=5)
    return a.c


class Art(Board):
    def __init__(self, size, back):
        self.size, (self.h, self.w), self.c = size, size, np.ones(size + (3,), np.float32) * back


def label_art(which):
    size = (256, 256)
    if which == "label_a":
        a = Art(size, srgb(226, 220, 200))
        a.put(frame(size, 0, 18, 256, 26) + frame(size, 0, 230, 256, 238), srgb(24, 58, 130)).put(
            shape(size, [(40, 214), (70, 190), (84, 158), (170, 158), (182, 188), (216, 214)]), srgb(190, 96, 52)
        ).words("Lone Mesa", "script", 58, 128, 92, srgb(24, 58, 130))
    elif which == "label_b":
        a = Art(size, srgb(176, 34, 22))
        a.put(frame(size, 0, 60, 256, 196), srgb(230, 204, 130)).words("Rio Polvo", "script", 60, 128, 122, srgb(150, 28, 20)).words(
            "DEL DESIERTO", "narrow", 20, 128, 174, srgb(80, 40, 20), spacing=3
        )
    else:
        a = Art(size, srgb(30, 30, 30))
        a.words("RIG 9", "slab", 60, 128, 128, srgb(220, 190, 90))
    return a.c


def phone_art():
    """What the phone in the cup is playing."""
    size = (256, 256)
    a = Art(size, srgb(12, 14, 22))
    hills = [(24, 128), (24, 112), (70, 84), (104, 100), (150, 70), (232, 106), (232, 128)]
    a.put(frame(size, 24, 24, 232, 128), srgb(196, 92, 44)).put(shape(size, hills), srgb(40, 26, 40))
    a.words("PAYDAY", "slab", 30, 128, 150, WHITE).words("the caliche boys", "narrow", 17, 128, 172, srgb(150, 156, 170))
    a.put(frame(size, 24, 188, 232, 191), srgb(70, 76, 92)).put(frame(size, 24, 188, 150, 191), WHITE)
    a.put(shape(size, [(112, 206), (112, 238), (150, 222)]), WHITE)
    for x in (56, 188):
        a.put(frame(size, x, 214, x + 12, 230), srgb(150, 156, 170))
    return a.c


def note_art(back):
    """A worn banknote of nobody's money: line work, a pumpjack in an oval, a hundred of something."""
    h, w = size = (272, 640)
    ink, paper = srgb(38, 74, 50), srgb(172, 180, 146)
    a = Art(size, paper)
    y, x = np.mgrid[0:h, 0:w] + 0.5
    wave = np.sin(x * 0.16 + 5 * np.sin(y * 0.045)) * np.sin(y * 0.30 + 4 * np.sin(x * 0.028))
    a.put(step(0.35, 0.9, np.abs(wave)), srgb(116, 140, 104), 0.45)
    lace = np.sin((x + y) * 0.42) * np.sin((x - y) * 0.42)
    rim = frame(size, 8, 8, w - 8, h - 8, 6) - frame(size, 40, 34, w - 40, h - 34, 10)
    a.put(rim * step(-0.5, 0.15, lace), ink, 0.95).put(frame(size, 8, 8, w - 8, h - 8, 6, 3) + frame(size, 40, 34, w - 40, h - 34, 10, 2), ink)
    mid = 0.5 if back else 0.36
    r = np.hypot((x - w * mid) / (128 if back else 92), (y - h / 2) / (84 if back else 90))
    a.put(step(1.02, 0.99, r), srgb(150, 164, 128)).put(step(1.02, 0.99, r) * step(0.1, 0.6, np.sin(y * 1.5 + 1.2 * np.sin(x * 0.05))), ink, 0.55)
    a.put(step(0.035, 0.015, np.abs(r - 1.0)), ink)
    cx, cy = w * mid, h / 2 + 46  # the pumpjack
    at = lambda *q: [(cx + u, cy + v) for u, v in q]
    for part in (
        ((-52, 0), (52, 0), (52, 8), (-52, 8)),
        ((-26, 0), (-4, -66), (4, -66), (26, 0), (18, 0), (0, -52), (-18, 0)),
        ((-58, -44), (50, -78), (52, -69), (-56, -35)),
        ((50, -90), (66, -84), (66, -54), (54, -58)),
        ((-66, -34), (-44, -42), (-38, -12), (-60, -6)),
        ((60, -60), (62, -60), (62, 0), (60, 0)),
    ):
        a.put(shape(size, at(*part)) * step(1.0, 0.98, r), srgb(20, 42, 28))
    if back:
        for u in (116, w - 116):
            a.words("100", "slab", 44, u, h / 2, ink)
    else:
        a.words("100", "slab", 66, 460, 116, ink).words("ONE HUNDRED", "narrow", 25, 460, 176, ink, spacing=3, fit=200)
        a.put(frame(size, 362, 198, 558, 201), ink)
    for u, v in ((62, 28), (w - 62, 28), (62, h - 28), (w - 62, h - 28)):
        a.put(frame(size, u - 34, v - 18, u + 34, v + 18, 8), paper).words("100", "slab", 25, u, v, ink)
    # Years in pockets: folds, soft corners, grease.
    fold = sum(np.exp(-(((x - w * k + 3 * np.sin(y * 0.05 + k * 9)) / 2.2) ** 2)) for k in (0.26, 0.5, 0.735)) + np.exp(-(((y - h * 0.5) / 2.0) ** 2))
    cloud, crease = noise(size, (4, 9), 91 + back, 5, 0.65), step(1.6, 0.3, cells(size, 130, 5 + back)[0])
    a.c = mix(a.c, srgb(196, 194, 166), clamp(fold * 0.5 + crease * 0.22)) * (0.62 + 0.62 * cloud)[..., None]
    return mix(a.c, srgb(84, 78, 56), 0.5 * step(0.62, 0.85, noise(size, (3, 6), 71 + back, 4)))


def edge_art():
    """The side of a stack of notes."""
    y, x = np.mgrid[0:64, 0:640] + 0.5
    k = noise((64, 640), (40, 3), 12, 2, 0.8)
    c = np.ones((64, 640, 3), np.float32) * srgb(150, 154, 124)
    return c * (0.25 + 0.95 * k * (0.7 + 0.3 * np.sin(y * 1.9)))[..., None]


def call_art():
    """A phone with somebody on the line."""
    size = (272, 128)
    a = Art(size, srgb(20, 26, 40))
    y = np.mgrid[0:272, 0:128][0] / 272
    a.c *= (1.3 - 0.7 * y)[..., None]
    a.words("HOME", "road", 17, 64, 44, WHITE, weight=600).words("04:12", "road", 11, 64, 68, srgb(150, 160, 176), weight=500)
    yy, xx = np.mgrid[0:272, 0:128] + 0.5
    for u in (30, 64, 98):
        for v in (128, 160):
            a.put(step(12, 11, np.hypot(xx - u, yy - v)), srgb(70, 80, 100))
    return a.put(step(16, 15, np.hypot(xx - 64, yy - 222)), srgb(214, 44, 34)).c


def case_art():
    """The back of a phone case after a few years on a rig."""
    size = (272, 128)
    a = Art(size, srgb(30, 31, 34))
    a.put(frame(size, 12, 12, 56, 58, 8), srgb(10, 10, 12)).put(frame(size, 20, 20, 34, 34, 7) + frame(size, 20, 38, 34, 52, 7), srgb(44, 48, 60))
    rim = 1 - frame(size, 7, 7, size[1] - 7, size[0] - 7, 14)
    scuff = 0.6 * clamp(streaks(size, 26, 30, 0.3, 4, 20, 70)) + step(0.62, 0.80, noise(size, (9, 5), 5, 5, 0.7) * (0.8 + 0.4 * blur(rim, 4)))
    a.c = mix(a.c, srgb(92, 91, 88), 0.40 * clamp(scuff))
    return a.c


def felt_art():
    """Pool table cloth: worn pale where the cue ball breaks, chalk dust along the way."""
    size = (256, 256)
    worn = noise(size, (3, 3), 71, 4, 0.6)
    c = mix(srgb(26, 98, 70), srgb(58, 118, 92), step(0.45, 0.85, worn)) * (1 + 0.10 * grain(size, 0.8, 72))[..., None]
    return mix(c, srgb(120, 140, 150), 0.25 * specks(size, 0.004, 1.2, 73))


def dumpster_art(size):
    """Green paint on steel that a truck picks up twice a week: scraped to rust, streaked by whatever leaked."""
    h, w = size
    cloud = noise(size, (4, 9), 81, 5, 0.6)
    c = mix(srgb(46, 84, 62), srgb(74, 108, 84), cloud)
    scraped = step(0.66, 0.72, noise(size, (10, 24), 82, 5, 0.75)) + 0.8 * step(0.35, 0.8, streaks(size, 40, 120, 0.15, 83, 0, 70))
    c = mix(c, RUST * 0.9, clamp(scraped))
    runs = clamp(noise(size, (2, 60), 84, 3, 0.7) * 2.2 - 1.1)
    c = c * (1 - 0.55 * runs)[..., None]
    low = step(0.72, 1.0, (np.arange(h) / h)[:, None] + 0.25 * (cloud - 0.5))
    return mix(c, MUD * 0.7, 0.55 * low), clamp(0.55 + 0.35 * scraped + 0.2 * runs), 0.0 * scraped


LONG = 404  # of the 640 pixels of a cooler's side; the rest is its end


def cooler_art(size, which):
    """A hard cooler after ten summers on a tailgate: bleached where the sun gets to it, scuffed on its corners, splashed with white mud."""
    h, w = size
    seed = {"cooler_red": 90, "cooler_blue": 120}[which]
    y = (np.arange(h) / h)[:, None]
    cloud, fine = noise(size, (3, 9), seed, 5, 0.6), noise(size, (12, 36), seed + 1, 4, 0.7)
    deep, pale = {"cooler_red": (srgb(132, 34, 28), srgb(166, 84, 68)), "cooler_blue": (srgb(38, 66, 104), srgb(92, 116, 140))}[which]
    c = mix(deep, pale, clamp(0.95 * step(0.75, 0.0, y + 0.35 * (cloud - 0.5)) + 0.25 * (fine - 0.5)))
    for x0, x1 in ((0, LONG), (LONG, w)):  # a panel pressed into every side: dark under its upper edge, bright on its lower one
        box = lambda d, grow: frame(size, x0 + 26 - grow, 30 - grow + d, x1 - 26 + grow, h - 26 + grow + d, 10 + grow)
        c = c * (1 - 0.45 * clamp(box(0, 0) - box(3, 0)))[..., None]
        c = mix(c, pale * 1.25, 0.55 * clamp(box(3, 0) - box(0, 0)))
        corner = np.minimum(np.abs(np.arange(w) - x0), np.abs(np.arange(w) - x1))[None, :] / 16.0
        rub = step(0.84, 1.02, noise(size, (20, 60), seed + 2, 4, 0.7) + 0.42 * step(1.0, 0.0, corner) + 0.10 * step(0.90, 1.0, y))
        c = mix(c, pale * 0.6 + srgb(206, 200, 188) * 0.5, 0.75 * rub * (np.arange(w)[None, :] >= x0) * (np.arange(w)[None, :] < x1))
    scratch = clamp(streaks(size, 60, 46, 0.0, seed + 3, 0, 70) * 0.7 + streaks(size, 10, 130, 0.35, seed + 4, 4, 16))
    c = mix(c, pale * 0.7 + 0.16, 0.55 * scratch * step(0.35, 0.6, fine))
    # What is stuck on it
    if which == "cooler_red":  # a strip of tape, so that nobody walks off with it
        tape = shape(size, [(46, 62), (196, 54), (198, 90), (47, 97)]) * (1 - 0.8 * step(0.70, 0.78, fine))
        c = mix(c, srgb(196, 188, 164) * (0.82 + 0.3 * cloud)[..., None], tape)
        c = mix(c, srgb(28, 28, 34), 0.9 * text(size, "BOONE", "marker", 25, 122, 76, turn=3) * tape)
    else:
        sticker = frame(size, 52, 50, 174, 132, 7) * (1 - step(0.72, 0.80, noise(size, (9, 27), seed + 5, 4, 0.7)))
        c = mix(c, srgb(40, 38, 36), sticker)
        c = mix(c, srgb(206, 172, 74) * 0.9, 0.85 * text(size, "RIG 9", "slab", 33, 113, 92, fit=104) * sticker)
    runs = clamp(noise(size, (2, 70), seed + 6, 3, 0.7) * 2.2 - 1.2) * step(0.05, 0.35, y)
    c = c * (1 - 0.35 * runs)[..., None]
    mud = clamp(step(0.70, 1.10, y + 0.42 * (cloud - 0.5) + 0.16 * (fine - 0.5)) + 0.8 * specks(size, 0.0022, 1.5, seed + 7) * step(0.25, 0.9, y))
    return mix(c, MUD * (0.62 + 0.4 * fine)[..., None], 0.80 * mud), clamp(0.46 + 0.22 * cloud + 0.3 * mud + 0.25 * scratch)


def lid_art(size):
    """White once: yellowed, rubbed grey where people sit, dust in the corners, the rings of a few bottles."""
    h, w = size
    cloud, fine = noise(size, (3, 5), 131, 5, 0.6), noise(size, (18, 30), 132, 4, 0.7)
    c = mix(srgb(190, 182, 158), srgb(212, 207, 192), cloud)
    grime = step(0.40, 0.85, 0.55 * (1 - blur(frame(size, 26, 22, w - 26, h - 22, 20), 9)) + 0.75 * fine)
    c = mix(c, srgb(120, 108, 88), 0.55 * grime)
    scratch = clamp(streaks(size, 120, 40, 0.0, 133, 0, 80) * 0.7 + streaks(size, 12, 120, 0.3, 134, 10, 40))
    c = mix(c, srgb(104, 98, 86), 0.45 * scratch * step(0.4, 0.62, cloud))
    yy, xx = np.mgrid[0:h, 0:w]
    for x, y, r in ((120, 84, 15), (146, 118, 15), (272, 92, 17)):
        ring = step(2.2, 0.6, np.abs(np.hypot(xx - x, yy - y) - r)) * step(0.35, 0.6, noise(size, (9, 15), 135 + x, 3))
        c = mix(c, srgb(112, 84, 52), 0.45 * ring)
    return c, clamp(0.45 + 0.25 * cloud + 0.25 * grime)


def props():
    s = 256
    n = GRID * s
    c, rough, metal = np.zeros((n, n, 3), np.float32), np.full((n, n), 0.4, np.float32), np.zeros((n, n), np.float32)
    done = set()
    for i, name in enumerate(CELLS):
        if name in done:
            continue
        done.add(name)
        wide = CELLS.count(name)
        y, x = (i // GRID) * s, (i % GRID) * s
        at = (slice(y, y + s), slice(x, x + wide * s))
        if name.startswith("can_"):
            c[at], rough[at], metal[at] = can_art(name), 0.24, 0.75
        elif name.startswith("label_"):
            c[at], rough[at] = label_art(name), 0.45
        elif name == "phone":
            c[at], rough[at] = phone_art(), 0.1
        else:
            col, kind = SWATCHES[name]
            c[at], rough[at], metal[at] = swatch(srgb(*col), i * 7, kind)
    for name, art, r in (
        ("note", note_art(False), 0.80),
        ("note_back", note_art(True), 0.80),
        ("note_edge", edge_art(), 0.90),
        ("call", call_art(), 0.10),
        ("case_back", case_art(), 0.55),
    ):
        x0, y0, x1, y1 = PIECES[name]
        at = (slice(y0, y1), slice(x0, x1))
        c[at], rough[at] = art, r
    x0, y0, x1, y1 = PIECES["felt"]
    c[y0:y1, x0:x1], rough[y0:y1, x0:x1], metal[y0:y1, x0:x1] = felt_art(), 0.95, 0.0
    x0, y0, x1, y1 = PIECES["dumpster"]
    c[y0:y1, x0:x1], rough[y0:y1, x0:x1], metal[y0:y1, x0:x1] = dumpster_art((y1 - y0, x1 - x0))
    for name in ("cooler_red", "cooler_blue", "cooler_lid"):
        x0, y0, x1, y1 = PIECES[name]
        size = y1 - y0, x1 - x0
        c[y0:y1, x0:x1], rough[y0:y1, x0:x1] = lid_art(size) if name == "cooler_lid" else cooler_art(size, name)
        metal[y0:y1, x0:x1] = 0
    save_color("props", c, 84)
    save_orm("props", 1.0, clamp(rough), clamp(metal), 86, half=True)


PICTURES = [signs, props]
