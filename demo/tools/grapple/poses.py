"""The words used to describe a pose. A key pose is two lists of these, one per man; see moves/ for what that reads like.

Places are in metres from the clip's anchor (see src/fight/bout.h). Turns are in degrees and measured from "facing the other man":
turn = to his left, lean = forward, tip = toward his left shoulder, roll = about his own spine (to his left).
Each word returns a Hold: something to keep true, how strongly, and whether it lasts between two keys that both ask for it.
"""
import numpy as np
from people import CORE, J, B, man
from solver import DEG, WHO, exp, log, unit, left_jac_inv, NV

FACING = {"boone": 0.0, "truck": 180.0}


def rx(a): return exp(np.array([a * DEG, 0, 0]))
def ry(a): return exp(np.array([0, a * DEG, 0]))
def rz(a): return exp(np.array([0, 0, a * DEG]))
def facing(who, turn=0, lean=0, tip=0, roll=0): return ry(FACING[who] + turn) @ rx(lean) @ rz(-tip) @ ry(roll)


# ---------------------------------------------------------------- places on the skin
def spots(m):
    """name -> (bone, share along it, way out, side step). Way is in the bind pose: x his left, y up, z his front."""
    t = {"chest": ("Spine2", .45, (0, 0, 1)), "belly": ("Spine1", .2, (0, 0, 1)), "belt": ("Spine", .3, (0, 0, 1)),
        "crotch": ("Bip01", 0, (0, -1, .15)), "upper back": ("Spine2", .55, (0, 0, -1)), "mid back": ("Spine2", .0, (0, 0, -1)),
        "low back": ("Spine1", .1, (0, 0, -1)), "tail": ("Bip01", .0, (0, -.35, -1)), "forehead": ("Head", .72, (0, 0, 1)),
        "face": ("Head", .42, (0, 0, 1)), "chin": ("Head", .08, (0, -.2, 1)), "crown": ("Head", .6, (0, 1, 0)), "back head": ("Head", .6, (0, 0, -1)),
        "nape": ("Neck", .7, (0, 0, -1)), "throat": ("Neck", .8, (0, 0, 1))}
    for s, k in (("L", 1), ("R", -1)):
        q = lambda n: [np.array(a) for a in axes(m, f"{s} {n}")]
        hx, hy, hz = q("Hand"); fx, fy, fz = q("Forearm"); thumb = -k * hz
        t.update({f"{s} palm": (f"{s} Hand", .80, hy), f"{s} heel of hand": (f"{s} Hand", .25, hy), f"{s} back of hand": (f"{s} Hand", .7, -hy),
            f"{s} knuckles": (f"{s} Hand", 1.05, hx), f"{s} web": (f"{s} Hand", .75, thumb), f"{s} edge of hand": (f"{s} Hand", .6, -thumb),
            f"{s} elbow": (f"{s} Forearm", .02, fy), f"{s} forearm": (f"{s} Forearm", .5, fy), f"{s} inner forearm": (f"{s} Forearm", .55, hy),
            f"{s} outer forearm": (f"{s} Forearm", .5, -hy), f"{s} thumb side forearm": (f"{s} Forearm", .6, -fy),
            f"{s} wrist": (f"{s} Forearm", .93, hy), f"{s} back of wrist": (f"{s} Forearm", .93, -hy),
            f"{s} biceps": (f"{s} UpperArm", .55, (0, 0, 1)), f"{s} triceps": (f"{s} UpperArm", .55, (0, 0, -1)),
            f"{s} inner arm": (f"{s} UpperArm", .6, (-k * .7, -.7, 0)), f"{s} shoulder": (f"{s} UpperArm", .0, (.35 * k, .2, 1)),
            f"{s} top of shoulder": (f"{s} Clavicle", .75, (0, 1, 0)), f"{s} side of shoulder": (f"{s} UpperArm", .02, (k, .3, 0)),
            f"{s} trap": (f"{s} Clavicle", .2, (0, 1, 0)), f"{s} armpit": (f"{s} UpperArm", .2, (0, -1, .2)),
            f"{s} pec": ("Spine2", .5, (0, 0, 1), (.09 * k, 0, 0)), f"{s} ribs": ("Spine2", .15, (k, 0, .1)), f"{s} side": ("Spine1", .3, (k, 0, .1)),
            f"{s} belly": ("Spine1", .1, (.55 * k, 0, 1)), f"{s} hip": ("Bip01", .1, (k, 0, .1)),
            f"{s} hip crease": ("Bip01", .05, (0, 0, 1), (.09 * k, 0, 0)), f"{s} butt": ("Bip01", .0, (0, -.1, -1), (.08 * k, 0, 0)),
            f"{s} shoulder blade": ("Spine2", .6, (0, 0, -1), (.09 * k, 0, 0)), f"{s} thigh": (f"{s} Thigh", .5, (0, 0, 1)),
            f"{s} hamstring": (f"{s} Thigh", .72, (0, 0, -1)), f"{s} inner thigh": (f"{s} Thigh", .5, (-k, 0, 0)),
            f"{s} outer thigh": (f"{s} Thigh", .6, (k, 0, 0)), f"{s} knee": (f"{s} Calf", .03, (0, 0, 1)),
            f"{s} back of knee": (f"{s} Thigh", .95, (0, 0, -1)), f"{s} inner knee": (f"{s} Thigh", .95, (-k, 0, 0)),
            f"{s} shin": (f"{s} Calf", .4, (0, 0, 1)), f"{s} calf": (f"{s} Calf", .35, (0, 0, -1)), f"{s} inner shin": (f"{s} Calf", .5, (-k, 0, 0)),
            f"{s} instep": (f"{s} Foot", .55, (0, 1, 0)), f"{s} head side": ("Head", .55, (k, 0, 0)), f"{s} neck": ("Neck", .7, (k, 0, 0)),
            f"{s} jaw": ("Head", .15, (.6 * k, 0, 1)), f"{s} cheekbone": ("Head", .51, (.75 * k, 0, 1))})
    return t
