"""The common moves for somebody who does not stand like a boxer: the same blow or the same knock, at the same moment, but out of
his own posture and back into it. Without this a creature that crouches would jump up straight for every punch, and the four
friends would all throw Boone's.

A fighter says how he goes about it with  way = beast.Way(...)  and versus.py then makes everything in MOVES for him. DOWN is for
those whose body is so thick that they would sink into the ground when they fall."""

from dfio import BONES, Clip, fk, skin
from styles.kit import *

BLOWS = {"jab": "L", "right": "R", "hook": "L", "overhand": "R", "upper": "R", "body_l": "L", "body_r": "R"}  # the hand that lands
WIND = {"right": 0.85, "hook": 1.0, "body_r": 0.5, "body_l": 0.4, "overhand": 0.3, "upper": 0.3}  # which blows he swings himself up for: never the jab, that is how you tell them apart
KICKS = ("low_kick", "body_kick", "high_kick")
KNOCKS = ("hit_l", "hit_r", "hit_f", "hit_heavy_l", "hit_heavy_r", "stagger", "hit_body", "hit_leg", "shoved")
SLIPS = ("slip_l", "slip_r", "slip_b")
MOVES = {  # clip: (is it a loop, pictures a second)
    **{clip: (False, 60) for clip in (*BLOWS, *KICKS)},
    **{clip: (False, 30) for clip in (*KNOCKS, *SLIPS, "guard_hit")},
    **{clip: (True, 30) for clip in ("guard", "stance_tired")},
}
DOWN = {clip: (clip.startswith("lie"), 30) for clip in ("fall_back", "fall_front", "lie_back", "lie_front", "rise_back", "rise_front", "ko_back", "ko_front")}
BACK = [B[b] for b in ("Spine", "Spine1", "Spine2", "Neck", "Head", "L Clavicle", "R Clavicle")]
HIPS = [B["Bip01"], B["Pelvis"]]


def behind(home, left, right, **change):
    """The stance behind his own arms. left, right: the wrist (metres from the base of the neck), where the elbow points and
    where the palm faces, in plain directions (to his left, up, forward) whatever way his chest leans."""
    lower = home.like(**change)
    chest = chest_space(lower())[1][0]
    seen = lambda wrist, *turns: (chest @ np.asarray(wrist, float) / home.a, *(chest @ np.asarray(v, float) for v in turns))
    return lower.like(rows={"L": seen(*left), "R": seen(*right)})


class Way:
    """home, guard: how he stands, and how he stands behind his arms. rise: how far he gives up his own posture for a blow (0 to
    1), kick: the same for a kick, knock: when he is hit. follow: how much his loose arms are thrown about, lag: how many seconds
    they come after him. hand: what his fingers do when he hits. aside: how many degrees a long face turns away from his own fist,
    so that it passes beside the other man and not through him. heavy: he is knocked about like Truck, not like Boone. slow:
    over how many pictures the throw of a loose arm is drawn out. load: how far he winds up for a big blow, and how far it carries
    him past the hit. clear: his arms are kept out of his own body even when he punches (a fist that flies past a big jaw would be
    pushed aside by it, so not for those). leave: moves he does like everybody else."""

    def __init__(self, home, guard, rise=0.6, kick=0.7, knock=0.25, follow=0.8, lag=0.0, hand="fist", aside=0.0, heavy=False, slow=2.5, load=0.0, clear=False, leave=()):
        self.home, self.guard, self.rise, self.kick, self.knock, self.follow, self.lag = home, guard, rise, kick, knock, follow, lag
        self.hand, self.aside, self.heavy, self.slow, self.load, self.clear, self.leave = hand, aside, heavy, slow, load, clear, leave

    def common(self, clip, who=None):
        """The move everybody else makes, on his bones (or on who's), and the moments that matter in it."""
        for folder in ("vs", "truck" if self.heavy else "boone", "boone"):
            path = os.path.join(DEMO, "assets", "anim", folder, clip + ".dfa")
            if os.path.exists(path):
                return Motion.load(path, rig(who or self.home.who)), Clip.load(path).events


