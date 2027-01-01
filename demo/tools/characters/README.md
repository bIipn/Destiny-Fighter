# The people

Everybody in the game is made by the Python files in this folder: the twenty people of the story (`people.py`) and the four friends of Versus mode (`fighters.py`). They start as avatars from Microsoft Rocketbox, which anybody may use. The tools give them other heads, builds, hair, skin and clothes, so that nobody looks like the avatar he came from, or like any real person. A person is one function: change the lines that describe him, build him again, and he has changed.

| | Who |
|---|---|
| `boone`, `truck` | the two who fight |
| `lonnie`, `strother`, `wyatt`, `ofelia` | the four who talk |
| `crowd01` to `crowd14` | the people round the lot, no two alike; 10 to 13 are women |
| `everett`, `nathan`, `jonathan`, `billy` | the friends, see the top of `fighters.sh` |

## Build

```
demo/tools/characters/build.sh truck           # one person, two to four minutes; without a name all twenty
demo/tools/phone/build.sh                      # afterwards: the small copies that the phone draws
```

`build.sh` says at its top which folders it needs. To look at somebody before he goes into the game, build him into another folder: `CHAR_OUT=/some/folder/characters build.sh truck`.

`check.py` looks at the finished people and must say "everything fine": bones that did not move, all 45 face shapes, no tooth through the skin, eyes that close, pictures that are there, less than 55 MB in all.

## Where to change what

| File | What it does |
|---|---|
| `people.py` | who everybody is: whose body, whose head, how tall, what colours, what he wears, how tired he looks |
| `skin.py` | the photographed light taken out of the skin; tone, pores, lines, freckles, blood (`alive`), tired eyes, scars, eyeballs, arms |
| `hands.py` | knuckles, tendons and nails, for hands that come close to the camera |
| `faces.py` | lips, teeth, eyelids; how wide people open their mouths when they talk, how far a smile or pain goes (`PULL`) |
| `hair.py`, `whiskers.py` | haircuts, hairlines, beards, moustaches, brows and lashes |
| `wear.py` | cloth and its folds, rolled sleeves, dust, sweat, the tape on Boone's hands |
| `props.py` | hats, the pencil, the purple hair tie, reading glasses |
| `person.py`, `mesh.py`, `paint.py` | the workbench: putting a person together, bending and joining meshes, painting pictures |

Places on a head are fractions of its picture, from the top left; all avatars share that layout (the mouth is at 0.5, 0.403).

## Feelings

The avatars' own faces are timid. `faces.expressive` pulls them further, far enough to be read from a couch: each line of its table `PULL` is a place on the face, how far it moves in millimetres (outward, up, forward) and how wide. Look at a changed feeling from the front and from the side; where skin folds, `turn_normals` keeps the fold from flashing white in the headlights.

Which shapes make up pain, effort, anger or joy, and how strongly, stands in the list `kFace` at the top of `src/game/actor.cpp`. Eyes and glances are made there too (`Actor::eyes`). The people round the lot carry no face shapes, to stay small: `Actor::simpleFace` moves the little bones of their jaws, lips, brows and lids instead, and `src/game/crowd.cpp` says what they feel.

## What has to stay as it is

* Names of people and of their materials: the game looks for them.
* The bones of Boone and Truck (`boone.skeleton`, `truck.skeleton`): every hold and throw is made for exactly these two.
* No real brands, logos or faces.
* Hair and beards keep `rough=0.85`. Shinier hair flashes white with headlights behind it.
* Whatever is painted has to survive the phone, which draws pictures at half size: fine lines belong into the relief, because as colour they melt into brown stripes there.

## Where it comes from

The avatars: Microsoft Rocketbox, MIT licence, see `assets/characters/LICENSE-rocketbox.md`. The friends' muscles: MakeHuman's data, public domain (CC0). Everything else is made here.