def axes(m, name): import dfio; return [dfio.qrot(m.bind_q[J[name]], e) for e in np.eye(3)]
_spot = {}
def spot(name):
    """'truck L ribs' -> (which man, bone, offset, outward way)."""
    if name not in _spot:
        who, place = name.split(" ", 1)
        m = man(who)
        d = spots(m)[place]
        b, o, w = m.spot(d[0], d[1], d[2], d[3] if len(d) > 3 else (0, 0, 0))
        _spot[name] = (WHO.index(who), b, o, w)
    return _spot[name]
def sole(who, side):
    """Heel, ball and toe tip of a foot, on the bottom of the sole."""
    m = man(who)
    k = m.hip_height / .9
    ank, ball = m.bind_p[B[f"{side} Foot"]], m.bind_p[B[f"{side} Toe0"]]
    f = unit((ball - ank) * [1, 0, 1])
    heel = ank * [1, 0, 1] - f * .065 * k
    return heel - ank, ball * [1, 0, 1] - ank, ball * [1, 0, 1] + f * .055 * k - ball, f


# ---------------------------------------------------------------- holds
class Hold:
    """One thing to keep true. w is its strength in each frame (set when a clip is put together)."""
    name = ""; lasting = False
    @property
    def slot(self): return self.__dict__.get("_slot") or slot_of(self.name)
    @slot.setter
    def slot(self, v): self._slot = v
    def __init__(self): self.w = None; self.off = None
    def miss(self, k, S, f): return None                     # how far off it is in frame f, in a form that can be blended
    # the misses v at the key frames t, blended for the frames f
    def between(self, f, t, v):
        return np.stack([np.interp(f, t, v[:, c]) for c in range(v.shape[1])], 1)
    def weights(self, F): return np.full(F, 1.0) if self.w is None else self.w
    def frames(self, S): w = self.weights(S.F); f = np.nonzero(w > 1e-4)[0]; return f, w[f]

