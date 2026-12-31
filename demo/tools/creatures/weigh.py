"""Which bones move which skin."""
import numpy as np

import surface as sf
from body import dfio

B = dfio.B


def bind(field, v, f, soft=0.035, rounds=6, much=0.6, stiff=None):
    """Weights from the shapes the skin was made of: each shape belongs to a bone, near ones share. Then smoothed over the skin. stiff: per point 0..1, where a piece must stay as it is.
    A bone written as "Head+jaw" also marks its skin as belonging to the jaw; these marks come back as a second answer."""
    names = sorted({b for b in field.bone if b}); D = field.nearest(v, names); w = np.exp(-(D - D.min(1, keepdims=True)) / soft); w /= w.sum(1, keepdims=True); hard = w.copy(); m = sf.neighbours(f, len(v)) if rounds else None
    for _ in range(rounds): w = w * (1 - much) + (m @ w) * much
    if stiff is not None: w = w * (1 - stiff[:, None]) + hard * stiff[:, None]
    out, marks = np.zeros((len(v), 81)), {}
    for i, n in enumerate(names):
        bone, _, mark = n.partition("+"); out[:, B[bone]] += w[:, i]
        if mark: marks[mark] = marks.get(mark, 0) + w[:, i]
    return out, marks


def carried(field, v, soft=0.03):
    """Weights for something that lies on the skin, like a rope: those of the body under it."""
    return bind(field, v, None, soft, 0)[0]


def pack(verts, w):
    """The four strongest bones of each point, adding up to 255."""
    j = np.argsort(-w, 1)[:, :4]; x = np.take_along_axis(w, j, 1); x = np.where(x < .02, 0, x); x /= x.sum(1, keepdims=True); q = np.floor(x * 255).astype(int); q[:, 0] += 255 - q.sum(1); verts["joints"] = j; verts["weights"] = q


def unpack(verts, bones=81): w = np.zeros((len(verts), bones)); np.add.at(w, (np.repeat(np.arange(len(verts)), 4), verts["joints"].astype(int).ravel()), verts["weights"].astype(float).ravel() / 255); return w
