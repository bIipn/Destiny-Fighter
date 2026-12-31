# The eight creatures

Every creature is sculpted, painted and hung on its bones by the Python files in this folder. Nothing is downloaded and nothing is drawn by hand: a creature is a description of shapes, and the tools turn it into the files the game reads. Change the description, build again, and the creature has changed.

| | What it is made from | What makes it ours |
|---|---|---|
| **Big Thicket** `thicket` | the wild man people report from the woods of East Texas, and the woods themselves | he has stood still so long that the forest has moved in: his face has gone to bark with lichen on it, a shelf of tree fungus is his one eyebrow, his beard is Spanish moss, and a bird has built on his shoulder and laid three eggs |
| **Jackalope** `jack` | the tall tale of the jackrabbit with antlers | he is an old prizefighter: a nose broken more than once, one split ear, velvet still hanging in shreds from antlers with a broken tine, worn tape round his paws |
| **Chupacabra** `chupa` | the hairless blue dogs that ranchers in South Texas really do find, and the story of the goat sucker | he has kept something of every goat: their eyes, with the bar across, and round his neck the bell of the last one; mange, quills, teeth that no longer fit into his mouth |
| **La Lechuza** `lechuza` | the owl witch of the Rio Grande valley, and a barn owl | she never quite finished turning: the cloak of feathers grows out of her own arms, but she still wears the dotted shawl, the grey braid with its ribbon and the silver charms of the woman she was |
| **Marfa** `marfa` | the lights people see drifting over the desert near the town of that name | there is nobody in there: five lights settled in what the wind had blown against a fence (work shirts, a tarp, a bandana, tumbleweed, barbed wire). No face, only tears, no two alike, and light looks out of them; her loose ends stream in a wind that only she has |
| **Tizón** `tizon` | burnt mesquite, slag and the skull of a steer, out of a flare pit | he is a heap, not a body: he leans, the small horned skull sits low between the shoulders, and the hollow trunk on his left shoulder is still burning inside |
| **Sabine Jack** `sabine` | an alligator as old as the bridge he lives under, and what the river has carried past him | half a century of other people's fishing tackle: a trotline round his middle with rusty hooks, lost lures and a red and white float; duckweed growing in the ruts of his back and in a line round his waist, where the water stood |
| **Pumpjack** `pumpjack` | what a dead oil lease leaves in the grass | he is a real pump that got up: the horse head on its walking beam is his head, the counterweight his shoulder, the valve wheel the other one, the gearbox his chest, polished rods his shins; three colours of old paint, because he was built from three pumps |

If anybody who sees one of them says the name of a character from a film, a comic or a game, that part of the creature is wrong and has to change.

## Build one

```
python3 -m venv venv && venv/bin/pip install numpy scipy numba opencv-python-headless scikit-image pillow xatlas embreex pymeshlab
cd demo/tools/creatures
export CREATURE_WORK=/some/folder/outside/the/repository NUMBA_CACHE_DIR=/some/other/folder PYTHONDONTWRITEBYTECODE=1
python make.py sabine --tris 32000          # all of it: 3 to 8 minutes, about 2 GB
python make.py sabine --from paint          # only new colours; the shape is kept from last time
python check.py sabine --assets $CREATURE_WORK/out
```

The stages are `sculpt`, `low`, `paint`, `coat` and `save`; `--from` starts at one of them and takes the earlier ones from the last run. After a change of the shape start from the beginning. The result lies in `$CREATURE_WORK/out`; `--out` puts it somewhere else.

`--tris` is for the skin alone; eyes, teeth, steel, feathers and moss come on top, and the whole creature has to stay under 46,500. The numbers in use: thicket 22000, jack 31000, chupa 31000, lechuza 30000, marfa 24000, tizon 29500, sabine 32000, pumpjack 4700 (he is nearly all steel, and does not go lower).

To put a finished one into the game copy `<id>.dfm`, `<id>.rig` and its pictures into `assets/characters`, replace its lines in `assets/materials/creatures.txt`, and run `tools/phone/build.sh`, which makes the small model for phones (`assets/lite/<id>.dfl`). It refuses a model when something that reaches far out is too thin to survive as a shadow; then give that part some body.

The mesh cutter in `surface.py` calls pymeshlab, which is under the GPL. It is only used here, on the machine that builds the models; no part of it is in the game. All the other libraries are under BSD, MIT or Apache licences.

## What must stay as it is

- **The bones of the body.** All moves and all holds are made for these 81 bones and these lengths. Only the bones of the face (53 to 80) belong to the creature: eyes, tail, braid, loose cloth. How the loose ones swing stands in `<id>.rig`.
- **The names of the face shapes.** Blinking, the jaw and the snarl are found by name. `check.py` knows which ones must exist and that each of them really moves something.
- **The limits in `check.py`:** triangles, points, at most five materials, 7.5 MB, skin that does not tear in the hardest poses, joints that do not collapse.

## Which file does what

- `make.py` runs the stages. A creature's own file (`marfa.py`, `sabine.py` ...) has its bones, its shape (`sculpt`), its close-up surface (`relief`), its colours (`paint`), its loose parts (`pieces`), its coat (`coat`, `STYLES`), what its coat gives off as light (`lit`), and its face (`shapes`).
- Shape: `field.py` (forms that melt into each other), `anatomy.py`, `heads.py`, `surface.py`, `cover.py`, `parts.py`, `iron.py`.
- Surface and pictures: `noise.py`, `hide.py`, `char.py`, `bake.py`, `flat.py`, `pictures.py`, `fur.py`, `feathers.py`.
- Movement: `body.py`, `weigh.py`, `faces.py`. The files the game reads: `model.py`.
- `look.py` shows a shape as grey clay from several sides while it is being made.

Light that comes out of a creature is painted into its glow picture; `glowk=` in the materials says how strong it is. White paper in a lit room is 1. The night in the game is far darker than that, so .2 can be seen, 3 is a lamp shade, and from about 15 the air around it begins to shine too. Eyes can give back a little of the headlights, as real animals' eyes do at night: `shine=` in `heads.iris`.

Look at every change in the game itself, by night, in both renderers (`build/headlights --lite` and `--quality 1`), and from the side: the fight camera sees the fighters from the side nearly all the time.
