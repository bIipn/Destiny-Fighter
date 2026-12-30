#!/usr/bin/env python3
"""Knocks and falls made by weight and muscle instead of by hand.

    python3 physics.py [words]     run the simulations again and store them as takes/<name>.dfa

Each fighter becomes a jointed body cut from his own skin, standing in his own stance. A blow lands on his head, his muscles
let go (or lock), and gravity does the rest. The results are kept as takes, so build.py only needs this file, and MuJoCo
(pip install mujoco), when a fall is to be changed.
"""

import os
import sys
import numpy as np
from motion import ARM, B, DEG, FINGERS_OF, X, Z, Motion, axis_angle, curve, qinv, qmul, qrot, skin
from sources import TAKES

STEP = 1 / 960
#        body       its bones (the first one leads)                parent     share of his weight   muscle group
PARTS = [
    ("pelvis", ["Bip01", "Pelvis", "Spine"], None, 0.145, "trunk"),
    ("belly", ["Spine1"], "pelvis", 0.150, "trunk"),
    ("chest", ["Spine2", "L Clavicle", "R Clavicle"], "belly", 0.205, "trunk"),
    ("neck", ["Neck"], "chest", 0.020, "neck"),
    ("head", ["Head"], "neck", 0.060, "neck"),
]
for _s in "LR":
    PARTS += [
        (_s + " upperarm", [f"{_s} UpperArm"], "chest", 0.030, "arms"),
        (_s + " forearm", [f"{_s} Forearm"], _s + " upperarm", 0.017, "arms"),
        (_s + " hand", [f"{_s} Hand"], _s + " forearm", 0.007, "wrists"),
        (_s + " thigh", [f"{_s} Thigh"], "pelvis", 0.105, "hips"),
        (_s + " calf", [f"{_s} Calf"], _s + " thigh", 0.045, "knees"),
        (_s + " foot", [f"{_s} Foot", f"{_s} Toe0"], _s + " calf", 0.016, "ankles"),
    ]
#   how hard the joint holds the pose (Nm per radian), how much it resists speed, how far it can go from its middle (degrees)
JOINTS = {
    "belly": (900, 60, 30),
    "chest": (700, 45, 28),
    "neck": (90, 4.0, 36),
    "head": (70, 2.5, 34),
    "upperarm": (130, 6, 100),
    "forearm": (70, 3, None),
    "hand": (12, 0.5, 72),
    "thigh": (800, 45, 68),
    "calf": (600, 25, None),
    "foot": (420, 14, 42),
}
#   how far a neck lets the head go against the chest before its ligaments stop it: back and ahead, round, over to the side
NECK = np.array([[-38, -64, -30], [42, 64, 30]]) * DEG
RELATED = [
    ("L thigh", "R thigh"),
    ("L hand", "head"),
    ("R hand", "head"),
    ("L hand", "chest"),
    ("R hand", "chest"),
    ("L forearm", "belly"),
    ("R forearm", "belly"),
    ("L upperarm", "belly"),
    ("R upperarm", "belly"),
    ("L upperarm", "neck"),
    ("R upperarm", "neck"),
    ("L thigh", "belly"),
    ("R thigh", "belly"),
]


def wxyz(q):
    return np.asarray(q)[..., [3, 0, 1, 2]]


def xyzw(q):
    return np.asarray(q)[..., [1, 2, 3, 0]]


def text(v):
    return " ".join(f"{x:.6g}" for x in np.ravel(v))