def stepping(m, home, take):
    """His own feet, going where the other man's went."""
    feet = {}
    for s, went in take.feet().items():
        f = home.feet[s].pick([0] * m.n)
        for part in ("x", "z", "yaw", "pitch", "roll", "lift"):
            v = getattr(went, part)
            setattr(f, part, getattr(f, part) + v - v[0])
        f.lift = np.maximum(f.lift, np.minimum(home.feet[s].lift, 0))  # long toes would dip into the ground when the heel comes up
        f.pitch = np.clip(f.pitch, -20, 65)
        feet[s] = f
    return m.set_feet(feet)


def thrown(m, home, take, side, follow, slow=2.5):
    """An arm that does nothing: where his stance has it, thrown about like the other man's, only heavier."""
    n, c = chest_space(take)
    seen = np.einsum("nj,nij->ni", take.world()[0][:, ARM[side][3]] - n, c)
    seen = blur(np.concatenate([np.repeat(seen[:1], 24, 0), seen, np.repeat(seen[-1:], 24, 0)]), slow)[24:-24]
    return home.arm(m, side, follow * (seen - seen[0]) / home.a)


def blow(way, clip):
    """A punch: out of his own posture, up and through at the hit, and down again."""
    (take, events), side, home = way.common(clip), BLOWS[clip], way.home
    hit, e = next(t for t, name in events if name == "hit"), take.seconds
    m = home(e)
    m.borrow(take, 1.0, TRUNK)
    m.mix(take, way.rise * m.c([(0, 0), (0.35 * hit, 0.3), (0.9 * hit, 1), (hit + 0.05, 1), (hit + 0.6 * (e - hit), 0.3), (e, 0)]), HIPS + BACK)
    x, load = 1 if side == "R" else -1, way.load * WIND.get(clip, 0)
    back, on = swell(m, (0.45 * hit, 1), (hit, 0)), swell(m, (0.7 * hit, 0), (hit, 0.7), (hit + 0.07, 1), (hit + 0.5 * (e - hit), 0.2))
    wind, through = load * back, load * on
    m.move(0, -0.045 * wind - 0.02 * through, -0.035 * wind + 0.04 * through)  # down and back into the rear leg, then all of it into the blow
    m.bend("Pelvis", turn=x * (-10 * wind + 9 * through)).torso(turn=x * (-18 * wind + 16 * through), nod=5 * through, eyes=0.85)
    stepping(m, home, take)
    for s in "LR":
        thrown(m, home, take, s, 0.3)
    # the hand goes where everybody's goes, to the height of a common man's head or ribs
    path, hand, i = take.world()[0], ARM[side][3], take.frame(hit)
    above = path[i, hand, 1] - way.common(clip, "boone")[0].world()[0][i, hand, 1]
    at = m.c([(0, 0), (0.5 * hit, 0.5), (0.95 * hit, 1), (hit + 0.04, 1), (hit + 0.6 * (e - hit), 0.3), (e, 0)])
    m.mix(take, at, ARM[side][1:]).reach(side, path[:, hand] - [0, above, 0], w=at)
    if load:  # the fist goes back first, elbow out behind him, but never so near his shoulder that the elbow whips round
        root = m.pos(f"{side} UpperArm")
        away = m.pos(f"{side} Hand") + load * home.a * np.array([-0.13 * x, -0.07, -0.21]) - root
        far = np.linalg.norm(away, axis=-1, keepdims=True)
        m.reach(side, root + away / far * (far**4 + (0.27 * home.a) ** 4) ** 0.25, w=back, elbow=(-0.8 * x, -0.75, -0.3))
        P, Q = m.world()  # and the elbow comes round in one sweep
        m.reach(side, P[:, hand], elbow=unit(blur(m._points(P, Q, ARM[side][1], hand), 3.0)))
    past = way.aside * at * (1 if side == "R" else -1)
    m.bend("Neck", turn=0.4 * past).bend("Head", turn=0.6 * past)
    own = home.fingers["LR".index(side)]
    closed = [(0, own), (0.5 * hit, way.hand), (hit + 0.08, way.hand), (e, own)]
    m.hands(closed if side == "L" else home.fingers[0], closed if side == "R" else home.fingers[1])
    return m


