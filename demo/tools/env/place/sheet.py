"""Surfaces of the house, the yard and the desert that share a picture, so that the console draws them in one go.
The parts keep plain names while they are modelled; kit.Model.build puts them on the shared picture. Trucks: trucks/sheet.py."""

import numpy as np

import kit
from place.atlas import LIT, STEMS, lit
from place.props import paint

SHEET = STEMS[1]  # the width of plants.png


def lamp(name):
    return lambda g: g.mapped_flat(*lit(name))


def plain(swatch):
    return lambda g: paint(g, swatch)


def stem(g):
    x = STEMS[0] + 8 + (STEMS[1] - STEMS[0] - 16) * g.uv[:, 0]
    return g.mapped(np.stack([x / SHEET, g.uv[:, 1]], -1))


kit.SHARED.update({name: ("lit", lamp(name)) for name in LIT})
kit.SHARED["stem"] = "plants", stem
for name, swatch in {
    "bottles": "brown_glass",
    "vinyl_red": "red",
    "felt": "felt",
    "cable": "rubber",
    "post": "wood_old",
    "iron": "galv",
    "rusty": "rust",
    "tan": "canvas",
}.items():
    kit.SHARED[name] = "props", plain(swatch)
