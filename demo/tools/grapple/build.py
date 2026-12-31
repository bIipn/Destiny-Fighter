"""Builds the wrestling clips:  python build.py [names...]   (no names = all of them)

Needs numpy and scipy. Writes demo/assets/anim/pair/<clip>_b.dfa (Boone) and <clip>_t.dfa (Truck).
  --out DIR   write somewhere else        --jobs N   how many at once (default 2)
"""
import argparse
import os
import sys
import time
os.environ.update(OMP_NUM_THREADS="1", OPENBLAS_NUM_THREADS="1")          # more threads get in each other's way and are much slower
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from concurrent.futures import ProcessPoolExecutor, as_completed
import clip as clips
from check import line, measure
from moves import load


def one(name, out):
    t = time.time()
    c = load()[name]().build()
    pair = c.save(out)
    over, joint = c.past()
    return name, f"{line(measure(*pair, contacts=c.contacts()))}  limit {over:2.0f} ({joint})", time.time() - t


if __name__ == "__main__":
    a = argparse.ArgumentParser()
    a.add_argument("names", nargs="*")
    a.add_argument("--out", default=clips.OUT)
    a.add_argument("--jobs", type=int, default=2)
    a = a.parse_args()
    names = a.names or list(load())
    print(f"{'':14s}{line(None)}")
    with ProcessPoolExecutor(a.jobs) as ex:
        for f in as_completed([ex.submit(one, n, a.out) for n in names]): n, r, s = f.result(); print(f"{n:14s}{r}   {s:5.1f} s", flush=True)
