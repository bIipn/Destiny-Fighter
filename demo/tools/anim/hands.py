"""Hand poses. The recorded takes have limp or mitten hands, so every clip gets its fingers from here.

Each finger is three folds in degrees (knuckle, middle joint, tip) and a spread (+ away from the middle finger);
0 is the mesh's own flat hand. The thumb is (twist, swing across the palm, fold) at its root, then two folds.
Written for the left hand; the right hand is its mirror image.
"""

from motion import DEG, FINGERS_OF, X, Y, Z, axis_angle, qmul

#            thumb root      thumb    index              middle             ring               pinky
POSES = {
    "fist": (
        (62, 36, -30),
        (34, 52),
        (86, 98, 112, 0),
        (88, 106, 108, 0),
        (86, 106, 108, 0),
        (82, 104, 116, 0),
    ),  # tight, thumb across the fingers
    "loose": (
        (48, 34, -8),
        (18, 38),
        (66, 78, 62, 2),
        (72, 82, 62, 0),
        (76, 84, 60, 1),
        (76, 86, 62, 2),
    ),  # a lazy fist, or hands up between punches
    "half": ((36, 22, 2), (14, 22), (34, 46, 30, 3), (42, 50, 32, 0), (46, 54, 34, 2), (48, 56, 38, 5)),  # curled, not closed
    "relaxed": ((30, 6, 5), (12, 8), (10, 18, 12, 3), (16, 22, 14, 0), (20, 28, 16, 1), (22, 32, 20, 4)),  # hanging at his side
    "open": (
        (12, -4, -2),
        (2, 2),
        (0, 6, 4, 6),
        (2, 6, 4, 0),
        (4, 8, 4, 5),
        (4, 10, 6, 12),
    ),  # flat palm: pushing, waving, holding out
    "splay": (
        (4, -22, -10),
        (0, -4),
        (-8, 4, 2, 13),
        (-6, 4, 2, 0),
        (-5, 6, 2, 11),
        (-6, 6, 4, 24),
    ),  # fingers wide: startled, posting on the ground
    "cup": (
        (34, 14, 4),
        (12, 14),
        (24, 28, 18, 2),
        (28, 30, 18, 0),
        (30, 32, 20, 1),
        (32, 34, 22, 4),
    ),  # a hollow hand: clapping, seeds, holding ice
    "point": ((58, 34, -22), (30, 44), (0, 6, 4, 0), (82, 98, 80, 0), (84, 100, 80, 0), (82, 100, 84, 0)),  # index out
    "grip": (
        (44, 30, -10),
        (24, 34),
        (58, 62, 40, 2),
        (62, 66, 42, 0),
        (66, 68, 44, 1),
        (70, 70, 46, 3),
    ),  # around a wrist, a neck, a strap
    "can": (
        (20, 24, 14),
        (10, 18),
        (26, 44, 26, 4),
        (30, 46, 28, 0),
        (32, 50, 30, 2),
        (30, 54, 34, 6),
    ),  # around a can or bottle, 6 to 7 cm thick
    "phone": (
        (16, 30, 24),
        (8, 14),
        (18, 42, 34, 4),
        (28, 46, 34, 0),
        (32, 50, 36, 2),
        (30, 56, 40, 5),
    ),  # flat phone in the palm
    "pinch": (
        (44, 34, 6),
        (18, 30),
        (46, 44, 30, 0),
        (52, 54, 34, 0),
        (58, 66, 44, 1),
        (60, 70, 48, 3),
    ),  # thumb and first finger: a seed, a banknote
    "tips": (
        (59, 42, -18),
        (0, 0),
        (51, 47, 8, 0),
        (70, 74, 40, 0),
        (80, 88, 60, 1),
        (82, 92, 70, 2),
    ),  # the very tips of thumb and first finger: a hair tie, a thread
    "snap": (
        (56, 38, 2),
        (16, 34),
        (24, 30, 16, 2),
        (66, 38, 26, 0),
        (84, 96, 80, 0),
        (82, 98, 84, 0),
    ),  # thumb loaded against the middle finger
}
TIPS = (0.090, 0.063, -0.028)  # where they meet, in metres from the wrist: along the hand, out of the palm, away from the thumb
_ready = {}


def pose(name, side, rig):
    """Local turns of the 15 finger bones of one hand."""
    key = (name, side, id(rig))
    if key in _ready:
        return _ready[key]
    root, thumb, *fingers = POSES[name]
    one = side == "L"
    sign = [1, 1, 1, 1] if one else [-1, -1, 1, 1]
    turn = lambda x=0, y=0, z=0: qmul(axis_angle(X, x * DEG), qmul(axis_angle(Y, y * DEG), axis_angle(Z, z * DEG)))
    d = [turn(*root), turn(z=thumb[0]), turn(z=thumb[1])]
    for (a, b, c, spread), way in zip(fingers, (1, 0, -1, -1)):
        d += [turn(y=-way * spread, z=a), turn(z=b), turn(z=c)]
    _ready[key] = qmul(rig.rest[FINGERS_OF[side]], [q * sign for q in d])
    return _ready[key]
