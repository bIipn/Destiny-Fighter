# The eight creatures

Every creature is sculpted, painted and hung on its bones by the Python files in this folder. Nothing is downloaded and nothing is drawn by hand: a creature is a description of shapes, and the tools turn it into the files the game reads. Change the description, build again, and the creature has changed.

| | What it is made from | What makes it ours |
|---|---|---|
| **Big Thicket** `thicket` | the woods of East Texas, and the stories of something big that walks in them | he is a piece of the forest that got up: split, twisted trunks with pale fresh wood in the cracks, roots for hands and feet, palmetto fans on his back, curtains of moss, rows of orange shelf mushrooms, a vine in flower. One shoulder is a broken stump with a living branch, far higher than the other; the head is a broken stump too, with a nest and three eggs in it. No fur, no beard, no nose: two uneven knotholes and a crooked split |
| **Jackalope** `jack` | the tall tale of the jackrabbit with antlers | he is an old prizefighter: a nose broken more than once, one split ear, velvet still hanging in shreds from antlers with a broken tine, worn tape round his paws. From behind, the big tail of a black-tailed jackrabbit, white with a black top |
| **Chupacabra** `chupa` | the hairless blue dogs that ranchers in South Texas really do find, and the story of the goat sucker | he has kept something of every goat: their eyes, with the bar across, and round his neck the bell of the last one; mange, quills, teeth that no longer fit into his mouth |
| **La Lechuza** `lechuza` | the owl witch of the Rio Grande valley, and a barn owl | she never quite finished turning: the cloak of feathers grows out of her own arms, but she still wears the dotted shawl, the grey braid with its ribbon and the silver charms of the woman she was |
| **Marfa** `marfa` | the lights people see drifting over the desert near the town of that name | there is nobody in there: five lights settled in what the wind had blown against a fence (work shirts, a tarp, a bandana, tumbleweed, barbed wire). No face, only tears, no two alike, and light looks out of them; her loose ends stream in a wind that only she has |
| **Tizón** `tizon` | burnt mesquite, slag and the skull of a steer, out of a flare pit | he is a heap, not a body: he leans, and pushes a long steer's skull of pale burnt bone out in front of his arms, because everybody sees him from the side. One horn still stands, the other is a stump. He goes on cloven hooves, and the hollow trunk on his left shoulder is still burning inside. The fire is what is left over, not what he is made of |
| **Sabine Jack** `sabine` | an alligator as old as the bridge he lives under, and what the river has carried past him | he once put his head through a whitewall tyre and never got it off again: mussels, weed and a torn mooring rope hang on it now. Round his middle a trotline with rusty hooks, lost lures and a red and white float; duckweed grows in the ruts of his back |
| **Pumpjack** `pumpjack` | what a dead oil lease leaves in the grass | he is a real pump that got up: the horse head on its walking beam is his head, the counterweight his shoulder, the valve wheel the other one, the gearbox his chest, polished rods his shins. Weathered bone white and mint green over rust, because he was built from three pumps; never yellow, that would be somebody else's robot |

If anybody who sees one of them says the name of a character from a film, a comic or a game, that part of the creature is wrong and has to change.

## Build one

```
python3 -m venv venv && venv/bin/pip install numpy scipy numba opencv-python-headless scikit-image pillow xatlas embreex pymeshlab
cd demo/tools/creatures
export CREATURE_WORK=/some/folder/outside/the/repository NUMBA_CACHE_DIR=/some/other/folder PYTHONDONTWRITEBYTECODE=1
python make.py sabine --tris 30000          # all of it: 3 to 8 minutes, about 2 GB
python make.py sabine --from paint          # only new colours; the shape is kept from last time
python check.py sabine --assets $CREATURE_WORK/out
```

The stages are `sculpt`, `low`, `paint`, `coat` and `save`; `--from` starts at one of them and takes the earlier ones from the last run. After a change of the shape start from the beginning. The result lies in `$CREATURE_WORK/out`; `--out` puts it somewhere else.

`--tris` is for the skin alone; eyes, teeth, steel, feathers and moss come on top, and the whole creature has to stay under 46,500. The numbers in use: thicket 28500, jack 31000, chupa 31000, lechuza 28000, marfa 24000, tizon 29500, sabine 30000, pumpjack 4700 (he is nearly all steel, and does not go lower).

To put a finished one into the game copy `<id>.dfm`, `<id>.rig` and its pictures into `assets/characters`, replace its lines in `assets/materials/creatures.txt`, and run `tools/phone/build.sh`, which makes the small model for phones (`assets/lite/<id>.dfl`). It refuses a model when something that reaches far out is too thin to survive as a shadow; then give that part some body.

The mesh cutter in `surface.py` calls pymeshlab, which is under the GPL. It is only used here, on the machine that builds the models; no part of it is in the game. All the other libraries are under BSD, MIT or Apache licences.

## What must stay as it is

- **The bones of the body.** All moves and all holds are made for these 81 bones and these lengths. Only the bones of the face (53 to 80) belong to the creature: eyes, tail, braid, loose cloth. How the loose ones swing stands in `<id>.rig`.
- **The names of the face shapes.** Blinking, the jaw and the snarl are found by name. `check.py` knows which ones must exist and that each of them really moves something.
- **The limits in `check.py`:** triangles, points, at most five materials, 7.5 MB, skin that does not tear in the hardest poses, joints that do not collapse.

## Which file does what

- `make.py` runs the stages. A creature's own file (`marfa.py`, `sabine.py` ...) has its bones, its shape (`sculpt`), its close-up surface (`relief`), its colours (`paint`), its loose parts (`pieces`), its coat (`coat`, `STYLES`), what its coat gives off as light (`lit`), and its face (`shapes`). `PICTURES` lets one piece use the pictures of another: Tizón's horns are a piece of their own, `tizon_browhorn_head`, because `src/game/pairfit.cpp` leaves out pieces with "brow" in their name when it measures how thick a head is to hold.
- Shape: `field.py` (forms that melt into each other), `anatomy.py`, `heads.py`, `surface.py`, `cover.py`, `parts.py`, `iron.py`.
- Surface and pictures: `noise.py`, `hide.py`, `char.py`, `bake.py`, `flat.py`, `pictures.py`, `fur.py`, `feathers.py`.
- Movement: `body.py`, `weigh.py`, `faces.py`. The files the game reads: `model.py`.
- `look.py` shows a shape as grey clay from several sides while it is being made.

Light that comes out of a creature is painted into its glow picture; `glowk=` in the materials says how strong it is. White paper in a lit room is 1. The night in the game is far darker than that, so .2 can be seen, 3 is a lamp shade, and from about 15 the air around it begins to shine too. Eyes can give back a little of the headlights, as real animals' eyes do at night: `shine=` in `heads.iris`.

Look at every change in the game itself, by night, in both renderers (`build/headlights --lite` and `--quality 1`), and from the side: the fight camera sees the fighters from the side nearly all the time.
