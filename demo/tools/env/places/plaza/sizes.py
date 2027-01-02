"""Where everything stands on the plaza of Tierra Quemada, and how big it is. Metres; the fight is at 0, 0.

+X is the church, -X the bandstand, +Z the arcade with the shops, -Z the laurels and the street that runs down to the kilns.
Every other script here takes its numbers from this one.

The fight is filmed from 1.4 m high and at most 5.7 m from the middle: what stands 12 to 20 m away is seen up to about 4.5 m, the church up to about 9.
So the best of everything hangs, hums and shines between 2 and 4.5 m.
"""

import numpy as np

# ---- the ground
RING = 6.60  # the round of brick ends here
BAND = 7.40  # and the band of pale slabs round it here
COURSE = 0.125  # one ring of bricks
LINE = 4.78  # the chalk line of the dance floor: the rules end at 4.6
SQUARE = (-17.0, 20.0, -12.6, 10.4)  # x0, x1, z0, z1: old slabs; round them run the cobbled streets
TOWN = (-23.0, 27.0, -16.6, 13.7)  # where the streets end and houses, steps and kerbs begin

# ---- the church: its front stands at x = CHURCH and looks toward -X
CHURCH = 34.0
AXIS = 1.6  # z of the door
NAVE = 7.6  # width of the front between the towers
EAVES, GABLE = 6.9, 8.5
TOWER = 3.5  # the towers are square
TALL, SHORT = 7.6, 7.0  # where the belfry of the left tower begins; where the right one stopped, for want of money
STEPS, RISE, TREAD = 7, 0.16, 0.34
ATRIO = STEPS * RISE  # height of the platform in front of the door
PLATFORM = 3.4  # how deep it is
STAIR_W = 14.6  # how wide the steps are
DOOR_W, DOOR_H = 2.2, 3.7

# ---- the castle of fireworks
CASTILLO = (22.8, -8.2)
WHEEL = (0.0, 3.15, 0.86)  # its big wheel, and the two small ones at the ends of an arm: x, y, z from its foot, z toward the circle
SMALL = ((-1.72, 4.62, 0.42), (1.72, 4.62, 0.42))

# ---- the bandstand
KIOSKO = (-11.9, 0.0)
KIOSKO_R = 3.45  # from the middle to a corner of its floor
KIOSKO_Y = 1.12  # its floor
KIOSKO_POST = 3.05  # its columns stand this far out
KIOSKO_EAVE = 3.95
KIOSKO_TOP = 6.6

# ---- the arcade: front of the arches, the wall of the shops behind it
ARCADE = 14.4
SHOPS = 17.6
KERB = TOWN[3]
WALK = 0.14  # height of the walk under the arches
OCHRE = (-15.4, -4.9)
ROSE = (-4.9, 5.6)
BLUE = (7.7, 17.9)  # past a lane 2.1 m wide
UPPER = 3.55  # floor of the rooms above

# ---- the laurels, cut into round boxes
LAURELS = ((-12.8, -10.9), (-8.5, -10.6), (-4.3, -11.0), (4.9, -10.8), (9.2, -11.1), (13.6, -10.7))
BENCHES = ((-10.6, -10.3, 4), (-6.4, -10.4, -5), (7.1, -10.6, 3), (11.5, -10.5, -4), (-14.9, 6.6, 118), (17.4, 9.2, 200))  # x, z, yaw
BALLOONS = (5.6, -8.1)
STREET = (-2.6, 3.8)  # the street to the kilns runs between these two x
ROW = TOWN[2]  # front of the houses behind the laurels

# ---- poles that carry the bulbs and the cut paper
POLE_R = 9.2
POLE_H = 4.55
POLES = (14, 42, 69, 109, 137, 164, 200, 227, 250, 290, 314, 341)  # azimuths: gaps toward the church, the street and the bandstand
OUTER = ((14.6, -6.6), (14.6, 7.9), (21.2, -4.6), (21.2, 8.6))  # four more, taller ones, on the way to the church
OUTER_H = 5.9
HOOK_BULBS, HOOK_PAPER = 4.36, 3.78  # how high the strings are tied to the poles


def spot(azimuth, r):
    """x and z of a place, r metres from the middle. Azimuth 0 is +Z, 90 is +X."""
    a = np.radians(azimuth)
    return np.array([r * np.sin(a), r * np.cos(a)])


def facing(p, at=(0.0, 0.0)):
    """The yaw that looks from p to a point, the middle if none is given."""
    return float(np.degrees(np.arctan2(at[0] - p[0], at[1] - p[1])))
