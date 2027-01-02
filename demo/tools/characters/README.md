# The people

Everybody in the game is made by the Python files in this folder: the twenty people of the story and ten more for the other places (`people.py`) the five friends of Versus mode (`fighters.py`) and the two women of the winning party (`partners.py`). They start as avatars from Microsoft Rocketbox, which anybody may use. The tools give them other heads, builds, hair, skin and clothes, so that nobody looks like the avatar he came from, or like any real person. A person is one function: change the lines that describe him, build him again, and he has changed.

| | Who |
|---|---|
| `boone`, `truck` | the two who fight |
| `lonnie`, `strother`, `wyatt`, `ofelia` | the four who talk |
| `crowd01` to `crowd14` | the people round the lot, no two alike; 10 to 13 are women |
| `crowd15` to `crowd24` | the people of the two places far from Texas: 15 to 19 in the plaza, 20 to 23 in the high yard, 24 in both; 18, 19, 23 and 24 are women |
| `everett`, `nathan`, `jonathan`, `billy`, `raul` | the friends, see the top of `fighters.sh` |
| `ruby`, `della` | the two Everett comes down to when he has won: dressed for a night out, faces that can move, made by `fighters.sh ruby della` |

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
| `cloth.py` | cloth that really falls and lies where it comes to rest: towel, skirt, shawl, apron, headscarf |
| `props.py` | hats, the pencil, the purple hair tie, reading glasses |
| `anatomy.py`, `torso.py` | the friends' bodies: joints where a real skeleton has them, muscles, fat, the lines between them |
| `flesh.py`, `supple.py` | how their skin bends: see below |
| `shorts.py`, `boots.py`, `gloves.py` | what the friends wear |
| `person.py`, `mesh.py`, `paint.py` | the workbench: putting a person together, bending and joining meshes, painting pictures |

Places on a head are fractions of its picture, from the top left; all avatars share that layout (the mouth is at 0.5, 0.403).

## The bodies of the five friends

Each of them is one line of numbers in `fighters.py` (`ALL`): `height`, `shoulder` (distance of the shoulder joints from the middle) and `form`, the sliders of the anatomy: muscle, weight, and single parts such as chest, belly, neck or thigh. Turn a number, build him, measure him:

```
CHAR_OUT=/some/folder/characters fighters.sh everett       # a whole man, four to seven minutes; DRAFT=body: without face shapes, half the time
python measure.py /some/folder/characters/everett.dfm      # a tailor's tape: lengths, widths and girths in centimetres, next to what they should be
python poses.py /some/folder/characters/everett.dfm o.png  # the hard test: guard, punch, hook, arms up, crouch, kick, lying, twist, from three sides
```

* **Joints.** `anatomy.rejoint` puts hips, knees and shoulders where a real skeleton has them (the avatars' hips turn by their crotch, 5 cm too low). Names, order and directions of the bones stay as they are, so every clip fits. But whoever moves a joint has to build the clips of that man again (`tools/anim`).
* **Raul** is 172.7 cm tall and a door of a man: shoulders 59 cm across, chest 125, waist 115, neck 47, upper arm 43, forearm 34, wrist 20, thigh 68 (under the shorts), knee 41, calf 45 cm, about 104 litres. His head is 3 % and his hands are 8 % larger than the skeleton's. `measure.py` knows the numbers.
* **Bellies that swing.** `p.sway = (waistband, ribs)` in metres gives a man the shapes `BellyX`, `BellyY` and `BellyZ`: belly and soft sides one centimetre to his left, up and ahead, fading to nothing at ribs, back and waistband (`person.sway`). Raul, Nathan and Truck have them; `src/game/actor.cpp` swings them with a spring. To see one: `dfview … --shape BellyY=1`.
* **Skin that bends.** `supple.py` plays the men's own clips and the hard poses, `flesh.py` works out for each pose how real flesh would lie, and the weights that come closest to it in all poses together become his. `CHAR_CLIPS` names another folder of clips. Build the men again when their clips have changed a lot: it costs nothing and fits better.
* **Black cloth.** Every cloth mirrors a little of the sky, and on black cloth that little is enough to make it look grey, most of all on the phone. `p.black = 0.6` takes that much of it away where the picture is nearly black (Raul's trunks, shoes and gloves).
* **Shorts.** Near the hem each leg of the shorts belongs to its own thigh alone, the thigh lies behind the cloth and bends exactly like it (`_inside`, `_follow`), and the thighs wear black undershorts, painted on. So a high kick shows cloth, never skin or a hole.
* A dark hard edge on a raised shoulder is not the skin: look whether the shader turns normals round by the direction of the eye instead of by `gl_FrontFacing`.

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
