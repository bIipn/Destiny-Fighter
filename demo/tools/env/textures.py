"""Paints the pictures of the lot. Run by build.sh:  python3.12 textures.py [name ...]        (no names: every picture)"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from tex import cash, ground, house, plants, sheets, small, trucks  # noqa: E402

PICTURES = {f.__name__: f for f in ground.PICTURES + trucks.PICTURES + house.PICTURES + plants.PICTURES + sheets.PICTURES + small.PICTURES + cash.PICTURES}

if __name__ == "__main__":
    for name in sys.argv[1:] or PICTURES:
        PICTURES[name]()