class Touch(Hold):
    """Two places on the skin meet, facing each other. press = metres they sink in; slip = how loosely they may slide along the skin."""
    lasting = True
    def __init__(self, a, b, strength=1.0, press=0.0, slip=0.0, flat=.35):
        super().__init__()
        self.a, self.b = spot(a), spot(b)
        self.name = f"{a} > {b}"
        self.s = 230.0 * strength
        self.press, self.slip, self.flat = press, slip, flat
        # A hand on an arm or a shin lies across it, so that the fingers can go round.
        i, j = self.a[0], self.b[0]
        limb = CORE[self.b[1]]
        self.across = None if not (a.endswith(" palm") and limb.split()[-1] in ("UpperArm", "Forearm", "Calf")) else (axes(man(WHO[i]),
            CORE[self.a[1]])[0], axes(man(WHO[j]), limb)[0], 14.0 * strength)
    def rows(self, S, k, add):
        f, w = self.frames(S)
        if not len(f): return
        (i, b1, o1, n1), (j, b2, o2, n2) = self.a, self.b; d = S.at(k, i, b1, o1, f) - S.at(k, j, b2, o2, f); n = S.way(k, j, b2, n2, f)
        if self.off is not None: d = d - S.way(k, j, b2, self.off[f, :3], f)
        t = 1 / (1 + self.slip / .01); M = (np.eye(3) * t + (1 - t) * n[:, :, None] * n[:, None, :]) * (self.s * w)[:, None, None]
        r = np.einsum("nij,nj->ni", M, d + (n * self.press if self.off is None else 0))
        add(f, r, lambda: M @ (S.jac_point(k, i, b1, o1, f) - S.jac_point(k, j, b2, o2, f)))
        if self.across is not None:
            u, v, g = self.across
            U, V = S.way(k, i, b1, u, f), S.way(k, j, b2, v, f)
            add(f, (g * w * (np.sum(U * V, 1) - (0 if self.off is None else self.off[f, 3])))[:, None], lambda: (g * w)[:, None,
                None] * (np.einsum("ni,nij->nj", V, S.jac_way(k, i, b1, u, f)) + np.einsum("ni,nij->nj", U, S.jac_way(k, j, b2, v, f)))[:, None])
        if self.flat and self.off is None:
            h = 25 * self.flat * w
            add(f, (S.way(k, i, b1, n1, f) + n) * h[:, None], lambda: h[:, None, None] * (S.jac_way(k, i, b1, n1, f) + S.jac_way(k, j, b2, n2, f)))
    def error(self, k, S): (i, b1, o1, _), (j, b2, o2, _) = self.a, self.b; return np.linalg.norm(S.at(k, i, b1, o1) - S.at(k, j, b2, o2), axis=-1)
    def miss(self, k, S, f):
        (i, b1, o1, _), (j, b2, o2, _) = self.a, self.b
        tilt = 0.0 if self.across is None else float(S.way(k, i, b1, self.across[0], f) @ S.way(k, j, b2, self.across[1], f))
        return np.append(k["D"][f, j, b2].T @ (S.at(k, i, b1, o1, f) - S.at(k, j, b2, o2, f)), tilt)

