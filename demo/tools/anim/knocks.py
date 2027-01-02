"""What hits whom, and what his body does about it: the simulations behind the hits and knockouts (see physics.py)."""

import importlib

import numpy as np

import boone
import truck
from fighter import head_space
from physics import Body
from styles import striker

HOME = {"boone": boone.home, "truck": truck.home}
WEIGHT = {"boone": 77, "truck": 127}  # kilos
HEFT = {"boone": 1.0, "truck": 1.35}  # how much harder he has to be hit for the same effect
BOXERS = [who for who in ("everett", "nathan", "jonathan", "billy", "raul") if hasattr(importlib.import_module("styles." + who), "me")]
for _who in BOXERS:  # the fighters of styles/striker.py: a fit man of that height
    HOME[_who] = importlib.import_module("styles." + _who).me
    WEIGHT[_who] = (32 if _who == "raul" else 25) * striker.m_tall(HOME[_who]) ** 2  # and Raul, who carries a good deal more
    HEFT[_who] = WEIGHT[_who] / 77
JAW = {1: (0.04, 0.08, 0.05), -1: (0.04, 0.08, -0.05), 0: (0.05, 0.11, 0.0)}  # up, forward and to his left of the top of his neck


# ---------------------------------------------------------------- out cold
def lights_out(legs=0.02, by=0.16, trunk=0.10):
    """Every muscle lets go: the neck first, then the arms, the legs by this moment, the back last."""
    return {
        "all": [(0, 1), (0.03, 0.8), (by, legs + 0.03), (0.6, legs), (3, legs)],
        "neck": [(0, 1), (0.02, 0.3), (0.12, 0.04), (3, 0.04)],
        "trunk": [(0, 1), (0.05, 0.8), (0.30, trunk), (0.75, 0.03), (3, 0.03)],
        "arms": [(0, 1), (0.05, 0.5), (0.2, 0.02), (3, 0.008)],
        "wrists": [(0, 1), (0.1, 0.1), (3, 0.05)],
    }


def locked(end, legs, trunk, ankles):
    """The other kind: everything locks, and stays locked until he meets the ground. He tips over on his ankles."""
    return {
        "all": [(0, 1), (0.1, legs), (end - 0.1, legs * 0.8), (end + 0.1, 0.03), (3, 0.03)],
        "neck": [(0, 1), (0.02, 0.35), (0.3, 0.25), (end, 0.25), (end + 0.15, 0.05), (3, 0.05)],
        "trunk": [(0, 1), (0.1, trunk), (end, trunk * 0.8), (end + 0.15, 0.05), (3, 0.04)],
        "ankles": [(0, 1), (0.1, ankles), (end, ankles * 0.5), (end + 0.1, 0.05), (3, 0.05)],
        "arms": [(0, 1), (0.1, 0.35), (end, 0.25), (end + 0.2, 0.02), (3, 0.01)],
    }


def tree():
    """Truck with his knees straight and his arms on the way down: what he locks into."""
    m = truck.home().move(y=0.035).torso(nod=-4)
    m.reach("L", head_space(m, 0.26, -0.42, 0.38)).reach("R", head_space(m, -0.28, -0.45, 0.30))
    return m.set_feet(truck.home().feet())


def drop(who, muscle, head, chest, at, where=(0.09, 0.03, 0.06), length=0.08, goal=None, seconds=2.6, fat=0.0):
    """fat: how far his belly gives when he lands on it."""
    return Body(HOME[who](), WEIGHT[who], fat=fat).run(
        seconds, muscle, [("head", 0.0, 0.03, head, where), ("chest", 0.015, length, chest, at)], goal
    )


def boone_ko_back():
    return drop("boone", lights_out(), (-22, 4, -24), (0, 0, -56), (0.05, 0.05, 0.18))


def boone_ko_front():
    return drop("boone", lights_out(0.05, 0.26, 0.25), (-18, 2, 6), (0, 0, 34), (0.05, -0.1, 0.10), length=0.12, seconds=2.9)


def truck_ko_back():
    return drop(
        "truck", locked(1.1, 1.2, 3.0, 0.6), (-8, 4, -26), (0, 0, -70), (0.05, 0, 0.1), (0.10, 0.03, 0.05), 0.15, tree(), 3.0
    )


