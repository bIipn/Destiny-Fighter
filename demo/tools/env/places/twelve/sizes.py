"""Every size of the Twelve in one place. Metres; the canvas is y = 0 and the hall's floor lies lower.

Directions are azimuths in degrees: 0 looks toward +Z, 90 toward +X. The men start at +Z and -Z, so the camera mostly looks along X.
  90   the way in: gate, steps, the walk, the tunnel with its white light, the wall of light above it
  270  the other gate, the officials' and the press tables with their monitors, the hanging screen
  0    the camera platform, the photographers, signs in the crowd
  180  the same hall seen the other way: the jib, the wheelchair places, guests
"""

import numpy as np

# ---------------------------------------------------------------- the ring
SIDES = 12
POST_R = 6.15  # middle of a post
POSTS = [15 + 30 * k for k in range(SIDES)]
SIDE = 2 * POST_R * np.sin(np.pi / SIDES)  # 3.18 m from post to post
FLAT = POST_R * np.cos(np.pi / SIDES)  # 5.94 m from the middle of the canvas to the middle of a side
FENCE = 1.75  # top of the padded rail
GATES = (90, 270)
APRON = 7.30  # corner of the canvas outside the fence
HALL = -1.20  # the floor of the hall
MARK = 1.95  # the ring of twelve strokes round the word
TILE = 2.0  # the canvas is laid in pieces this wide (only in the picture)

# ---------------------------------------------------------------- the hall
TABLES = (8.75, 10.55)  # officials, then the press behind them
WALK = 1.75  # half the width of the way in
ROWS = dict(r=11.9, y=-1.12, deep=0.92, rise=0.145, n=9)  # seats on scaffolding round the ring: first row, step back, step up
LOWER = dict(r=21.6, y=0.55, deep=0.86, rise=0.335, n=12)
UPPER = dict(r=34.2, y=7.55, deep=0.84, rise=0.56, n=24)
SEAT = 0.54  # one person's width
LED_R, LED_Y, LED_H = 32.9, 5.55, 1.10  # the ring of boards between the tiers
STAGE_R = 23.0  # the wall of light over the tunnel
SCREEN = dict(az=270, r=26.5, y=4.3, w=9.6, h=5.4)
WALL_R, ROOF = 56.5, 25.0
TRUSS_R, TRUSS_Y = 8.6, 7.0


def spot(azimuth, r):
    """(x, z) of a place seen from the middle."""
    a = np.radians(azimuth)
    return np.stack([r * np.sin(a), r * np.cos(a)], -1)


def at(azimuth, r, y=0.0):
    x, z = spot(azimuth, r)
    return np.array([x, y, z])


def facing(p):
    """The yaw that looks from p = (x, z) at the middle."""
    return float(np.degrees(np.arctan2(-p[0], -p[1])))


def corners(r):
    """The twelve corners of a ring, as (x, z)."""
    return np.array([spot(a, r) for a in POSTS])


def flat_radius(azimuth, r):
    """How far out a twelve-sided ring with corners at r reaches in this direction."""
    return r * np.cos(np.pi / SIDES) / np.cos(np.radians((np.asarray(azimuth, float) + 15) % 30 - 15))