class Grab(Touch):
    """A hand closes round an arm or a leg, from whichever side comes easiest. t = how far along the limb."""
    def __init__(self, a, limb, t=.5, strength=1.0, slip=.02, across=1.0):
        who, part = limb.split(" ", 1)
        m = man(who)
        bone = {"arm": "UpperArm", "forearm": "Forearm", "wrist": "Forearm", "thigh": "Thigh", "shin": "Calf"}[part[2:]]
        b = J[f"{part[0]} {bone}"]
        c = m.cap[f"{part[0]} " + {"UpperArm": "upperarm", "Forearm": "forearm", "Thigh": "thigh", "Calf": "shin"}[bone]]
        L = m.cap_b[c] - m.cap_a[c]
        Hold.__init__(self)
        self.a = spot(a)
        self.b = (WHO.index(who), b, m.cap_a[c] + L * t, np.zeros(3))
        self.v = unit(L)
        self.r = m.girth(CORE[b], t) + .002
        self.name = f"{a} > {limb}"
        self.s = 230.0 * strength
        self.press, self.slip, self.flat = 0, slip, .5
        self.across = (axes(man(WHO[self.a[0]]), CORE[self.a[1]])[0], self.v, 14.0 * strength * across)
    def parts(self, S, k, f):
        (i, b1, o1, _), (j, b2, o2, _) = self.a, self.b
        v = S.way(k, j, b2, self.v, f)
        p, c = S.at(k, i, b1, o1, f), S.at(k, j, b2, o2, f)
        d = p - c
        al = np.sum(d * v, 1)
        rad = d - v * al[:, None]
        rr = np.linalg.norm(rad, axis=1)
        return v, d, al, rr, rad / np.maximum(rr, 1e-6)[:, None]
    def rows(self, S, k, add):
        if self.off is not None: return super().rows(S, k, add)
        f, w = self.frames(S)
        if not len(f): return
        (i, b1, o1, n1), (j, b2, o2, _) = self.a, self.b
        v, d, al, rr, e = self.parts(S, k, f)
        near = o2 + self.v * al[:, None]
        t = 1 / (1 + self.slip / .01)
        g, q = self.s * w, 25 * self.flat * w
        Jd = lambda: S.jac_point(k, i, b1, o1, f) - S.jac_point(k, j, b2, near, f); dot = lambda a, B: np.einsum("ni,nij->nj", a, B)
        add(f, np.stack([g * (rr - self.r), g * t * al], 1), lambda: np.stack([g[:, None] * dot(e, Jd()),
            (g * t)[:, None] * (dot(v, S.jac_point(k, i, b1, o1, f) - S.jac_point(k, j, b2, o2, f)) + dot(d, S.jac_way(k, j, b2, self.v, f)))], 1))
        add(f, q[:, None] * (S.way(k, i, b1, n1, f) + e), lambda: q[:, None, None] * (S.jac_way(k, i, b1, n1, f)
            + (np.eye(3) - e[:, :, None] * e[:, None, :]) @ Jd() / np.maximum(rr, .02)[:, None, None]))
        u, _, h = self.across
        U = S.way(k, i, b1, u, f)
        add(f, (h * w * np.sum(U * v, 1))[:, None],
            lambda: (h * w)[:, None, None] * (dot(v, S.jac_way(k, i, b1, u, f)) + dot(U, S.jac_way(k, j, b2, self.v, f)))[:, None])
    def between(self, f, t, v):
        """Between two keys the hand goes round the limb, never through it."""
        u = unit(np.cross(self.v, (.3, .5, .8)))
        q = np.cross(self.v, u)
        a = np.unwrap(np.arctan2(v[:, :3] @ q, v[:, :3] @ u))
        r = np.hypot(v[:, :3] @ q, v[:, :3] @ u)
        al, a, r, tilt = (np.interp(f, t, x) for x in (v[:, :3] @ self.v, a, r, v[:, 3]))
        return np.column_stack([al[:, None] * self.v + r[:, None] * (np.cos(a)[:, None] * u + np.sin(a)[:, None] * q), tilt])
    def error(self, k, S): _, _, al, rr, _ = self.parts(S, k, np.arange(S.F)); return np.hypot(rr - self.r, np.maximum(np.abs(al) - self.slip, 0))