def truck_ko_front():
    muscle = locked(1.15, 0.7, 0.8, 0.7)
    return drop("truck", muscle, (14, 2, 4), (0, 0, 36), (0, 0, 0), (0.10, 0.03, 0.05), 0.15, tree(), 3.2, fat=0.06)


# ---------------------------------------------------------------- still standing
def shaken(who, e, blows, hips, soft=0.5, neck=0.25, arms=0.4, back=0.45, stance=None, goal=None, gloves=False):
    """He keeps his feet: his hips follow a guide, and everything above them is weight and whatever muscle he has left.
    hips: keys for x, y, z, nod, turn, tilt. soft, neck, arms: how much strength the back, the neck and the arms keep (arms can
    also be keys over time).
    back: the part of the clip by which it has all returned. goal: what he is trying to do meanwhile."""
    stance = stance or HOME[who]
    guide = stance(e)
    guide.move(**{k: v for k, v in hips.items() if k in "xyz"}).bend(
        "Pelvis", **{k: v for k, v in hips.items() if k not in "xyz"}
    )
    dip = lambda k, back=back: [(0, 1), (0.02, k), (e * back * 0.6, k), (e * back, 1), (e, 1.15)]
    muscle = {"trunk": dip(soft), "neck": dip(neck), "arms": arms, "wrists": dip(0.5)}
    if not isinstance(arms, list):
        muscle["arms"] = dip(arms, min(back * 1.2, 0.9))
    return Body(stance(), WEIGHT[who], legs=False, gloves=gloves).run(e, muscle, blows, goal, guide)


def punch(side, push, chest, big=False):
    """A blow to the jaw and what goes on into his chest.
    side: +1 from his left (it sends his head to his right), -1 from his right, 0 straight on.
    big: on the point of the chin, with a man's weight behind it. It cracks the head round and drives him further back."""
    across, back = (0.60, 0.85) if big else (0.75, 0.65 if side else 1.0)
    aside, through = (0.45, 1.1) if big else (0.6, 1.0)
    at = (0.04, 0.08, 0.015 * side) if big else JAW[side]
    return [
        ("head", 0.0, 0.025, (-side * push * across, push * 0.1, -push * back), at),
        ("chest", 0.005, 0.05, (-side * chest * aside, 0, -chest * through), (0.11, 0.05, side * 0.10)),
    ]


def light(who, side):
    """Mostly his head, but his shoulders go with it and he rocks back on his heels: it has to be seen from across a room."""
    e, give, k = 0.62, 0.10 if who == "truck" else 0.13, HEFT[who]
    way = lambda v: [(0, 0), (0.14, v), (e, 0)]
    push, chest, soft = (31, 30, 0.46) if who == "truck" else (25 * k, 24 * k, 0.36)
    return shaken(
        who,
        e,
        punch(side, push, chest),
        {"x": way(-side * give * 0.6), "z": way(-give), "y": way(-give * 0.35), "turn": way(-side * 6)},
        soft=soft,
        neck=0.25,
        arms=0.2,
        back=0.55,
    )


def heavy(who, side):
    """The head goes, the back follows it, and then he's hurt: chin down, shoulders up, finding his hands."""
    e, give, k = 1.05, 0.16 if who == "truck" else 0.23, HEFT[who]
    way = lambda v: [(0, 0), (0.03, v * 0.02), (0.24, v), (0.56, v * 0.85), (e, 0)]
    push, chest, soft = (38, 36, 0.44) if who == "truck" else (30 * k, 46 * k, 0.26)
    hips = {
        "x": way(-side * give * 0.42),
        "z": way(-give * 1.12),
        "y": way(-give * 0.45),
        "turn": way(-side * 12),
        "tilt": way(side * 5),
    }
    hurt = HOME[who](e)
    w = hurt.c([(0, 0), (0.25, 0.3), (0.50, 1), (0.72, 0.9), (e, 0)])
    hurt.torso(nod=15 * w, turn=-side * 7 * w, tilt=side * 4 * w).bend("Head", nod=10 * w)
    for s, x in (("L", 1), ("R", -1)):
        hurt.bend(f"{s} Clavicle", tilt=-9 * x * w)
    return shaken(who, e, punch(side, push, chest, big=True), hips, soft=soft, neck=0.14, arms=0.06, back=0.60, goal=hurt)