class Body:
    """A fighter as weights and joints. stance: a Motion whose first frame he starts in.
    legs=False leaves the legs out: his hips then follow a guide, and he still carries most of his own weight.
    fat: how far his belly gives before it carries him, in metres. grip: how well everything but his boots grips the ground.
    gloves=True: his hands can knock against his own head."""

    def __init__(self, stance, mass, legs=True, bounce=0.55, fat=0.0, grip=0.5, gloves=False):
        import mujoco

        self.mj, self.stance, self.rig, self.legs = mujoco, stance, stance.rig, legs
        P, Q = stance.world()
        self.P0, self.Q0 = P[0], Q[0]
        self.parts = [p for p in PARTS if legs or p[4] not in ("hips", "knees", "ankles")]
        self.lead = {p[0]: B[p[1][0]] for p in self.parts}
        middle = self.middle = self._middles()
        mesh = self.rig.mesh
        v = skin(mesh, *self._world_all())
        heavy = mesh.verts["joints"][np.arange(len(v)), mesh.verts["weights"].argmax(1)]
        owner = np.array([self._owner(b) for b in range(len(mesh.parent))])
        self.joint = {}
        shapes, tree = [], {}
        for name, bones, parent, share, group in self.parts:
            b = self.lead[name]
            mine = v[np.isin(owner[heavy], [self._index(name)])]
            if fat and name == "belly":
                front = stance.facing("Spine1")[0]
                out = np.maximum((mine - self.P0[b]) @ front, 0)
                mine = mine - fat * (out / out.max())[:, None] * front
            mine = qrot(np.broadcast_to(qinv(self.Q0[b]), (len(mine), 4)), mine - self.P0[b])
            far = np.linalg.norm(mine, axis=1)
            mine = mine[far < np.percentile(far, 99.5)]
            shapes.append(f'<mesh name="{name}" maxhullvert="40" vertex="{text(mine[:: max(1, len(mine) // 1500)])}"/>')
            rel = middle[name]
            k, c, reach = JOINTS.get(name.split()[-1], (0, 0, None))
            if parent is None:
                pos, quat, joint = self.P0[b], self.Q0[b], '<freejoint name="pelvis"/>'
            else:
                a = self.lead[parent]
                pos = qrot(qinv(self.Q0[a]), self.P0[b] - self.P0[a])
                quat = rel
                joint = (
                    f'<joint name="{name}" type="hinge" axis="0 0 -1" range="0 155" stiffness="1" damping="{c}" armature="0.01"/>'
                    if reach is None
                    else f'<joint name="{name}" type="ball" range="0 {reach}" stiffness="1" damping="{c}" armature="0.008"/>'
                )
            kind = {"arms": (4, 1), "wrists": (4, 1), "hips": (8, 13), "knees": (8, 13), "ankles": (8, 13)}.get(group, (2, 5))
            extra = f' solref="0.012 {bounce}"' if name == "head" else ""
            if group != "ankles":
                extra += f' friction="{grip} 0.02 0.002" priority="1"'
            body = f'<body name="{name}" pos="{text(pos)}" quat="{text(wxyz(quat))}" gravcomp="{0 if legs else 0.8}">{joint}'
            geom = f'<geom name="{name}" type="mesh" mesh="{name}" mass="{mass * share:.4g}"'
            tree.setdefault(parent, []).append((name, body + geom + f' contype="{kind[0]}" conaffinity="{kind[1]}"{extra}/>'))
        nest = lambda parent: "".join(xml + nest(name) + "</body>" for name, xml in tree.get(parent, []))
        apart = [p for p in RELATED if p[0] in self.lead and p[1] in self.lead and not (gloves and p[1] == "head")]
        for _ in range(2):  # the second time without the pairs that already touch in his stance: a sleeve lies on a belly
            self._build(shapes, nest(None), apart)
            d = self.data
            touching = [
                (self.model.body(self.model.geom_bodyid[a]).name, self.model.body(self.model.geom_bodyid[b]).name)
                for a, b in d.contact.geom[: d.ncon]
            ]
            apart += [p for p in set(touching) if "world" not in p]

    def _build(self, shapes, bodies, apart):
        mujoco = self.mj
        apart = "".join(f'<exclude body1="{a}" body2="{b}"/>' for a, b in apart)
        self.model = mujoco.MjModel.from_xml_string(f"""<mujoco>
              <option timestep="{STEP}" gravity="0 -9.81 0" integrator="implicitfast" cone="elliptic" impratio="5"/>
              <size memory="64M"/>
              <default><geom condim="4" friction="0.95 0.02 0.002" solref="0.015 1"/><joint solreflimit="0.02 1"/></default>
              <asset>{"".join(shapes)}</asset>
              <contact>{apart}</contact>
              <worldbody>
                <geom name="ground" type="plane" size="0 0 1" quat="0.70710678 -0.70710678 0 0" contype="1" conaffinity="1"/>
                {bodies}
              </worldbody>
            </mujoco>""")
        self.data = mujoco.MjData(self.model)
        m = self.model
        self.id = {p[0]: m.body(p[0]).id for p in self.parts}
        for name, *_ in self.parts[1:]:
            j = m.joint(name)
            self.joint[name] = (j.id, j.qposadr[0], j.dofadr[0], m.jnt_type[j.id] == mujoco.mjtJoint.mjJNT_BALL)
        self.pose(self.Q0, self.data.qpos)
        self.data.qpos[:3] = self.P0[0]
        self.data.qpos[3:7] = wxyz(self.Q0[0])
        self.pose(self.Q0, m.qpos_spring)
        mujoco.mj_forward(m, self.data)

    def _world_all(self):
        from motion import fk

        return fk(self.rig.mesh, self.stance.hip[:1] / self.rig.H, self.stance.rot[:1])

    def _index(self, name):
        return [p[0] for p in PARTS].index(name)

    def _owner(self, bone):
        """Which body carries this bone (fingers go with the hand, the face with the head)."""
        parent = self.rig.mesh.parent
        table = {B[b]: i for i, p in enumerate(PARTS) for b in p[1]}
        while bone >= 0 and bone not in table:
            bone = parent[bone]
        return table.get(bone, 0)

    def _middles(self):
        """The middle of every joint's range, as the bone's turn seen from the body it hangs on."""
        rest = Motion.rest(self.rig)
        f = {s: 1 if s == "L" else -1 for s in "LR"}
        P, _ = rest.world()
        arms = rest.copy()
        for s in "LR":
            arms.reach(s, P[0, ARM[s][1]] + np.array([0.28 * f[s], -0.20, 0.36]), elbow=(0.6 * f[s], -1, -0.2))
        _, R = rest.world()
        _, A = arms.world()
        out = {}
        rel = lambda T, a, b: qmul(qinv(T[0, a]), T[0, b])
        for name, bones, parent, *_ in self.parts:
            if parent is None:
                out[name] = self.Q0[0]
                continue
            a, b, part = self.lead[parent], self.lead[name], name.split()[-1]
            s = name[0]
            home = qmul(qinv(self.Q0[a]), self.Q0[b])
            if part in ("forearm", "calf"):
                fold = 2 * np.arctan2(-home[2], home[3])
                out[name] = qmul(home, axis_angle(Z, fold))
                continue
            if part == "upperarm":
                out[name] = rel(A, a, b)
                continue
            r = R[0, b].copy()
            if part == "thigh":
                r = qmul(qmul(axis_angle(X, -42 * DEG), axis_angle(Z, 12 * DEG * f[s])), r)
            if part == "foot":
                r = qmul(axis_angle(X, 14 * DEG), r)
            if part in ("belly", "chest"):
                r = qmul(axis_angle(X, 8 * DEG), r)
            out[name] = qmul(qinv(R[0, a] if part != "belly" else R[0, a]), r)
        return out

    def pose(self, Q, into):
        """Write the joint angles of this pose (world turns of our bones) into a qpos array."""
        for name, _, parent, *_ in self.parts[1:]:
            _, at, _, ball = self.joint[name]
            q = qmul(qinv(self.middle[name]), qmul(qinv(Q[self.lead[parent]]), Q[self.lead[name]]))
            if ball:
                into[at : at + 4] = wxyz(q * (1 if q[3] >= 0 else -1))
            else:
                into[at] = (2 * np.arctan2(-q[2], q[3]) + np.pi) % (2 * np.pi) - np.pi

    def run(self, seconds, muscle, blows=(), goal=None, guide=None, fps=60):
        """Let it happen, and return it as a Motion.

        muscle: {group: keys of strength over time, 1 = holding his stance}.
        blows: (body, start, length, push in newton-seconds, where on the body).
        goal: a Motion he tries to hold (his stance if none). guide: a Motion whose hips lead him, for a man without legs."""
        mj, m, d = self.mj, self.model, self.data
        every = int(round(1 / fps / STEP))
        n = int(round(seconds * fps)) + 1
        hip, turns = [], []
        T = np.arange(n * every) * STEP
        strength = {p[0]: curve(muscle.get(p[4], muscle.get("all", 1.0)), T) for p in self.parts[1:]}
        g = goal.at(np.minimum(T[::16], goal.seconds)) if goal is not None else None
        gq = g.world()[1] if g else None
        if guide is not None:
            G = guide.at(np.minimum(T, seconds))
            gp, gt = G.hip, G.world()[1][:, 0]
            total = m.body_mass.sum()
        for i in range(n * every):
            if i % every == 0:
                hip.append(d.xpos[self.id["pelvis"]].copy())
                turns.append({p[0]: xyzw(d.xquat[self.id[p[0]]]).copy() for p in self.parts})
            if g is not None and i % 16 == 0:
                self.pose(gq[i // 16], m.qpos_spring)
            for name, (j, _, dof, ball) in self.joint.items():
                k, c, _ = JOINTS[name.split()[-1]]
                s = strength[name][i]
                m.jnt_stiffness[j] = k * s
                m.dof_damping[dof : dof + (3 if ball else 1)] = c * max(s, 0.05) ** 0.6
            d.xfrc_applied[:] = 0
            for body, start, length, push, where in blows:
                u = (i * STEP - start) / length
                if 0 <= u < 1:
                    b = self.id[body]
                    f = np.asarray(push, float) / length * (1 - np.cos(2 * np.pi * u))
                    d.xfrc_applied[b, :3] += f
                    d.xfrc_applied[b, 3:] += np.cross(
                        qrot(xyzw(d.xquat[b]), np.asarray(where, float)) + d.xpos[b] - d.xipos[b], f
                    )
            self._ligaments()
            if guide is not None:
                b = self.id["pelvis"]
                w = 2 * np.pi * 3.2
                v = (gp[min(i + 1, len(gp) - 1)] - gp[max(i - 1, 0)]) / (2 * STEP)
                d.xfrc_applied[b, :3] += total * (w * w * (gp[i] - d.xpos[b]) + 1.5 * w * (v - d.cvel[b, 3:])) + np.array(
                    [0, 9.81 * 0.2 * total, 0]
                )
                q = qmul(gt[i], qinv(xyzw(d.xquat[b])))
                q = q * (1 if q[3] >= 0 else -1)
                d.xfrc_applied[b, 3:] += 900 * 2 * q[:3] - 70 * d.cvel[b, :3]
            mj.mj_step(m, d)
        return self._motion(np.array(hip), turns, fps)

    def _ligaments(self):
        """A head that has gone as far as the neck lets it takes the chest along."""
        d = self.data
        head, chest = (self.id[k] for k in ("head", "chest"))
        way, at = (qmul(xyzw(d.xquat[self.id[k]]), qinv(self.rig.Q[B[b]])) for k, b in (("chest", "Spine2"), ("head", "Head")))
        q = qmul(qinv(way), at)
        q = q * (1 if q[3] >= 0 else -1)
        size = np.linalg.norm(q[:3])
        bent = q[:3] / max(size, 1e-9) * 2 * np.arctan2(size, q[3])
        over = bent - np.clip(bent, *NECK)
        if over.any():
            speed = qrot(qinv(way), d.cvel[head, :3] - d.cvel[chest, :3])
            pull = qrot(way, -600 * over - 6 * speed * (over != 0))
            d.xfrc_applied[head, 3:] += pull
            d.xfrc_applied[chest, 3:] -= pull

    def _motion(self, hip, turns, fps):
        """Back onto our skeleton. Whatever has no body of its own stays as it was in the stance."""
        n = len(hip)
        out = self.stance.pick([0] * n)
        out.fps = fps
        Q = np.repeat(self.Q0[None], n, 0)
        for i, p in enumerate(self.parts):
            b = self.lead[p[0]]
            change = qmul(np.array([t[p[0]] for t in turns]), np.broadcast_to(qinv(self.Q0[b]), (n, 4)))
            for c in [B[x] for x in p[1]] + (FINGERS_OF[p[0][0]] if p[0].endswith("hand") else []):
                Q[:, c] = qmul(change, np.broadcast_to(self.Q0[c], (n, 4)))
        out.hip = hip
        return out.set_world(Q)


def store(name, motion):
    os.makedirs(TAKES, exist_ok=True)
    motion.save(os.path.join(TAKES, name + ".dfa"))


if __name__ == "__main__":
    from knocks import KNOCKS

    words = sys.argv[1:]
    for name, make in KNOCKS.items():
        if not words or any(w in name for w in words):
            m = make()
            store(name, m)
            print(f"{name:22s} {m.seconds:4.2f} s")