class Put(Hold):
    """A place on a body goes to a point in the world. mask picks which of x, y, z matter."""
    def __init__(self, who, bone, offset, point, strength=1.0, mask=(1, 1, 1), name="", lasting=False):
        super().__init__()
        self.i, self.b, self.o = WHO.index(who), bone if isinstance(bone, int) else J[bone], np.asarray(offset, float)
        self.p = np.asarray(point, float)
        self.s = 230.0 * strength * np.asarray(mask, float)
        self.name, self.lasting = name, lasting
    def rows(self, S, k, add):
        f, w = self.frames(S)
        if not len(f): return
        g = self.s[None] * w[:, None]
        p = (self.p if self.p.ndim == 1 else self.p[f]) + (0 if self.off is None else self.off[f])
        add(f, g * (S.at(k, self.i, self.b, self.o, f) - p), lambda: g[:, :, None] * S.jac_point(k, self.i, self.b, self.o, f))
    def error(self, k, S): return np.linalg.norm((S.at(k, self.i, self.b, self.o) - self.p) * (self.s > 0), axis=-1)
    def miss(self, k, S, f): return S.at(k, self.i, self.b, self.o, f) - self.p if self.p.ndim == 1 else None

class Aim(Hold):
    """A direction fixed to a bone points along a direction in the world."""
    def __init__(self, who, bone, v, to, strength=1.0, name="", lasting=False):
        super().__init__()
        self.i, self.b, self.v, self.to = WHO.index(who), bone if isinstance(bone, int) else J[bone], unit(v), unit(to)
        self.s = 25.0 * strength
        self.name, self.lasting = name, lasting
    def rows(self, S, k, add):
        f, w = self.frames(S)
        if not len(f): return
        g = self.s * w[:, None]
        to = (self.to if self.to.ndim == 1 else self.to[f]) + (0 if self.off is None else self.off[f])
        add(f, g * (S.way(k, self.i, self.b, self.v, f) - to), lambda: g[:, :, None] * S.jac_way(k, self.i, self.b, self.v, f))
    def miss(self, k, S, f): return S.way(k, self.i, self.b, self.v, f) - self.to

class Turn(Hold):
    """The whole turn of a bone in the world."""
    def __init__(self, who, bone, R, strength=1.0, name=""):
        super().__init__()
        self.i, self.b, self.R = WHO.index(who), J[bone], np.asarray(R, float)
        self.s = 18.0 * strength
        self.name = name
    def rows(self, S, k, add):
        f, w = self.frames(S)
        if not len(f): return
        g = self.s * w
        D = k["D"][f, self.i, self.b]
        T = self.R if self.R.ndim == 2 else self.R[f]
        r = log(np.swapaxes(np.broadcast_to(T, D.shape), -1, -2) @ D)
        def Jf():
            L = left_jac_inv(r) @ np.swapaxes(np.broadcast_to(T, D.shape), -1, -2)
            out = np.zeros((len(f), 3, 2 * NV))
            s = self.i * NV + 3
            m = S.men[self.i]
            ax = k["ax"][f, self.i] * m.affects[self.b][None, :, None, None]
            out[:, :, s:s + NV - 3] = np.moveaxis(L[:, None] @ ax, 1, 2).reshape(len(f), 3, -1)
            return g[:, None, None] * out
        add(f, g[:, None] * r, Jf)

class Look(Hold):
    """Eyes on a place: a spot on the other man, or a point."""
    def __init__(self, who, at, strength=1.0, down=8):
        super().__init__()
        self.i = WHO.index(who)
        self.at_ = spot(at) if isinstance(at, str) else np.asarray(at, float)
        self.s = 11.0 * strength
        self.v = rx(down) @ np.array([0, 0, 1.0])
        self.name = f"{who} look"
    def rows(self, S, k, add):
        f, w = self.frames(S)
        if not len(f): return
        b = J["Head"]
        eye = S.at(k, self.i, b, np.array([0, .10, .06]), f)
        p = S.at(k, self.at_[0], self.at_[1], self.at_[2], f) if isinstance(self.at_, tuple) else self.at_
        g = self.s * w[:, None]
        add(f, g * (S.way(k, self.i, b, self.v, f) - unit(p - eye)), lambda: g[:, :, None] * S.jac_way(k, self.i, b, self.v, f))

