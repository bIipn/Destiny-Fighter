"""Faces that move: a jaw on a hinge, lids that close over the eye, and pushes with a soft finger for brows, nose, cheeks and lips. All give, for every point, how far it moves."""
import numpy as np

from noise import step

NAMES = {"brow": "AK_{:02d}_BrowDown{}", "blink": "AK_{:02d}_EyeBlink{}", "sneer": "AK_{:02d}_NoseSneer{}", "smile": "AK_{:02d}_MouthSmile{}", "jaw": "AK_25_JawOpen"}


def swing(v, k, hinge, degrees, axis=(1, 0, 0)):
    """Points turned about a line through `hinge`; k: how much each point takes part."""
    x = np.asarray(axis, float) / np.linalg.norm(axis); a = np.radians(degrees) * k; q = v - hinge; c, s = np.cos(a)[:, None], np.sin(a)[:, None]; return hinge + q * c + np.cross(x, q) * s + x * (q @ x)[:, None] * (1 - c)


def push(v, spots, k=None):
    """spots: (place, radius, move) or (place, (rx, ry, rz), move): soft pushes that add up."""
    out = np.zeros_like(v)
    for at, r, move in spots: u = (((v - at) / np.broadcast_to(np.asarray(r, float), (3,))) ** 2).sum(1); w = np.where(u < 1, (1 - np.minimum(u, 1)) ** 2, 0); out += w[:, None] * np.asarray(move, float)
    return out if k is None else out * k[:, None]


def mirrored(spots): return [(np.asarray(a, float) * [-1, 1, 1], r, np.asarray(m, float) * [-1, 1, 1]) for a, r, m in spots]


def lids(v, eye, r, frame, up, down, meet, reach=(1.0, 0.8), thick=0.0012, side=1.25, out=0.35, amount=1.0):
    """Close the lids over an eyeball. frame: rows are right, up and out of the eye. up, down: height (radians) of the open rims in the middle, meet: where they meet, reach: how far the skin above and below comes along.
    The two rims run towards each other at the corners, `side` radians away from the middle."""
    q = (v - eye) @ np.asarray(frame).T; d = np.linalg.norm(q, axis=1); az = np.arctan2(q[:, 0], np.maximum(q[:, 2], 1e-6)); el = np.arcsin(np.clip(q[:, 1] / np.maximum(d, 1e-9), -1, 1)); near = (1 - step(r * 1.25, r * (1.6 + out), d)) * (q[:, 2] > -r * .3)
    c = np.clip(1 - (az / side) ** 2, 0, 1); u, w, m = meet + (up - meet) * c, meet + (down - meet) * c, meet; t = np.clip((el - u) / reach[0], 0, 1); b = np.clip((w - el) / reach[1], 0, 1); mid = (u + w) / 2
    new = np.where(el >= mid, el + (m - u) * (1 - t) ** 2 * (el <= u + reach[0]), el + (m - w) * (1 - b) ** 2 * (el >= w - reach[1])); new = el + (new - el) * near * amount * (c > 0); k = np.maximum(d, r + thick * near); s = np.cos(new); p = np.stack([np.sin(az) * s * k, np.sin(new) * k, np.cos(az) * s * k], 1); move = p - q; move[q[:, 2] <= 0] = 0
    return (move @ np.asarray(frame)) * (near > 0)[:, None]


def sided(name, no_left, left, right): return {name.format(no_left, "Left"): left, name.format(no_left + 1, "Right"): right}
