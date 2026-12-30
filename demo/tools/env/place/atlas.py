"""Where things sit in the shared pictures: (left, top, right, bottom), 0 to 1, v running down.

props.jpg is a sheet of small swatches and labels used by every small object, so that they all share one material.
signs.jpg holds everything with words on it.
"""

GRID = 8  # the props sheet is GRID x GRID cells
CELLS = """
red blue white green yellow orange black grey
rust galv steel chrome alu brown_glass green_glass cap
wood_new wood_old leather denim canvas rope rubber foam
can_a can_a can_b can_b label_a label_b label_c ice
phone cup cork tin_red tin_blue insulator tape bone
""".split()


def cell(name, pad=0.06):
    """The rectangle of a swatch. Names used twice in a row are two cells wide."""
    i = CELLS.index(name)
    n = CELLS.count(name)
    c, r = i % GRID, i // GRID
    p = pad / GRID
    return c / GRID + p, r / GRID + p, (c + n) / GRID - p, (r + 1) / GRID - p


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
    "tank": (512, 1488, 1024, 1680),
    "ice_head": (0, 1680, 1024, 1926),
    **{"plate_%d" % i: (1152 + i % 3 * 256, 1376 + i // 3 * 128, 1408 + i % 3 * 256, 1504 + i // 3 * 128) for i in range(12)},
}


def sign(name, pad=1.5):
    x0, y0, x1, y1 = SIGNS[name]
    return (x0 + pad) / 2048, (y0 + pad) / 2048, (x1 - pad) / 2048, (y1 - pad) / 2048


def sign_size(name):
    x0, y0, x1, y1 = SIGNS[name]
    return x1 - x0, y1 - y0