class Balance(Hold):
    """One man's (or both men's) weight sits over a point on the ground."""
    def __init__(self, who, point, strength=1.0, height=None):
        super().__init__()
        self.who = who
        self.p = np.array([point[0], height or 0, point[-1]], float)
        self.s = 60.0 * strength * np.array([1, 0 if height is None else 1, 1.0])
        self.name = f"{who} weight"
    def rows(self, S, k, add):
        f, w = self.frames(S)
        if not len(f): return
        c, Jc = weight_at(S, k, self.who, f, True); g = self.s[None] * w[:, None]; add(f, g * (c - self.p), lambda: g[:, :, None] * Jc())

def weight_at(S, k, who, f=slice(None), jac=False):
    """Centre of mass of 'boone', 'truck' or 'both'."""
    men = [i for i in range(2) if who in (WHO[i], "both")]; total = sum(S.men[i].mass for i in men); c = 0
    for i in men:
        m = S.men[i]
        X = k["X"][f, i][:, m.com_bone] + np.einsum("fcij,cj->fci", k["D"][f, i][:, m.com_bone], m.com_at)
        c = c + np.einsum("c,fci->fi", m.com_w, X) * m.mass / total
    if not jac: return c
    def Jc():
        out = 0
        for i in men:
            m = S.men[i]
            for b, o, w in zip(m.com_bone, m.com_at, m.com_w): out = out + S.jac_point(k, i, b, o, f) * w * m.mass / total
        return out
    return c, Jc


