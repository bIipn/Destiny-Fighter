"""Where things lie in the shared pictures: u0, v0, u1, v1, v from the top. The painters and the builders both read it."""


def cells(size, **boxes):
    """Boxes in pixels (x, y, width, height), with a rim of one pixel left out."""
    return {k: ((x + 1) / size, (y + 1) / size, (x + w - 1) / size, (y + h - 1) / size) for k, (x, y, w, h) in boxes.items()}


# lit.jpg: everything that shines by itself
LIT_PX = dict(
    altar=(0, 0, 512, 432), clock=(512, 0, 256, 256), glass=(768, 0, 256, 256),
    window_a=(0, 432, 128, 224), window_b=(128, 432, 128, 224), window_c=(256, 432, 128, 224), window_d=(384, 432, 128, 224),
    bread=(512, 256, 256, 200), goods=(768, 256, 256, 200), clay=(512, 456, 256, 200), barber=(768, 456, 256, 200),
    bulb=(0, 656, 32, 32), tube=(32, 656, 32, 32), wax=(64, 656, 32, 64), fire=(96, 656, 128, 128), ember=(224, 656, 128, 128), town=(352, 656, 32, 32),
    red=(0, 688, 32, 32), green=(32, 688, 32, 32), lamp=(0, 720, 64, 48),
    gold=(384, 656, 32, 32), pink=(416, 656, 32, 32), blue=(448, 656, 32, 32), comet=(480, 656, 256, 32), star=(0, 784, 240, 240), screen=(256, 800, 256, 160),
)
LIT = cells(1024, **LIT_PX)

# paper.png: cut paper, five colours across and four patterns down; the last row of sheets is plain, for streamers and for what lies about
PAPER_PX = {"%s_%d" % (kind, c): (c * 204, r * 200, 204, 200) for r, kind in enumerate(("flower", "birds", "bricks", "pig")) for c in range(5)}
PAPER_PX |= {"strip_%d" % c: (c * 204, 810, 204, 100) for c in range(5)} | {"fringe_%d" % c: (c * 204, 920, 204, 100) for c in range(5)}
PAPER = cells(1024, **PAPER_PX)

# signs.jpg, 2048 x 1024: everything somebody in this town painted or printed
SIGNS_PX = dict(
    pan=(0, 0, 1000, 150), abarrotes=(1024, 0, 1000, 150), barro=(0, 160, 1000, 150), pelu=(1024, 160, 1000, 150),
    fiestas=(0, 320, 300, 440), box=(310, 320, 300, 440), cine=(620, 320, 300, 440), mural=(940, 320, 700, 440), menu=(1650, 320, 380, 440),
    gimnasio=(0, 770, 900, 120), pronto=(910, 770, 700, 120), renta=(1620, 770, 200, 120), calle=(1830, 770, 210, 120),
    rifa=(0, 900, 220, 120), horario=(230, 900, 220, 120), agua=(460, 900, 300, 120), globos=(770, 900, 300, 120), hielo=(1080, 900, 260, 120), bano=(1350, 900, 200, 120),
)
SIGNS = {k: ((x + 1) / 2048, (y + 1) / 1024, (x + w - 1) / 2048, (y + h - 1) / 1024) for k, (x, y, w, h) in SIGNS_PX.items()}

# props.jpg: the surfaces of all small things, so that they can share one material. 128 pixels a cell, a few take two
_ROWS = (
    "crate crate carton sack tarp tarp sheet wicker",
    "iron green black tin steel brass copper enamel",
    "red blue yellow orange teal cream pink lilac",
    "clay clay_dark speckled glass soil string rope cable",
    "pig pig skin leather tubes bread concha chili",
    "lime melon tomato corn jamaica horchata tamarind onion",
    "box_red box_blue stool_red stool_blue rust lead hose ash",
    "blanket blanket broom foil soap net chalk cork",
)
PROPS_PX = {}
for _r, _row in enumerate(_ROWS):
    for _c, _name in enumerate(_row.split()):
        x, y, w, h = PROPS_PX.get(_name, (_c * 128, _r * 128, 0, 128))
        PROPS_PX[_name] = (x, y, w + 128, h)
PROPS = {k: ((x + 3) / 1024, (y + 3) / 1024, (x + w - 3) / 1024, (y + h - 3) / 1024) for k, (x, y, w, h) in PROPS_PX.items()}

# leaf.png, 1024 x 512: twigs and flowers to hang on trees, walls and balconies
LEAF_PX = {name: (i % 4 * 256, i // 4 * 256, 256, 256) for i, name in enumerate("laurel_a laurel_b laurel_c hedge bougain_a bougain_b geranium fern".split())}
LEAF = {k: ((x + 2) / 1024, (y + 2) / 512, (x + w - 2) / 1024, (y + h - 2) / 512) for k, (x, y, w, h) in LEAF_PX.items()}

# guests.jpg, 1024 x 512: clothes, face and hat or hair of the people far back, taken small from the onlookers' own pictures
GUESTS = tuple("crowd%02d" % i for i in (6, 7, 8, 10, 11, 12, 13, 14))
GUEST_PX = {"%s_%s" % (who, part): (i * 128, y, 128, h) for i, who in enumerate(GUESTS) for part, y, h in (("body", 0, 256), ("head", 256, 128), ("top", 384, 128))}
GUEST = {k: ((x + 1) / 1024, (y + 1) / 512, (x + w - 1) / 1024, (y + h - 1) / 512) for k, (x, y, w, h) in GUEST_PX.items()}
