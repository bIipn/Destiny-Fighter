#!/usr/bin/env python3
"""Makes the pictures for the PS5's home screen and for starting up from photos of the game (make_art.sh takes the photos).

    make_art.py <folder with ring.png, wide.png and title.png> <folder with the game's fonts> <folder for the results>

SPDX-License-Identifier: GPL-3.0-or-later"""
import sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

photos, fonts, out = (Path(a) for a in sys.argv[1:4])
PAPER = (246, 239, 226)


def read(name): return np.asarray(Image.open(photos / name).convert("RGB"), np.float32) / 255
def picture(a): return Image.fromarray((np.clip(a, 0, 1) * 255 + 0.5).astype(np.uint8))
def soft(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)


# The icon: the ring from above, a little brighter than in the game because it is seen small, and the word.
a = read("ring.png"); n = a.shape[0]; y, x = np.mgrid[0:n, 0:n] / n
a = np.clip(a * 1.5, 0, None); a = a / (1 + a * 0.28); a *= (1 - 0.86 * soft(0.60, 0.80, y))[..., None]
image = picture(a).resize((1024, 1024), Image.LANCZOS)
word = "HEADLIGHTS"; font = ImageFont.truetype(str(fonts / "BarlowCondensed-ExtraBold.ttf"), 100); box = font.getbbox(word)
font = ImageFont.truetype(str(fonts / "BarlowCondensed-ExtraBold.ttf"), int(100 * 0.87 * 1024 / (box[2] - box[0]))); box = font.getbbox(word)
at = ((1024 - box[2] - box[0]) / 2, 0.925 * 1024 - box[3])
glow = Image.new("RGB", image.size); ImageDraw.Draw(glow).text(at, word, font=font, fill=(150, 118, 78)); glow = glow.filter(ImageFilter.GaussianBlur(26))
image = picture(np.asarray(image, np.float32) / 255 + np.asarray(glow, np.float32) / 255 * 0.55); ImageDraw.Draw(image).text(at, word, font=font, fill=PAPER)
image.resize((512, 512), Image.LANCZOS).save(out / "icon0.png", optimize=True)

# While Headlights is selected: the ring on the right. The left and the top stay dark, because the console writes its own words there.
a = read("wide.png"); h, w = a.shape[:2]; y, x = np.mgrid[0:h, 0:w]; x = x / w; y = y / h
a *= (0.16 + 0.84 * soft(0.10, 0.58, x))[..., None] * ((1 - 0.35 * soft(0.80, 1.0, y)) * soft(-0.02, 0.16, y))[..., None]
picture(a).resize((3840, 2160), Image.LANCZOS).save(out / "pic0.jpg", quality=90, subsampling=0)

# While it starts: the game's own title page.  First the console shows it, then the app does, with its start-up steps written over it.
title = Image.open(photos / "title.png").convert("RGB")
title.resize((3840, 2160), Image.LANCZOS).save(out / "pic1.jpg", quality=90, subsampling=0); title.resize((1920, 1080), Image.LANCZOS).save(out / "start.jpg", quality=90, subsampling=0)