# ---------------------------------------------------------------- the words
class Words:
    """Everything one man can be told to do. moves/ files use the two ready-made ones, B_ (Boone) and T_ (Truck)."""
    def __init__(self, who): self.who = who; self.m = man(who)
    def hips(self, x=None, y=None, z=None, turn=None, lean=0, tip=0, roll=0, w=1.0, w_turn=None):
        out = [];
        if x is not None or y is not None or z is not None:
            out.append(Put(self.who, "Bip01", (0, 0, 0), (x or 0, y or 0, z or 0), .55 * w, [v is not None for v in (x, y, z)], f"{self.who} hips"))
        if turn is not None:
            out.append(Turn(self.who, "Bip01", facing(self.who, turn, lean, tip, roll), 1.4 * (w if w_turn is None else w_turn),
                f"{self.who} hips turn"))
        return out
    def frame(self, x, z, turn):
        """Places and directions as the man himself sees them, standing at x, z: f(left, up, front) -> world; f.way for directions."""
        R = facing(self.who, turn)
        f = lambda l, u, a: tuple(np.array([x, 0, z]) + R @ np.array([l, u, a], float))
        f.way = lambda l, u, a: tuple(R @ np.array([l, u, a], float))
        f.turn = turn
        return f
    def chest(self, turn=0, lean=0, tip=0, roll=0, w=1.0):
        return [Turn(self.who, "Spine2", facing(self.who, turn, lean, tip, roll), 1.4 * w, f"{self.who} chest turn")]
    def head(self, turn=0, lean=0, tip=0, roll=0, w=1.0):
        return [Turn(self.who, "Head", facing(self.who, turn, lean, tip, roll), .9 * w, f"{self.who} head turn")]
    def look(self, at, w=1.0, down=8): return [Look(self.who, at, w, down)]
    def foot(self, s, x, z, turn=0, kind="flat", y=0, w=1.0, lasting=True):
        """A foot on the ground with its ball at x, z. kind: flat, ball (heel up), edge (inside edge), toes (kneeling, toes tucked), laces
        (kneeling, top of the foot down), heel, air."""
        heel, ball, toe, f = sole(self.who, s)
        L = np.linalg.norm(ball - heel)
        d = ry(FACING[self.who] + turn) @ np.array([0, 0, 1.0])
        b = np.array([x, y, z], float)
        nm = f"{self.who} {s} foot"
        F, up = f"{s} Foot", (0, 1.0, 0)
        out = [Put(self.who, F, ball, b, w, name=nm + " ball", lasting=lasting)]
        lift = {"flat": 0, "edge": .02, "ball": .5, "toes": 1.25, "laces": 2.45, "heel": -.45, "air": 0}[kind] if isinstance(kind, str) else kind
        b[1] += .042 if lift > 2 else 0
        way = d * np.cos(lift) - np.array(up) * np.sin(lift); out.append(Put(self.who, F, heel, b - way * L, w, name=nm + " heel", lasting=lasting))
        out.append(Aim(self.who, F, (1, 0, 0), np.cross((0, 1, 0), d), .8 * w, nm + " level", lasting))
        if kind in ("ball", "toes"): out.append(Aim(self.who, f"{s} Toe0", f, d, .8 * w, nm + " toe", lasting))
        return out
    def ankle(self, s, x, y, z, toe=None, w=1.0):
        """A foot in the air (or anywhere): where the ankle is, and which way the toes point."""
        out = [Put(self.who, f"{s} Foot", (0, 0, 0), (x, y, z), w, name=f"{self.who} {s} ankle")]
        if toe is not None: out.append(Aim(self.who, f"{s} Foot", sole(self.who, s)[3], toe, .6 * w, f"{self.who} {s} toe way"))
        return out
    def knee(self, s, x=None, z=None, y=None, w=1.0, lasting=None):
        """A knee: on the ground at x, z (no y), or anywhere at all."""
        ground = y is None; sp = spot(f"{self.who} {s} knee"); m = [x is not None, True, z is not None]
        if ground:
            r = man(self.who).cap_rb[man(self.who).cap[f"{s} thigh"]]
            return [Put(self.who, f"{s} Calf", (0, 0, 0), (x or 0, r * .92, z or 0), w * .8, m, f"{self.who} {s} knee", True if lasting is None
                else lasting)]
        return [Put(self.who, f"{s} Calf", (0, 0, 0), (x or 0, y, z or 0), w * .5, m, f"{self.who} {s} knee", bool(lasting))]
    def knee_way(self, s, to, w=1.0): return [Aim(self.who, f"{s} Calf", (0, 0, 1), to, .5 * w, f"{self.who} {s} knee way")]
    def elbow(self, s, x=None, y=None, z=None, w=1.0):
        return [Put(self.who, f"{s} Forearm", (0, 0, 0), (x or 0, y or 0, z or 0), w * .4, [v is not None for v in (x, y, z)],
            f"{self.who} {s} elbow")]
    def hand(self, s, x=None, y=None, z=None, palm=None, fingers=None, w=1.0, lasting=False, part="palm"):
        """A hand somewhere in space: where the palm is, which way it faces, which way the fingers point."""
        _, b, o, n = spot(f"{self.who} {s} {part}"); out = []
        if (x, y, z) != (None, None, None):
            out.append(Put(self.who, b, o, (x or 0, y or 0, z or 0), w * .7, [v is not None for v in (x, y, z)], f"{self.who} {s} hand", lasting))
        if palm is not None: out.append(Aim(self.who, b, spot(f"{self.who} {s} palm")[3], palm, w, f"{self.who} {s} palm way", lasting))
        if fingers is not None: out.append(Aim(self.who, b, axes(self.m, f"{s} Hand")[0], fingers, .7 * w, f"{self.who} {s} finger way", lasting))
        return out
    def post(self, s, x, z, fingers=(0, 0, 1), w=1.0):
        """A flat hand on the gravel, taking weight."""
        return self.hand(s, x, .004, z, palm=(0, -1, 0), fingers=fingers, w=1.4 * w, lasting=True)
    def touch(self, mine, his, w=1.0, press=0.0, slip=0.0, flat=.35): return [Touch(f"{self.who} {mine}", his, w, press, slip, flat)]
    def grab(self, s, limb, t=.5, w=1.0, slip=.02, across=1.0):
        """This hand closes round "<man> L/R arm, forearm, wrist, thigh or shin", a share t along it."""
        return [Grab(f"{self.who} {s} palm", limb, t, w, slip, across)]
    def down(self, place, x=None, z=None, w=1.0, y=0.0, lasting=True):
        i, b, o, n = spot(f"{self.who} {place}")
        return [Put(self.who, b, o, (x or 0, y, z or 0), w, [x is not None, True, z is not None], f"{self.who} {place} down", lasting)]
    def place(self, what, x=None, y=None, z=None, w=1.0):
        i, b, o, n = spot(f"{self.who} {what}")
        return [Put(self.who, b, o, (x or 0, y or 0, z or 0), w * .6, [v is not None for v in (x, y, z)], f"{self.who} {what} place")]
    def aim(self, bone, v, to, w=1.0): return [Aim(self.who, bone, v, to, w, f"{self.who} {bone} aim")]
    def weight(self, x, z, y=None, w=1.0): return [Balance(self.who, (x, z), w, y)]


