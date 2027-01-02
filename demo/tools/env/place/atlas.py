"""Where things sit in the shared pictures: (left, top, right, bottom), 0 to 1, v running down.

props.jpg is a sheet of small swatches and labels used by every small object, so that they all share one material.
signs.jpg holds everything with words on it.
"""

GRID = 8  # the props sheet is GRID x GRID cells
CELLS = """
red blue white green yellow orange black grey
rust galv steel chrome alu brown_glass green_glass cap
enamel wood_old leather denim canvas rope rubber foam
can_a can_a can_b can_b label_a label_b label_c ice
phone cup cork tin_red tin_blue insulator tape bone
""".split()


def cell(name, pad=0.06):
    """The rectangle of a swatch. Names used twice in a row are two cells wide."""
    if name in PIECES:
        return piece(name, 12)
    i = CELLS.index(name)
    n = CELLS.count(name)
    c, r = i % GRID, i // GRID
    p = pad / GRID
    return c / GRID + p, r / GRID + p, (c + n) / GRID - p, (r + 1) / GRID - p


# Bigger pieces in the lower part of the props sheet, in pixels of its 2048 x 2048.
PIECES = {
    "call": (1280, 1280, 1408, 1552),
    "case_back": (1408, 1280, 1536, 1552),
    "felt": (1536, 1280, 1792, 1536),
    "dumpster": (640, 1616, 1664, 2048),
    "cooler_red": (0, 1616, 640, 1832),  # its long side, then an end
    "cooler_blue": (0, 1832, 640, 2048),
    "cooler_lid": (1664, 1616, 2048, 1840),
}


def piece(name, pad=1.5):
    x0, y0, x1, y1 = PIECES[name]
    return (x0 + pad) / 2048, (y0 + pad) / 2048, (x1 - pad) / 2048, (y1 - pad) / 2048


# cash.jpg: a banknote's front, its back at less than half the size, the side of a stack of them, and a rubber band. In pixels.
CASH_SIZE = 1024, 720
CASH = {"front": (0, 0, 1024, 436), "back": (0, 444, 640, 716), "side": (652, 444, 1024, 540), "band": (652, 560, 1024, 720)}


def cash(name, pad=1.5):
    (x0, y0, x1, y1), (w, h) = CASH[name], CASH_SIZE
    return (x0 + pad) / w, (y0 + pad) / h, (x1 - pad) / w, (y1 - pad) / h


# Signs: pixels on a 2048 x 2048 sheet, turned into 0..1 below.
SIGNS = {
    "flare_stack": (0, 0, 2048, 400),
    "ice_front": (0, 400, 640, 1040),
    "propane": (640, 400, 1152, 656),
    "road_name": (1152, 400, 2048, 784),
    "beer_banner": (640, 656, 1152, 848),
    "no_parking": (640, 848, 896, 1168),
    "cash_only": (896, 848, 1152, 1040),
    "menu": (1152, 784, 1536, 1296),
    "route": (1536, 784, 1856, 1104),
    "door_strother": (0, 1040, 512, 1232),
    "door_roustabout": (0, 1232, 512, 1424),
    "door_water": (0, 1424, 512, 1616),
    "beer_red": (512, 1168, 832, 1488),
    "beer_blue": (832, 1168, 1152, 1488),
    "clock": (1536, 1104, 1792, 1360),
    "gas_meter": (1792, 1104, 1920, 1232),
    "high_voltage": (1920, 1104, 2048, 1232),
    "ice_head": (0, 1616, 1024, 1862),
    "post": (1856, 784, 2048, 1104),
}
# One number plate for every vehicle, 256 x 128 each: a block of twelve, and eleven more where the sheet had room.
CORNERS = [(1152 + i % 3 * 256, 1376 + i // 3 * 128) for i in range(12)]
CORNERS += [(512, 1488), (768, 1488), (1152, 1904), (1408, 1904), (1664, 1904), (896, 1040), (1792, 1240), (0, 1880), (256, 1880), (512, 1880), (768, 1880)]
SIGNS.update({"plate_%d" % i: (x, y, x + 256, y + 128) for i, (x, y) in enumerate(CORNERS)})


def sign(name, pad=1.5):
    x0, y0, x1, y1 = SIGNS[name]
    return (x0 + pad) / 2048, (y0 + pad) / 2048, (x1 - pad) / 2048, (y1 - pad) / 2048


def sign_size(name):
    x0, y0, x1, y1 = SIGNS[name]
    return x1 - x0, y1 - y0


# plants.png, 1024 x 1024: four cards of 448 x 512, and a strip of bark that repeats downward.
_leaf = lambda x, y: (x * 448 / 1024, y / 2, (x + 1) * 448 / 1024, (y + 1) / 2)
LEAVES = {"creosote": _leaf(0, 0), "mesquite": _leaf(1, 0), "grass": _leaf(0, 1), "twigs": _leaf(1, 1)}
STEMS = (896, 1024)


# lit.png: one small square for each colour of light, so that everything that shines on the house is drawn in one go.
LIT = "neon_red neon_blue neon_white neon_green neon_amber tube_white lamp_warm bulb fridge".split()


def lit(name):
    """The middle of a square. The whole lamp gets this one point."""
    i = LIT.index(name)
    return (i % 4 + 0.5) / 4, (i // 4 + 0.5) / 4
