# How everybody moves

Every clip in `assets/anim/` for one person alone is made by the Python files in this folder. (The holds for two, `pair/`, come from `tools/grapple`.) A clip starts as a recorded or simulated take or as a handful of poses, and is then acted out by a fighter: from his stance, with his weight, and back into his stance. Change the lines that describe a move, build it again, and the move has changed.

## Build

```
pip install numpy
cd demo/tools/anim
export DF_EXT=/folder/with/clones DF_ANIM_CACHE=/some/folder PYTHONDONTWRITEBYTECODE=1
python3 versus.py tizon/hook               # one clip: every word is the beginning of a folder or of a clip name
python3 versus.py vs/ everett              # the common moves, and everything of Everett's
python3 build.py boone/jab                 # the clips of the story: boone, truck, scene, crowd
DF_ANIM_OUT=/tmp/try python3 versus.py jack/win     # somewhere else, to look at it first
DF_DRAFT=1 DF_ANIM_OUT=/tmp/try python3 versus.py jack/win     # quicker, but arms may go through the body
python3 check.py tizon                     # feet that slide or sink, loops that pop, joints that jerk
```

A clip takes one to ten seconds. The order matters once: `versus.py` makes most moves of a fighter from the ones in `vs/`, `boone/` and `truck/`, so after a change there build the fighters again. Both tools write `clips.txt`, which is the list the game reads.

The recorded takes (CMU motion capture, Microsoft Rocketbox) are fetched from the two clones the first time they are asked for; `sources.py` says how to make the clones. The simulated falls lie in `takes/` and are only run again (`falls.py`, `physics.py`, with MuJoCo) when a fall itself is to change.

## What is where

| | |
|---|---|
| `motion.py` | the kit: cut, bend and blend takes, plant feet, reach with a hand, keep arms out of the body and the body out of the ground |
| `fighter.py`, `hands.py` | building a stance, moving the weight, what a punch does to a head, hand poses |
| `boone.py`, `truck.py`, `scene.py`, `crowd.py`, `build.py` | the story |
| `styles/kit.py`, `styles/common.py` | tools for Versus, and the moves everybody has |
| `styles/beast.py` | the common moves again, in somebody's own posture |
| `styles/<fighter>.py` | one fighter: how he stands, walks, taunts and wins, and his own special throw or blow |
| `versus.py` | the table of all clips for Versus |
| `falls.py`, `knocks.py`, `physics.py`, `takes/` | falls and knocks made by weight and muscle |

## A fighter's file

- `home` is his stance: hips, back, face, feet, and where his hands are. Everything starts and ends there.
- `stance`, `walk`, `taunt`, `win`, `sig` are his alone. If he has a function with the name of any other clip, that one is used too.
- `holding(m, t, w)` is what he does while he holds his last pose on the result screen. `versus.py` puts it behind the win, brings him back to the beginning and makes a loop of it.
- `way = beast.Way(home, guard, ...)` gives him his own version of the 25 common moves. `load` is how far he winds up for a right, a hook or a blow to the body (never for a jab: that is how you tell them apart), `follow` how much his loose arms are thrown about, `heavy` whether he is knocked about like Truck or like Boone. The other settings are explained in `beast.py`.
- Everybody gets up into his own stance (`beast.down`). The creatures with a thick body or a long face also fall and lie in their own way: the hips stay higher, a hump props the back up, hands and feet reach the ground, the jaw lies flat. Without it half of Tizón would be under the road.
- A wrist is no screw: `Motion.calm_wrists()` goes over every clip of a creature at the end. Where a hand is turned further than 90 degrees about its own forearm, or whirls round, it takes the smoothest way from the last good picture to the next one. The beginning and the end of a clip stay as they are, and a fist may still turn over quickly where its blow lands. `versus.py` names the two clips that go without it.

## What must stay as it is

- **Clip names, and the names of the moments in them** (`hit`, `hit2`, `hit3`, `land`, `step`). The game stretches a blow until its `hit` falls on the picture where the rules count it, and draws the fist to the real target, so the `hit` belongs where the arm is longest.
- **`everett/sig` at 0.40 s and `thicket/sig` at 0.43 s.** The throws for two (`sig_b`, `sig_t`) go on from exactly these poses.
- **The clips of the story**, `boone/` and `truck/`: its scenes and its holds are timed to them.
- **Nobody's gesture is borrowed.** If somebody who sees a stance, a taunt or a win says the name of a character from a film, a comic or a game, it has to change. The four friends are real people: they may be funny, they are never the joke.
