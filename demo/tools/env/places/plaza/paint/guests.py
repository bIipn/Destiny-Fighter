"""Clothes and faces for the people far back: the onlookers' own pictures, small, all on one sheet."""

import glob
import os

import numpy as np
from PIL import Image

from atlas import GUEST_PX
from tex import canvas


def guests():
    people = os.path.join(canvas.OUT, "..", "..", "characters")
    sheet = Image.new("RGB", (1024, 512), (70, 52, 42))
    for name, (x, y, w, h) in GUEST_PX.items():
        who, part = name.split("_")
        kinds = {"top": ("cap", "hat", "hair")}.get(part, (part,))
        files = [f for k in kinds for f in glob.glob(os.path.join(people, "%s_%s.*" % (who, k)))]
        if not files:
            continue
        a = np.asarray(Image.open(files[0]).convert("RGBA"), np.float32)
        hair = a[..., 3:] / 255
        a = a[..., :3] * hair + (a[..., :3] * hair).sum((0, 1)) / max(hair.sum(), 1) * (1 - hair)  # between the strands: the colour of the strands
        sheet.paste(Image.fromarray(a.astype(np.uint8)).resize((w, h), Image.LANCZOS), (x, y))
    sheet.save(os.path.join(canvas.OUT, "guests.jpg"), quality=86)
