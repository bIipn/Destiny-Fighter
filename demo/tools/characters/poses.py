"""The hard test for shoulders, hips, elbows and knees: poses no fight goes without, from the front, his left and the back, in one picture.

    python poses.py everett out.png                       a finished person of assets/characters (or CHAR_OUT)
    python poses.py /some/folder/everett.dfm out.png hook kick      only these poses, larger
    python poses.py /some/folder/everett.dfm out.dfa      the poses as a clip, each also mirrored: for supple.py, which fits the skin to them

The poses are built on his own skeleton with the animation kit (tools/anim/motion.py), so they stay the same when clips change. DFVIEW: the viewer (default build/dfview).
"""
import os
import subprocess
import sys
import tempfile

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, "../anim"))             # first: both folders have a hands.py
from motion import ARM, B, CARRIED, Clip, DEG, LEG, Motion, Rig, Y, Z, axis_angle, qinv, qmul, qrot, unit  # noqa: E402

VIEWS = (("front", 0), ("left", 90), ("back", 180))


# ---------------------------------------------------------------- building a pose. Everything is a share of his own size, so the same pose fits everybody.
def stand(m, hip, left, right, turn=0, nod=0, tilt=0):
    """Hips at this share of their standing height, feet at (to his left, forward, turned out in degrees, heel up in degrees), all shares of his hip height."""
    H = m.rig.H; m.bend("Bip01", nod, turn, tilt); m.hip[:, 1] = hip * H; m.hip[:, 0] = m.hip[:, 2] = 0; f = m.feet()
    for s, (x, z, yaw, heel) in (("L", left), ("R", right)):
        k = 1 if s == "L" else -1; f[s].x[:] = x * H; f[s].z[:] = z * H; f[s].yaw[:] = np.radians(yaw); f[s].pitch[:] = heel; f[s].lift[:] = 0; f[s].roll[:] = 0; f[s].knee[:] = unit(np.array([np.sin(np.radians(yaw)) + 0.15 * k, 0, np.cos(np.radians(yaw))]))
    return m.set_feet(f)

def collar(m, side, rise=30, ahead=16):
    """A shoulder goes along with its arm: the collarbone rises (up to 30 degrees with the arm straight up) and comes forward with it."""
    P, Q = m.world(); c, u, f, _ = ARM[side]; x = 1 if side == "L" else -1; chest = qmul(Q[:, B["Spine2"]], qinv(m.rig.Q[B["Spine2"]])[None]); way = qrot(qinv(chest), unit(P[:, f] - P[:, u]))[0]; up = np.degrees(np.arccos(np.clip(-way[1], -1, 1)))
    b = CARRIED[f"{side} UpperArm"]; was = Q[:, b].copy(); Q[:, c] = qmul(qmul(chest, qmul(axis_angle(Y, [-x * ahead * np.clip(way[2], -0.6, 1) * DEG]), axis_angle(Z, [x * rise * np.clip((up - 30) / 150, 0, 1) * DEG]))), m.rig.Q[c][None]); Q[:, b] = was; return m.set_world(Q)

def arm(m, side, way, bend, elbow, palm=None):
    """Arm in the direction `way` from the shoulder, bent this many degrees (0 straight), elbow pointing to `elbow`. Directions: (his left, up, forward)."""
    _, u, f, h = ARM[side]; a, b = np.linalg.norm(m.rig.off[f]), np.linalg.norm(m.rig.off[h]); d = np.sqrt(a * a + b * b + 2 * a * b * np.cos(np.radians(bend)))
    for _ in range(3): m.reach(side, tuple(m.pos(f"{side} UpperArm")[0] + unit(np.array(way, float)) * d), elbow=elbow, **({} if palm is None else dict(palm=palm))); collar(m, side)
    return m.reach(side, tuple(m.pos(f"{side} UpperArm")[0] + unit(np.array(way, float)) * d), elbow=elbow)

def chin(m, side, out=0.05, ahead=0.13, up=-0.03, elbow=None):
    """This fist at his chin."""
    k = 1 if side == "L" else -1; at = tuple(m.on_head((k * out, up, ahead))[0]); hold = dict(elbow=elbow or (k * 0.35, -1, 0.1), palm=(-k, 0, -0.3), fingers=(-k * 0.25, 0.9, 0.35))
    for _ in range(3): m.reach(side, at, **hold); collar(m, side)
    return m.reach(side, at, **hold)

def leg(m, side, way, bend, knee):
    """A leg off the ground: in the direction `way` from the hip, bent this much, knee pointing to `knee`, toes stretched a little."""
    P, Q = m.world(); t, c, f, o = LEG[side]; a, b = np.linalg.norm(m.rig.off[c]), np.linalg.norm(m.rig.off[f]); d = np.sqrt(a * a + b * b + 2 * a * b * np.cos(np.radians(bend))); foot = m.rot[:, f].copy()
    Q[:, t], Q[:, c] = m._limb(P[:, t], P[:, t] + unit(np.array(way, float)) * d, np.array([knee], float), c, f); m.set_world(Q); m.rot[:, f], m.rot[:, o] = foot, m.rig.rest[o]; return m.fold(f"{side} Foot", z=-20 if bend < 60 else 0)

