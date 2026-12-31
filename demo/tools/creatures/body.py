"""The bones of a creature: Boone's 81, with Boone's directions, at other places. Only lengths change, so every move of the game fits."""
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, "../..")); sys.path.insert(0, os.path.join(HERE, ".."))
import dfio  # noqa: E402

B = dfio.B; NAMES = dfio.BONES
FACE = {"REye": 53, "LEye": 54, "MBottomLip": 56, "RCheek": 71, "LCheek": 72, "ROuterEyebrow": 78, "LOuterEyebrow": 79, "MNose": 80}      # the game looks for these in the face; all others from 53 on are free
FREE = [b for b in range(53, 81) if b not in FACE.values()]


class Body:
    def __init__(self, clav, shoulder, upper, fore, thigh, leg, calf, neck, head, spine=(0.12, 0.154, 0.154), hand=1.0, foot=1.0, fingers=1.0):
        """clav: where the left collar bone starts, in the world; shoulder: how long it is. upper, fore, leg, calf: lengths. thigh: how far the left hip is to the side, up, forward of the pelvis.
        neck: from the top of the spine; head: from the neck. hand, foot, fingers: sizes, 1 is Boone's."""
        m = dfio.Mesh.load(os.path.join(ROOT, "assets/characters/boone.dfm")); P0, Q0 = (x[0] for x in m.bind_world()); self.parent = np.array(m.parent).copy(); self.Q = Q0.copy(); self.R = dfio.to_mat(Q0); P = P0.copy(); X = self.R[:, :, 0]; mirror = np.array([-1.0, 1, 1])
        fy = P0[B["L Foot"], 1] * foot; hip = fy - X[B["L Thigh"], 1] * leg - X[B["L Calf"], 1] * calf - thigh[1]; P[0] = P[1] = (0, hip, 0.015); at = P[1].copy()
        for i, b in enumerate(("Spine", "Spine1", "Spine2")): at = at + X[1 + i] * spine[i]; P[B[b]] = at
        P[B["Neck"]] = P[B["Spine2"]] + neck; P[B["Head"]] = P[B["Neck"]] + head
        for s, side in ((1, "L "), (-1, "R ")):
            flip = np.array([1.0, 1, 1]) if s > 0 else mirror; b = lambda n: B[side + n]  # noqa: E731
            P[b("Clavicle")] = np.array(clav) * flip
            for a, c, l in (("Clavicle", "UpperArm", shoulder), ("UpperArm", "Forearm", upper), ("Forearm", "Hand", fore)): P[b(c)] = P[b(a)] + X[b(a)] * l
            P[b("Thigh")] = P[1] + np.array(thigh) * flip; P[b("Calf")] = P[b("Thigh")] + X[b("Thigh")] * leg; P[b("Foot")] = P[b("Calf")] + X[b("Calf")] * calf; P[b("Toe0")] = P[b("Foot")] + (P0[b("Toe0")] - P0[b("Foot")]) * foot
            for f in range(5):
                a = b(f"Finger{f}"); P[a] = P[b("Hand")] + (P0[a] - P0[b("Hand")]) * hand
                for g in (f"Finger{f}1", f"Finger{f}2"): P[b(g)] = P[b(g) - 1] + (P0[b(g)] - P0[b(g) - 1]) * fingers * hand
        self.P = P
        for i in range(53, 81): P[i] = P[6] + (P0[i] - P0[6])

    def face(self, eye, lip, cheek, brow, nose):
        """Where the left eye, the lower lip, the left cheek, the left outer brow and the nose are."""
        for n, p in (("LEye", eye), ("LCheek", cheek), ("LOuterEyebrow", brow)): self.P[B[n]] = p; self.P[B["R" + n[1:]]] = np.array(p) * [-1, 1, 1]
        self.P[B["MBottomLip"]] = lip; self.P[B["MNose"]] = nose
        for i in FACE.values(): self.parent[i] = 6

    def loose(self, bones, points, parent):
        """Free bones along a line of points, the first one hanging from `parent`."""
        up = parent if isinstance(parent, int) else B[parent]
        for b, p in zip(bones, points): self.P[b] = p; self.Q[b] = (0, 0, 0, 1); self.R[b] = np.eye(3); self.parent[b] = up; up = b

    def __getitem__(self, name): return self.P[B[name]]

    def at(self, name, x=0.0, y=0.0, z=0.0):
        """A place next to a bone: x along it, y and z across it, in metres."""
        return self.P[B[name]] + self.R[B[name]] @ np.array([x, y, z], float)

    def between(self, a, b, t): return self[a] * (1 - t) + self[b] * t

    def mesh(self):
        """An empty model with these bones."""
        m = dfio.Mesh(); m.flags = 1; m.parent = self.parent.astype(np.int32); n = len(self.P); lp, lq = np.zeros((n, 3)), np.zeros((n, 4))
        for i in range(n):
            u = self.parent[i]
            if u < 0: lp[i], lq[i] = self.P[i], self.Q[i]
            else: lp[i] = self.R[u].T @ (self.P[i] - self.P[u]); lq[i] = dfio.qnorm(dfio.qmul(dfio.qinv(self.Q[u]), self.Q[i]))
        m.bind_pos, m.bind_rot = lp.astype(np.float32), lq.astype(np.float32); R = np.swapaxes(self.R, 1, 2); m.inv_bind = np.concatenate([R, -np.einsum("bij,bj->bi", R, self.P)[..., None]], -1).astype(np.float32); return m
