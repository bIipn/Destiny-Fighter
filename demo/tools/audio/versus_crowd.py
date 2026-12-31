"""What the lot does in Versus: it jumps up when somebody goes down, and it counts along.      python versus_crowd.py [name ...]"""
import sys
import versus_clips
from crowd import CHEERING, clap, people, real, shared, stand, tailgate, together, who, over, whistle
from throat import *
from fetch import path
from versus_voices import spots, tape
from versus_music import boots, hands

def crowd_down(r):
    """Somebody is on the gravel. Half of them shout, the other half climb on something to see."""
    T = 2.6; t = clock(T); x = together(r, ("oh", "oh", "yeah", "whoo", "ooh"), 13, T, .09, 1.5, 3, 12); top = np.zeros(len(t)); place(top, high(respeed(load(path(("cheer1", "cheer2")[int(r.integers(2))])), r.uniform(.95, 1.08)), 160, 2), 0, 1)
    for kind, late, how in ((tailgate, r.uniform(.25, .5), .5), (clap, r.uniform(.3, .6), .5), (whistle, r.uniform(.5, .9), .3 * (r.random() < .5))): c = stand(kind(r), r, 3, 10); place(x, c / np.std(c) * np.std(x) * how, late)
    return shared(over(x, (top[:len(x)], .4)) * np.interp(t, (0, .01, 1.0, T), (.7, 1, .8, 0)))

def crowd_count(r):
    """The number itself belongs to Lonnie. Under it, on the beat: a dozen throats, boots and hands, short enough for any number."""
    T = .52; x = np.zeros(n_of(1.2))
    for _ in range(11):
        v = who(("yeah", "oh", "oh", "aw", "yeah")[int(r.integers(5))], r); e = np.convolve(np.abs(v), np.ones(480) / 480, "same"); a = int(np.argmax(e > .45 * e.max())); v = edges(v[max(0, a - n_of(.012)):][:n_of(r.uniform(.2, .3))], .006, .13); place(x, stand(v, r, 3, 10), abs(r.normal(0, .016)), r.uniform(.6, 1.1))
    x = x / np.std(x[:n_of(.3)]); b = boots(r, 7); place(x, b / np.std(b[:n_of(.15)]), 0, .55); h = hands(r, 5).mean(1); place(x, h / np.std(h[:n_of(.1)]), .004, .3); return shared(edges(x[:n_of(T)], .001, .16))


TABLE = {"crowd_down": (crowd_down, 3, -16, dict(quality=4)), "crowd_count": (crowd_count, 5, -17, dict(quality=4))}

if __name__ == "__main__": build(TABLE, sys.argv[1:])