def stagger(who):
    """His legs stop taking orders and his guard falls. For a moment he is out on his feet, his arms feeling for something to
    hold."""
    e, k = 1.40, HEFT[who]
    push, chest, soft = (42, 54, 0.36) if who == "truck" else (30 * k, 44 * k, 0.26)
    wide, low, ahead, nod = (0.56, 0.40, 0.30, 18) if who == "truck" else (0.40, 0.30, 0.32, 16)  # where his hands go
    hips = {
        "x": [(0, 0), (0.18, -0.05), (0.45, 0.08), (0.78, -0.05), (e, 0)],
        "z": [(0, 0), (0.05, -0.02), (0.36, -0.25), (0.72, -0.27), (1.10, -0.09), (e, 0)],
        "y": [(0, 0), (0.12, -0.02), (0.30, -0.165), (0.50, -0.08), (0.68, -0.14), (0.95, -0.05), (e, 0)],
        "tilt": [(0, 0), (0.22, 8), (0.50, -9), (0.80, 5), (e, 0)],
        "turn": [(0, 0), (0.25, -14), (0.60, 10), (e, 0)],
    }
    lost = HOME[who](e)
    w = lost.c([(0, 0), (0.25, 0.3), (0.50, 1), (0.90, 0.9), (1.25, 0)])
    lost.torso(nod=nod * w).bend("Head", nod=8 * w)
    for s, x in (("L", 1), ("R", -1)):
        lost.reach(s, lost.pos("Spine2") + (wide * x, -low, ahead), w=w, elbow=(x, -0.6, -0.4))
    arms = [(0, 1), (0.02, 0.04), (0.22, 0.05), (0.42, 0.25), (0.85, 0.32), (1.10, 1), (e, 1.15)]
    return shaken(who, e, punch(1, push, chest, big=True), hips, soft=soft, neck=0.12, arms=arms, back=0.70, goal=lost)


def to_body(who):
    """The air goes out of him: he folds over it, elbows in."""
    e, k = 0.70, HEFT[who]
    way = lambda v: [(0, 0), (0.12, v), (0.28, v * 0.85), (e, 0)]
    fold, dip = (42, 0.08) if who == "truck" else (30, 0.05)
    curl = HOME[who](e)
    w = curl.c(way(1.0))
    curl.torso(nod=fold * w, turn=6 * w)
    for s, x in (("L", 0.13), ("R", -0.11)):
        curl.reach(s, head_space(curl, x, -0.20, 0.20), w=0.8 * w)
    return shaken(
        who,
        e,
        [("belly", 0.0, 0.05, (0, 6, -48 * k), (0.05, 0.12, 0.03))],
        {"z": way(-0.09), "y": way(-dip), "nod": way(180 * dip)},
        soft=0.6,
        neck=0.3,
        arms=0.6,
        back=0.35,
        goal=curl,
    )


def from_behind(who):
    """Hands in his back: the head is late, then the feet have to catch up."""
    e, k = 0.85, HEFT[who]
    way = lambda v: [(0, 0), (0.18, v), (0.42, v * 0.8), (e, 0)]
    out = HOME[who](e)
    w = out.c([(0, 0), (0.12, 1), (0.35, 0.6), (e, 0)])
    for s, x in (("L", 0.27), ("R", -0.27)):
        out.reach(s, head_space(out, x, -0.22, 0.32), w=0.8 * w)
    return shaken(
        who,
        e,
        [("chest", 0.0, 0.10, (0, 0, 72 * k), (0.06, -0.12, 0))],
        {"z": way(0.17), "y": way(-0.05), "nod": way(8)},
        soft=0.35,
        neck=0.28,
        arms=0.22,
        back=0.5,
        goal=out,
    )


