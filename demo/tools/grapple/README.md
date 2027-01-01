# The holds: moves for two

Every clip in `assets/anim/pair/` is made by the Python files in this folder, and so are the two signature throws that grab, `everett/sig_b`, `everett/sig_t`, `thicket/sig_b` and `thicket/sig_t`. `_b` is the man who attacks or is on top, made on Boone's body; `_t` is the other, made on Truck's. A move is a list of described key poses in `moves/`; the solver keeps hands and feet where they are told to be, skin out of skin and everything above the ground.

## Build

```
pip install numpy scipy                    # two versions that fit each other: an old scipy does not start with numpy 2
cd demo/tools/grapple
export PYTHONDONTWRITEBYTECODE=1 GRAPPLE_CACHE=/some/folder       # solved key poses are kept there, so that the next build is quicker
python build.py shot                       # one clip, both men; no name builds all of them, --out DIR somewhere else
python check.py shot                       # bodies in each other or in the ground, feet and hands that slide, and every join
python look.py clip shot out.png           # pictures from several sides (needs dfview)
```

The clips fit on to each other: where one ends in the pose in which another begins, both have to be built again when that pose changes. `python check.py --joins` shows whether they still do.

## Any two bodies

The clips are made for two particular men. In Versus `src/game/pairfit.cpp` works out what any two other bodies have to do so that hands lie on bodies and feet and backs on the ground; it learns that while the fight loads, for every clip and pair, about a second for a pair. The story does not use it.

```
cd demo
build/pairfit_test                                                # fourteen pairs of sizes, all clips: a table, and what is over the limits (some minutes)
build/pairfit_test --clip clinch_in,knee_l --pair "tizon,billy" --every 2 --say       # a few clips of one pair, with every fault as it is found
build/pairfit_test --clip mount_loop --pair billy,truck --save DIR                    # the two bodies and their clips, to look at with dfview
build/pairfit_test --table src/game/pairfit_people.inl            # again whenever the shape of boone.dfm or truck.dfm changes
```

The first pair, Boone and Truck themselves, has to stay at 0.0 everywhere. The six people are within the limits but for one line; the giants (`tizon`, `thicket`) are over them for a moment in some clips, mostly a hand that has to go round a much bigger body.

## Whole fights

A clip that is right by itself can still go wrong in the game, where two clips meet, where the two men lean and pull, and where other bodies play it. `watch/watch.sh` builds the game once more in a folder of its own, with a watcher in it (`holdwatch.inl`, put in by `watch.patch`), lets it play a fight without drawing it, and lists by the second what bodies cannot do:

```
tools/grapple/watch/watch.sh /some/folder --from fight --bot good --seed 1                            # the story; bots: good, average, bad, shoots
tools/grapple/watch/watch.sh /some/folder --from match --fighters billy,tizon --bot average --seed 3  # Versus
tools/grapple/watch/watch.sh /some/folder --from fight --bot good --seed 1 --stills DIR --tied 0.5 --tiedfrom 47 --at 75 --seconds 75      # pictures instead, every half second while they hold each other: the player's camera and both sides
```

- `jumps`: a hand, foot, knee, elbow or head changes its speed by more than a body can, from one picture to the next. `[clip 9.4 skin 0.1]` says where it comes from: the clip itself (a blow may), or the rule that keeps arms out of bodies (`Duel::keepOff`).
- `foot slides`: measured on what really touches the ground. `hand holds air`: also said of a man who is just letting go.
- `in himself`, and everything that is more than about 20 cm `in him`, is nearly always a false alarm, above all with tails, horns and big bodies: take a picture of that second before changing anything.

What the game does with the clips is in `src/game/`: `Actor::standing` keeps a foot on its spot and picks it up when the next clip wants it elsewhere, `Duel::keepOff` keeps heads, hands and arms out of the other man and out of the ground, and `Duel::tussle` lets the two pull at each other.