HAND = ("palm", "heel of hand", "back of hand", "knuckles", "web", "edge of hand", "hand", "wrist", "back of wrist", "finger")
FOOT = ("foot", "ankle", "toe", "step", "instep")
def slot_of(name):
    """'boone L palm > ...' -> 'boone L hand': the part of the body a hold is about."""
    who, _, rest = name.partition(" "); rest = rest.split(" > ")[0]
    if rest[:2] in ("L ", "R "):
        s, p = rest[0], rest[2:]
        for w in HAND:
            if p.startswith(w): return f"{who} {s} hand"
        for w in FOOT:
            if p.startswith(w): return f"{who} {s} foot"
        for w in ("knee", "elbow"):
            if p.startswith(w): return f"{who} {s} {w}"
        if "forearm" in p: return f"{who} {s} forearm"
        return f"{who} {s} {p.replace(' down', '').replace(' place', '')}"
    for w in ("hips", "chest", "head"):
        if rest.startswith(w): return f"{who} {w}"
    return f"{who} head" if rest.startswith("look") else f"{who} {rest.replace(' down', '').replace(' place', '')}"


# ---------------------------------------------------------------- hand shapes
# curl of thumb, index, middle, ring and little finger (three joints each, degrees), then the swing of the thumb
SHAPES = {
    "open":   ((5, 5, 5), (4, 6, 4), (2, 6, 4), (4, 7, 4), (6, 8, 5), 0),
    "flat":   ((-8, 0, 0), (-10, 4, 2), (-10, 4, 2), (-10, 4, 2), (-10, 4, 2), -14),
    "easy":   ((10, 12, 10), (16, 22, 14), (20, 26, 16), (24, 28, 18), (28, 30, 18), 4),
    "cup":    ((8, 14, 12), (26, 26, 16), (28, 28, 16), (30, 28, 16), (32, 28, 16), -6),
    "grip":   ((18, 28, 26), (48, 50, 28), (52, 52, 30), (54, 54, 30), (56, 54, 30), 8),
    "clamp":  ((24, 40, 38), (62, 70, 40), (66, 72, 42), (68, 72, 42), (68, 70, 40), 14),
    "fist":   ((22, 38, 42), (78, 92, 60), (80, 94, 62), (82, 94, 62), (82, 92, 60), 22),
    "loose fist": ((20, 34, 36), (62, 74, 44), (66, 78, 46), (68, 78, 46), (68, 76, 44), 18),
    "claw":   ((6, 24, 24), (14, 44, 30), (14, 46, 32), (16, 46, 32), (18, 44, 30), -8),
}
def shape(name):
    s = SHAPES[name]; return np.array([a for f in s[:5] for a in f], float) * DEG, s[5] * DEG

def closed(name):
    """How far the fingertips are from where they would be on a flat hand, in metres: a fist needs no room for its fingers."""
    return float(np.clip(np.mean(shape(name)[0][3:]) / DEG - 12, 0, 60)) / 60 * .3


B_, T_ = Words("boone"), Words("truck")
