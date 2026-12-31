"""One file per group of moves. A function marked @move makes one clip; build.py finds them all here.

A new clip, step by step:
  1. Describe a few key poses. pose.but(*words) is another pose with only these words changed; poses.py explains the words.
     Start and end on the poses of shared.py that the neighbours use too, so that every join fits.
  2. c = Clip("name", last_frame); c.key(frame, pose) for each one; c.event("hit", frame) and the like; return c.
  3. python look.py keys name out.png shows the key poses. python build.py name --out DIR makes the clip and measures it.
     python check.py --joins --from DIR compares the ends of all clips.
What to watch for:
  - Between two clean keys a limb can still pass through a body. The last pass clears up to about 5 cm; for more, lead the
    limb round with a waypoint: c.via(frame, "boone L arm", *words).
  - In a waypoint give places for hand and elbow, no palm or finger directions: those make the wrist whip.
  - An arm that spins between two keys has settled twisted the other way round in one of them. Start it from its neighbour:
    pose.but(..., base=pose.like(other_pose, "boone L arm")).
  - A blow whose wind-up gets lost, or that is there before its hit frame: c.sharp(first, last) over the wind-up and the blow.
  - A step or a limb that jumps: count its frames. A foot that travels 0.8 m wants 9 of them, and c.step() only counts if a key for
    that leg lies at or before its first frame and at or after its last one, with none in between.
"""
import importlib
import pkgutil

MOVES = {}


def move(f): MOVES[f.__name__] = f; return f


def load():
    for m in pkgutil.iter_modules(__path__): importlib.import_module(f"moves.{m.name}")
    return MOVES