def to_leg(who):
    """The front leg is kicked away to the inside. He drops onto it, and the rest of him comes after."""
    e = 0.70
    way = lambda v: [(0, 0), (0.13, v), (0.26, v * 0.85), (e, 0)]
    return shaken(who, e, [], {"x": way(-0.05), "y": way(-0.075), "z": way(-0.02), "tilt": way(-8), "nod": way(7), "turn": way(-8)}, soft=0.45, neck=0.4, arms=0.25, back=0.5)


def on_the_guard(who="boone", stance=boone.shell):
    """He takes it on the forearms: his own gloves come back at him and it moves all of him, but his chin stays covered."""
    e, k = 0.55, HEFT[who]
    way = lambda v: [(0, 0), (0.10, v), (e, 0)]
    blows = [(f"{s} forearm", 0.0, 0.03, (0, 0.5 * k, -5 * k), (0.20, 0, 0)) for s in "LR"] + [
        ("head", 0.012, 0.03, (0, 1 * k, -5 * k), JAW[0]),
        ("chest", 0.01, 0.05, (0, 0, -34 * k), (0.08, 0.05, 0)),
    ]
    return shaken(
        who,
        e,
        blows,
        {"z": way(-0.09), "y": way(-0.03), "nod": way(-3)},
        soft=0.35,
        neck=0.8,
        arms=1.3,
        back=0.45,
        stance=stance,
        gloves=True,
    )


def bumped(who, back=2.4, up=1.5, lift=0.35):
    """A heavy man runs into him belly first. It takes him off his feet, they go out in front of him, and he comes down on the seat of his trousers.
    back, up: how fast that makes him, metres a second; lift: how high his feet come up in front of him."""
    e, mass = 1.9, WEIGHT[who]
    sits = HOME[who](e)
    w = sits.c([(0, 0), (0.04, 0), (0.18, 1), (e, 1)])
    feet = sits.feet()
    for f in feet.values():
        f.z, f.lift, f.pitch = f.z + (0.74 - f.z) * w, f.lift + lift * w, f.pitch * (1 - w) - 15 * w
    sits.torso(nod=12 * w).set_feet(feet)
    for s, x in (("L", 0.42), ("R", -0.42)):
        sits.reach(s, np.array([x, 0.95, -0.42]), w=0.9 * w)
    push = lambda part: (part, 0.0, 0.07, (0, 0.5 * up * mass, -0.5 * back * mass), (0.03, 0.10, 0))
    muscle = {"all": [(0, 1), (0.10, 0.9), (0.50, 0.6), (0.90, 0.30), (e, 0.2)], "neck": [(0, 0.5), (0.08, 0.4), (0.4, 0.9), (e, 0.5)], "arms": [(0, 0.8), (0.1, 0.4), (0.5, 0.4), (e, 0.15)]}
    return Body(HOME[who](), mass, fat=0.05).run(e, muscle, [push("pelvis"), push("belly")], sits)


KNOCKS = {
    "truck_bumped": lambda: bumped("truck"),
    "boone_ko_back": boone_ko_back,
    "boone_ko_front": boone_ko_front,
    "truck_ko_back": truck_ko_back,
    "truck_ko_front": truck_ko_front,
    "boone_guard_hit": on_the_guard,
}
for _who in HOME:
    KNOCKS.update({f"{_who}_hit_{n}": lambda w=_who, s=s: light(w, s) for n, s in (("l", 1), ("r", -1), ("f", 0))})
    KNOCKS.update({f"{_who}_hit_heavy_{n}": lambda w=_who, s=s: heavy(w, s) for n, s in (("l", 1), ("r", -1))})
    KNOCKS.update(
        {
            f"{_who}_{n}": lambda w=_who, f=f: f(w)
            for n, f in (("stagger", stagger), ("hit_body", to_body), ("shoved", from_behind))
        }
    )
for _who in BOXERS:
    KNOCKS[f"{_who}_hit_leg"] = lambda w=_who: to_leg(w)
    KNOCKS[f"{_who}_guard_hit"] = lambda w=_who: on_the_guard(w, striker.covered(HOME[w]))
KNOCKS["truck_hit_leg"] = lambda: to_leg("truck")
KNOCKS["truck_guard_hit"] = lambda: on_the_guard("truck", striker.covered(importlib.import_module("styles.truck").him))
