"""Where the recorded takes come from, and a cache of them on our skeleton.

    cmu/14_01         CMU motion capture, BVH files from a clone of github.com/una-dinosauria/cmu-mocap
    rbx/m_cheer_01    Microsoft Rocketbox animations, from a clone of github.com/microsoft/Microsoft-Rocketbox
    own/boone_ko_back our own simulated falls and knocks (see physics.py), kept in the folder takes

Both clones can be bare-bones (git clone --filter=blob:none --no-checkout): a take is fetched the first time it is asked for.
Settings: DF_EXT = the folder that holds the clones "cmu" and "rocketbox"; DF_ANIM_CACHE = where converted takes are kept;
DFPACK = the converter.
"""

import os
import shutil
import subprocess
from motion import Motion, Rig

HERE = os.path.dirname(os.path.abspath(__file__))
DEMO = os.path.normpath(os.path.join(HERE, "..", ".."))
TAKES = os.path.join(HERE, "takes")
EXT = os.environ.get("DF_EXT", "/home/user/ext")
CACHE = os.environ.get("DF_ANIM_CACHE", os.path.join(DEMO, "assets_raw", "anim"))
DFPACK = os.environ.get("DFPACK") or next(
    (p for p in (os.path.join(DEMO, "build", "dfpack"), shutil.which("dfpack")) if p and os.path.exists(p)), "dfpack"
)
CHARACTERS = os.environ.get("DF_CHARACTERS", os.path.join(DEMO, "assets", "characters"))
_rbx = {}


def rig(name):
    return Rig.of(os.path.join(CHARACTERS, name + ".dfm"))


def _git(repo, *args):
    return subprocess.run(["git", "-C", os.path.join(EXT, repo), *args], check=True, stdout=subprocess.PIPE).stdout


def _rocketbox_path(name):
    if not _rbx:
        for line in _git("rocketbox", "ls-tree", "-r", "--name-only", "HEAD", "Assets/Animations").decode().splitlines():
            if line.endswith(".max.fbx"):
                _rbx[os.path.basename(line)[:-8]] = line
    return _rbx[name]


def converted(name):
    """Path of the take as a clip of ours, converting it if need be."""
    kind, take = name.split("/")
    if kind == "own":
        return os.path.join(TAKES, take + ".dfa")
    out = os.path.join(CACHE, name + ".dfa")
    if os.path.exists(out):
        return out
    os.makedirs(os.path.dirname(out), exist_ok=True)
    ref = os.path.join(CHARACTERS, "boone.dfm")
    if kind == "cmu":
        path, repo, how, ext = f"data/{int(take.split('_')[0]):03d}/{take}.bvh", "cmu", ["bvh"], ["--fps", "120", "--nolock"]
    else:
        path, repo, how, ext = _rocketbox_path(take), "rocketbox", ["anim"], ["--fps", "30"]
    raw = out + os.path.splitext(path)[1]
    with open(raw, "wb") as f:
        f.write(_git(repo, "show", "HEAD:" + path))
    subprocess.run([DFPACK, *how, raw, out + ".tmp", "--ref", ref, *ext], check=True, stdout=subprocess.DEVNULL)
    os.remove(raw)
    os.replace(out + ".tmp", out)
    return out


def take(name, who, start=None, end=None, fps=None, mirror=False):
    """A recorded take on this character, from start to end seconds."""
    m = Motion.load(converted(name), rig(who) if isinstance(who, str) else who)
    if name.startswith("cmu/"):
        m.untwist().collars()  # its elbows and knees fold a little off the mesh's own hinges, and its shoulders sit too high
    if start is not None or fps:
        m = m.cut(start or 0, m.seconds if end is None else end, fps)
    return m.mirror() if mirror else m