def kick(way, clip):
    """A kick: the hips and the legs do what everybody's do, the rest of him stays himself as far as it can."""
    (take, events), home = way.common(clip), way.home
    hit, e = next(t for t, name in events if name == "hit"), take.seconds
    m = home(e)
    m.borrow(take, 1.0, TRUNK)
    w = m.c([(0, 0), (0.6 * hit, 0.8), (0.9 * hit, 1), (hit + 0.05, 1), (hit + 0.6 * (e - hit), 0.35), (e, 0)])
    m.mix(take, w, HIPS).mix(take, way.kick * w, BACK)
    stepping(m, home, take)
    air = m.t[take.feet()["R"].lift > 0.03]
    m.mix(take, bump(m, air[0] - 0.05, air[0] + 0.05, air[-1] - 0.06, air[-1] + 0.04), LEG["R"])
    for s in "LR":
        thrown(m, home, take, s, 0.6 * way.follow, way.slow)
    return m.hands(*home.fingers)


def knock(way, clip, home, k):
    """He is hit, or gets out of the way: his body does what everybody's does, seen from where his was."""
    take, _ = way.common(clip)
    e = take.seconds
    m = home(e)
    m.borrow(take, 1.0, [*TRUNK, B["Head"]])
    m.mix(take, k * bump(m, 0.0, 0.25 * e, 0.5 * e, 0.95 * e), HIPS + BACK)
    stepping(m, home, take)
    for s in "LR":
        thrown(m, home, take, s, way.follow, way.slow)
    return m.hands(*home.fingers)


def guard(home):
    """Behind his own arms, small and still, but breathing."""
    m = home(2.4)
    m.move(waves(m, (0.012, 1, 0)), waves(m, (0.008, 2, 0.2)), 0)
    m.torso(nod=waves(m, (1.6, 2, 0.35)), tilt=waves(m, (1.5, 1, 0.1)), eyes=0.6)
    give = lambda p: np.stack([0 * m.t, waves(m, (0.008, 2, p)), waves(m, (0.008, 1, 1.3 * p))], -1)
    return close(home.planted(home.finish(m, give(0.5), give(0.65))))


def tired(home):
    """The same stance with the air gone out of it: everything hangs, and every breath lifts the whole of him."""
    (x, y, z), (nod, turn, tilt), (yaw, pitch, side) = home.hip, home.back, home.face
    m = home.like(hip=(x, y - 0.06, z), back=(nod + 12, turn, tilt + 2))(2.8)
    a = around(m, 2)
    fill = 0.5 - 0.5 * np.cos(a + 0.35 * np.sin(a))  # in fast, out slowly
    m.move(waves(m, (0.035, 1, 0.1)), 0.040 * fill, 0.015 * fill).torso(nod=-15 * fill + 4, tilt=waves(m, (3.5, 1, 0.3)), eyes=0.2)
    for s, x in (("L", 1), ("R", -1)):
        m.bend(f"{s} Clavicle", tilt=11.0 * x * fill)
    n, c = chest_space(m)
    sag = np.einsum("nij,nj->ni", c, np.stack([0 * a, -0.10 + 0.03 * fill, 0 * a], -1)) / home.a  # straight down, however he leans
    home.finish(m, sag, sag, face=(yaw + waves(m, (5, 1, 0.5)), pitch + 16 - 20 * fill, side))
    return dangling(close(home.planted(m)), 0.08)