def guard(m): stand(m, 0.90, (0.13, 0.26, -10, 0), (-0.13, -0.24, -50, 18), turn=-38, nod=4).torso(10, 10).look(0, 6); chin(m, "L", 0.05, 0.24, -0.02); return chin(m, "R", 0.045, 0.12, -0.035)
def straight(m): stand(m, 0.88, (0.13, 0.30, -10, 0), (-0.12, -0.24, 5, 40), turn=18, nod=6).torso(9, 34, 3).look(0, 6); arm(m, "R", (0.16, 0.02, 1), 7, (-1, -0.45, 0), palm=(0, -1, 0)); return chin(m, "L")
def hook(m): stand(m, 0.88, (0.15, 0.24, -45, 35), (-0.13, -0.22, -60, 0), turn=-52, nod=5).torso(7, -16, -4).look(0, 4); arm(m, "L", (-0.15, 0.05, 1), 92, (1, 0.1, 0.25), palm=(0, -0.5, -1)); return chin(m, "R")
def overhead(m): stand(m, 0.985, (0.13, 0, 12, 0), (-0.13, 0, -12, 0)).torso(-6); arm(m, "L", (0.24, 1, 0.05), 14, (0.8, 0, 0.6)); return arm(m, "R", (-0.24, 1, 0.05), 14, (-0.8, 0, 0.6))
def crouch(m): stand(m, 0.50, (0.22, 0.20, 18, 0), (-0.22, -0.20, -28, 32), nod=24).torso(18).look(0, 0); arm(m, "L", (0.22, -0.30, 1), 62, (0.7, -0.9, 0)); return arm(m, "R", (-0.22, -0.30, 1), 62, (-0.7, -0.9, 0))
def kick(m): stand(m, 0.96, (0.06, 0.02, 80, 0), (-0.1, -0.2, 0, 0), turn=62, nod=-16, tilt=-26).torso(6, -16, 8).look(0, 0); leg(m, "R", (-0.10, 0.42, 1), 14, (1, 0.25, 0)); arm(m, "R", (-0.5, -0.9, -0.45), 20, (-1, 0, -0.6)); return chin(m, "L")
def lying(m):
    m.bend("Bip01", nod=-90); m.hip[:] = (0, 0.115 * m.rig.H / 0.87, 0); m.torso(16).look(0, -62); leg(m, "L", (0.18, 0.75, 0.95), 84, (0.25, 1, -0.55)); leg(m, "R", (-0.18, 0.95, 0.72), 96, (-0.25, 1, -0.6)); chin(m, "L", 0.07, 0.20); return chin(m, "R", 0.06, 0.16)
def twist(m): stand(m, 0.90, (0.24, 0.05, 10, 0), (-0.24, -0.05, -30, 0), turn=-28, nod=8).torso(14, 66, 14).look(40, 10); arm(m, "L", (0.9, -0.25, -0.6), 35, (0.2, -0.6, -1)); return arm(m, "R", (0.75, -0.15, 1), 40, (-0.5, -0.9, 0.2))

POSES = dict(guard=guard, straight=straight, hook=hook, overhead=overhead, crouch=crouch, kick=kick, lying=lying, twist=twist)

def clip(mesh, names=tuple(POSES), both=False):
    """One frame for each pose, one second apart. both: and then all of them once more with left and right swapped."""
    rig = Rig.of(mesh); hip, rot = [], []
    for swap in (False, True)[:1 + both]:
        for n in names: m = POSES[n](Motion.rest(rig)); m.hands("fist", "fist"); swap and m.mirror(); hip.append(m.hip[0] / rig.H); rot.append(m.rot[0])
    c = Clip(len(hip), 1); c.hip[:], c.rot[:] = hip, rot; return c

def picture(mesh, out, names=tuple(POSES), cell=(230, 318), extra=()):
    """Write the sheet: one column for each pose, one row for each view."""
    from PIL import Image
    view = os.environ.get("DFVIEW", os.path.join(HERE, "../../build/dfview")); rows = []
    with tempfile.TemporaryDirectory() as d:
        clip(mesh, names).save(d + "/poses.dfa")
        for v, yaw in VIEWS: subprocess.run([view, "sheet", f"{d}/{v}.png", "--char", mesh, "--clip", d + "/poses.dfa", "--times", ",".join(str(i) for i in range(len(names))), "--cols", str(len(names)), "--cell", f"{cell[0]}x{cell[1]}", "--yaw", str(yaw), "--pitch", "4", "--fov", "24", "--dist", f"{4.6 * Rig.of(mesh).H / 0.91:.2f}", "--follow", "--title", v, *extra], check=True, stdout=subprocess.DEVNULL); rows.append(Image.open(f"{d}/{v}.png").convert("RGB"))
    sheet = Image.new("RGB", (rows[0].width, sum(r.height for r in rows))); y = 0
    for r in rows: sheet.paste(r, (0, y)); y += r.height
    sheet.save(out)


if __name__ == "__main__":
    who, out, *names = sys.argv[1:]; folder = os.environ.get("CHAR_OUT", os.path.join(HERE, "../../assets/characters")); mesh = who if who.endswith(".dfm") else os.path.join(folder, who + ".dfm"); n = names or tuple(POSES)
    if out.endswith(".dfa"): clip(mesh, n, both=True).save(out); sys.exit()
    picture(mesh, out, n, (230, 318) if len(n) > 4 else (min(1840 // len(n), 560), 560))
