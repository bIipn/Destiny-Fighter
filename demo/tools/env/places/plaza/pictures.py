"""Paints the pictures of the plaza into assets/env/plaza. All of them, or the ones that are named:

    python3.12 pictures.py [paving] [slab] ...
"""

import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.normpath(os.path.join(HERE, "..", ".."))]
from tex import canvas  # noqa: E402

canvas.OUT = os.path.normpath(os.path.join(HERE, *[".."] * 4, "assets", "env", "plaza"))
from paint import ground, guests, leaves, lit, paper, props, signs, walls  # noqa: E402

GROUND = (ground.paving, ground.slab, ground.flags, ground.cobbles, ground.mosaic)
WALLS = (walls.stone, walls.ochre, walls.rose, walls.blue, walls.white, walls.brickwall, walls.tiles, walls.wood)
PICTURES = {f.__name__: f for f in GROUND + WALLS + (lit.lit, paper.paper, signs.signs, props.props, leaves.leaf, guests.guests)}

if __name__ == "__main__":
    os.makedirs(canvas.OUT, exist_ok=True)
    for name in sys.argv[1:] or PICTURES:
        t = time.time()
        PICTURES[name]()
        print("    %s: %.0f s" % (name, time.time() - t))
