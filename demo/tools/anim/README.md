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

The recorded takes (CMU motion capture, Microsoft Rocketbox) are fetched from the two clones the first time they are asked for; `sources.py` says how to make the clones. The simulated falls and knocks lie in `takes/` and are only run again (`falls.py`, `physics.py`, with MuJoCo) when a fall itself is to change, or when somebody gets a new stance: `python3 physics.py nathan_`.

## What is where

| | |
|---|---|
| `motion.py` | the kit: cut, bend and blend takes, plant feet, reach with a hand, keep arms out of the body and the body out of the ground |
| `fighter.py`, `hands.py` | building a stance, moving the weight, what a punch does to a head, hand poses |
| `boone.py`, `truck.py`, `scene.py`, `payoff.py`, `crowd.py`, `build.py` | the story. `payoff.py`: everything where money changes hands, with the same places as `src/game/payoff.cpp` (Boone's jab, right and slips come from `styles/boone.py`) |
| `styles/kit.py`, `styles/common.py` | tools for Versus, and how everybody falls, lies, gets up and wins |
| `styles/boone.py`, `styles/truck.py` | how the two of the story fight in Versus. Boone's hook, overhand, uppercut, body blows and kicks lie in `vs/`: whoever has none of his own takes them |
| `styles/striker.py` | the blows, kicks, slips and steps of people who fight: recorded boxers in a fighter's own stance |
| `styles/beast.py` | the common moves again, in somebody's own posture: for the creatures |
| `styles/<fighter>.py` | one fighter: how he stands, walks, taunts and wins, and his own special throw or blow |
| `styles/raul.py` | also his bump for two, `raul/sig_b` and `raul/sig_t`, on Boone's and Truck's bodies like the holds; the fall in it is `bumped()` in `knocks.py` |
| `versus.py` | the table of all clips for Versus |
| `party.py` | what each of the five friends does in the ring when he has won, and the two who come for Everett |
| `find.py`, `form.py`, `check.py` | finds good places in the takes; looks at a fighter like a coach, in numbers; looks for feet that slide and joints that jerk |
| `falls.py`, `knocks.py`, `physics.py`, `takes/` | falls and knocks made by weight and muscle |

## A fighter's file

- `home` is his stance: hips, back, face, feet, and where his hands are. Everything starts and ends there.
- `stance`, `walk`, `taunt`, `win`, `sig` are his alone. If he has a function with the name of any other clip, that one is used too.
- `holding(m, t, w)` is what he does while he holds his last pose on the result screen. `versus.py` puts it behind the win, brings him back to the beginning and makes a loop of it.
- `way = beast.Way(home, guard, ...)` gives him his own version of the 25 common moves. `load` is how far he winds up for a right, a hook or a blow to the body (never for a jab: that is how you tell them apart), `follow` how much his loose arms are thrown about, `heavy` whether he is knocked about like Truck or like Boone. The other settings are explained in `beast.py`.
- Everybody gets up into his own stance (`beast.down`). The creatures with a thick body or a long face also fall and lie in their own way: the hips stay higher, a hump props the back up, hands and feet reach the ground, the jaw lies flat. Without it half of Tizón would be under the road.
- The hips drive the blow: three tables in `striker.py` say it for everybody. `FACES` is where hips and chest point when the fist lands (the far hip comes forward behind a right, the near one turns in with a hook), `DRIVE` how far the foot on that side lifts its heel and turns in on its ball, or the hips could not get round, `COIL` how far he turns away first, to load. `form_test` measures in the game how far both turn: hips at least 42 degrees, chest at least 62.
- **A body keeps its shape.** `Motion.natural()` goes over every clip of a man at the end: back and neck share a bend between their joints and stop where a real one stops, a collarbone rises and comes ahead only so far, and the skin over it has nothing to stretch for. `Motion.stands()` does the same for the legs: a knee is a hinge, a thigh turns in the hip only as far as a hip lets it, and a foot goes where the knee points. `hunch` in a `Boxer` line is how round he carries his shoulders behind his guard.
- **Fist, elbow, shoulder.** `put_fist()` in `striker.py` sets an arm so that the elbow lies on the side where it belongs for that blow (`swivel`), and turns the forearm, not the wrist, to bring the knuckles round (`turned`).
- The beasts drive from the hips too, and stand on their feet while they do. `TURN` in `styles/beast.py` says how far hips and chest come round at least, `LONG` how straight the arm is when it lands, and `far=` in each creature's `Way` how many metres ahead of him each fist ends (jab, right, hook, overhand, upper, body left, body right). Feet come from the common take on the bones it was made for (`Way.steps`), so a foot that stands there stands here as well, and one that travels is off the ground (`clears`). `check.py` must show a slide under 0.05 for all of it.
- A wrist is no screw: `Motion.calm_wrists()` goes over every clip of a creature at the end. Where a hand is turned further than 90 degrees about its own forearm, or whirls round, it takes the smoothest way from the last good picture to the next one. The beginning and the end of a clip stay as they are, and a fist may still turn over quickly where its blow lands. `versus.py` names the two clips that go without it.

## A fighter in an hour

Everett, Nathan, Jonathan, Billy, Raul, Boone and Truck fight with `styles/striker.py`. Nothing in their blows is posed: each one is a recorded boxer throwing it, set down in the fighter's own stance. So a new fighter is a matter of choosing. `styles/nathan.py` is a good one to copy.

1. **How he stands** (ten minutes). `python3 find.py stand nathan 13_17 14_02` prints moments with both hands up. One of them goes into `me = Boxer("nathan", guard=("14_02", 39.8, 40.3, "m"), ...)`; the rest of the line says how high his hips are, how long and narrow he stands, how far he leans and turns, and where his two fists are, seen from his chin. Everything else he does starts and ends there. `stance()` is the same with a quiet piece of a take on top, so that he breathes and shifts his weight.
2. **His blows** (twenty minutes). `python3 find.py blows nathan 15_13 14_03` lists every punch in these takes by kind. One line each: `def jab(): return blow(me, "jab", "15_13", 13.37, "m")`. Give everybody other takes than his friends have: that is what makes them different men. If a blow comes from the arm alone, `twist=(hips, chest), early=0.03` lets the hips turn further, and first. A hook needs `swing=True, bent=95`: he winds up, comes round, and his chest carries the bent arm with it.
3. **His slips** (five minutes). `python3 find.py slips nathan 13_18 77_09` prints when the head leaves, when it is furthest away and when it is back: these are the three numbers of `slip()`.
4. **His kicks** (five minutes). No free recording shows a fighter's round kick, so these are built, from the ground up: the front foot steps out and turns on its ball, the hips go with it and tip, the thigh comes round from the side with the knee bent, the shin last. `kick(me, "low_kick")` is the plain one; every entry of the table `KICK` (`lean`, `hips`, `foot`, `fist`, ...) can be his own.
5. **The rest comes out of his stance**: `step`, `walk`, `guard`, `spent` (the last seconds of a hard fight), and the slips and hits he has no line for. Clips that are acted, like a taunt, go through `from_stance()`, which brings him out of his stance and back into it.
6. **Being hit.** His stance falls under simulated blows, each joint held by about as much muscle as a man has. Put his name into `BOXERS` in `knocks.py` and run `python3 physics.py nathan_` with a Python that has MuJoCo; the takes land in `takes/`. Do it again when his stance changes. `snap` in his `Boxer` line is how far his chin goes up in the first 60 thousandths of a second when a straight one lands.
7. **Build it, measure it, look at it.**

```
DF_ANIM_OUT=/tmp/try python3 versus.py nathan/
DF_ANIM_OUT=/tmp/try python3 form.py nathan              # a coach's numbers; < and > say what is off. --words explains them
dfview sheet jab.png --char assets/characters/nathan.dfm --clip /tmp/try/nathan/jab.dfa --times 0.06,0.10,0.133,0.2,0.3 --cols 5 --cell 260x380 --view left
```

What we got wrong before we got it right:

- **Hips too low.** At 70 degrees of knee a boxer looks as if he sat on a chair. 45 to 55 is a fighter who can move. Let the back be round instead.
- **Two men with the same numbers.** They must be told apart by their shadows: one long with a hand that feels for the distance, one low behind high gloves, one light on his toes.
- **A number that is off is not always a fault.** The hips of recorded boxers turn less, and later, than in the books, and a short hook is slower than a jab. Look at the picture first, from the side and from the front, then from above for the feet.
- **The fist flies straight, the elbow stays down.** That is a jab or a right. If such an arm looks broken, it is nearly always the elbow: `flare`, `elbow`, `bent`.
- **A bent arm is not yet a hook.** Ours had 110 degrees in the elbow and were slaps all the same: the forearm pointed at the other man. In a hook it lies across (`across` in `form.py`, 45 and more), and the fist comes from the side (`aside`, 60 and more). From the side you do not see it; look from the front and from above.
- **The feet carry the blow.** Nobody believes an arm over two dead feet: `stride` for the front one, `pivot` for the rear one, and no foot slides while it stands.

## The winner's party

`party.py` makes two clips for each of the five friends: `party.dfa`, nine to twelve seconds from standing in the ring to his last pose, and `party_loop.dfa`, in which he goes on behind the menu. Everett's two partners, `vs/ruby` and `vs/della`, are made with him, on his clock and from his origin.

```
python3 party.py                                    # all of them, and clips.txt
python3 party.py raul                               # one; everett brings ruby and della
DF_ANIM_OUT=/tmp/try DF_DRAFT=1 python3 party.py raul
python3 check.py party vs/ruby vs/della
```

- **The times are events.** Each part begins with its moments as constants (`GLOW`, `LIFT`, `TOP`, ...). The same numbers bend the body and go into the clip as events, and the game hangs cameras, things, light and sound on them (`src/game/party.cpp`). Move a moment there and everything comes along.
- **Backwards.** The loop is made first. `into()` lets the party run into its first picture, already moving the way the loop does, so the seam cannot be seen.
- **Nobody uses the ground track.** Who walks, floats or flips does so in his hips. The fire lies at the origin of Billy's clips.
- **Things in a hand.** `clasp()` brings the hollow of a closed fist to a place, with the thing pointing where it should; `hollow()` finds that place from the bent fingers, the same way the game does. The bottle, for example, is led by its mouth to his lips, not by his hand.
- **Feet first.** A dance is a list of steps: when, which foot, where, how far the heel is up (`Steps`, and `Dance` for Jonathan). The weight, the hips and the shoulders follow from the feet.
- **Jonathan dances at 120 beats a minute from 3.0 s; Billy's drum is a beat every 0.55 s, two to a step, and his loop is one round of 20 steps; Raul's belly goes at 132.** The music counts on it.
- **Recorded where it can be**: the walks of the two, Nathan's throw, Raul's backflip (`cmu/87_04`, which was stored at twice its real speed: if a jump looks weightless, work out how fast he falls), everybody's breathing. Worked out from steps and places: the float, the drinking, both dances.

## What must stay as it is

- **Clip names, and the names of the moments in them** (`hit`, `hit2`, `hit3`, `land`, `step`). The game stretches a blow until its `hit` falls on the picture where the rules count it, and draws the fist to the real target, so the `hit` belongs where the arm is longest.
- **`everett/sig` at 0.40 s and `thicket/sig` at 0.43 s.** The throws for two (`sig_b`, `sig_t`) go on from exactly these poses.
- **The clips of the story**, `boone/` and `truck/`: its scenes and its holds are timed to them.
- **Nobody's gesture is borrowed.** If somebody who sees a stance, a taunt or a win says the name of a character from a film, a comic or a game, it has to change. The four friends are real people: they may be funny, they are never the joke.