def down(way, clip):
    """Falling, lying there and getting up again, for a body much thicker than the man's who fell for everybody: it comes to lie on
    the ground and not in it. The hips stay that much higher, a hump props his back up, hands and feet still reach down, and a long
    face is turned until its jaw lies flat."""
    m, events = way.common(clip)
    r, loop = m.rig, clip.startswith("lie")
    feet, e = m.feet(), m.seconds
    if clip.startswith("rise"):  # up into his own stance; the last step of each foot goes to where he puts it
        own = way.home().pick([0] * m.n)
        m.mix(own, ease((m.t - e + 0.50) / 0.44))
        for s, f in own.feet().items():
            step = ease((m.t - e + (0.40 if (s, clip) == ("R", "rise_front") else 0.25)) / 0.21)
            feet[s] = feet[s].mix(f, step)
            feet[s].lift = feet[s].lift + 0.03 * way.home.k * np.sin(np.pi * step)
    P, _ = m.world()
    hands = {s: P[:, B[f"{s} Hand"]] for s in "LR"}
    legs = {s: np.linalg.norm(P[:, LEG[s][2]] - P[:, LEG[s][0]], axis=1) for s in "LR"}

    def under(bones, give):
        """How deep the flesh on these bones is under the ground."""
        part = m._skin_of([B[b] for b in bones], gap=0.02)
        at = fk(r.mesh, m.hip / r.H, m.rot)
        return np.array([max(-skin(part, *at, i)[:, 1].min() - give, 0) for i in range(m.n)])

    give = 0.035 * way.home.k  # flesh and fur press flat
    m.hip[:, 1] += m._ahead(under(("Pelvis", "Spine"), give), 0.10, loop)
    back = m._skin_of([B["Spine1"], B["Spine2"]], gap=0.02)
    for bone in ("Spine", "Spine1", "Spine"):  # a hump props him up
        m._raise(bone, 0, 0.10, give, back)
    P, _ = m.world()
    for s, f in feet.items():
        th, ca, fo, to = LEG[s]
        f.lift = np.maximum(f.lift, 0)
        reach = np.maximum(0.97 * (np.linalg.norm(r.off[ca]) + np.linalg.norm(r.off[fo])), legs[s])
        drop = P[:, th, 1] - (P[:, fo, 1] - P[:, to, 1]) - f.lift  # from his hip down to where the ankle will be
        out = np.stack([f.x, f.z], -1) + (P[:, fo] - P[:, to])[:, [0, 2]] - P[:, th][:, [0, 2]]
        far = np.linalg.norm(out, axis=1)
        near = np.minimum(far, np.sqrt(np.maximum(reach**2 - drop**2, 0.01)))
        pull = out * ((near - far) / np.maximum(far, 1e-3))[:, None]
        f.x, f.z, f.knee = f.x + pull[:, 0], f.z + pull[:, 1], unit(blur(f.knee, 5, loop))
    m.set_feet(feet)
    flat = 1 - ease((m.hip[:, 1] / r.H - 0.28) / 0.15)  # a thick calf lies on the ground too, but not while he still kneels
    for s, f in feet.items():
        f.lift = f.lift + flat * m._ahead(under((f"{s} Calf", f"{s} Foot"), 0.02), 0.12, loop)
    m.set_feet(feet)
    for s, at in hands.items():
        m.reach(s, at, w=blur(1 - ease((at[:, 1] / way.home.k - 0.09) / 0.30), 4, loop))
        for bone in ("UpperArm", "Forearm", "UpperArm", "Forearm"):
            m._raise(f"{s} {bone}", 0, 0.18, 0.01)
        soften(m, 2.5, bones=ARMS[s])
    jaw = [b for b in range(N, len(r.mesh.parent)) if r.mesh.parent[b] == B["Head"]]
    head = m._skin_of([B["Neck"], B["Head"], *jaw], gap=0.015)
    for bone in ("Neck", "Head", "Neck", "Head"):
        m._raise(bone, 0, 0.10, 0.01, head)
    for t, name in events:
        m.event(t, name)
    m.touching = True
    return close(m) if loop else m


def make(way, clip):
    if clip == "guard":
        return guard(way.guard)
    if clip == "stance_tired":
        return tired(way.home)
    if clip in BLOWS or clip in KICKS:
        m = soften((blow if clip in BLOWS else kick)(way, clip), 0.9)
        m.touching = clip in BLOWS and not way.clear
    elif clip == "guard_hit":
        m = knock(way, clip, way.guard, 0.0)
    else:
        m = knock(way, clip, way.home, way.knock if clip in KNOCKS else 0.4)
        m.touching = clip == "hit_body"  # a hand that goes to the belly may stay there
    if way.lag:
        m.late([ARM[s][k] for s in "LR" if s != BLOWS.get(clip) for k in (2, 3)], way.lag, wrap=False)
    if clip == "hit_leg":  # he drops onto that leg, and a hand that hangs low stops at the ground
        for s in "LR":
            P = m.world()[0]
            low = P[:, [i for i, b in enumerate(BONES) if b.startswith(s) and ("Hand" in b or "Finger" in b)], 1].min(1)
            up = blur(np.maximum(0.03 - low, 0), 2.0) * 1.3
            if up.max() > 0.005:
                m.reach(s, P[:, ARM[s][3]] + up[:, None] * [0, 1, 0], w=np.minimum(up / 0.01, 1))
    for t, name in way.common(clip)[1]:
        m.event(t, name)
    return m
