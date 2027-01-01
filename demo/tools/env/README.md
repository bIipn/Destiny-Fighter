# The back lot of the icehouse

Everything that stands around the fight comes out of the Python files in this folder: the ground, twenty pickups and what they carry, the icehouse, the litter, the brush, the oilfield on the horizon, and every picture on them. Nothing is downloaded and nothing is drawn by hand. Nobody edits a file in `assets/env` or `assets/env/scene.txt`: change the script and build again.

If anybody who sees the place says the name of a real brand, a real truck, a real beer or a real county, that part is wrong and has to change. The only things from outside are the six fonts in `fonts/`, each with its licence beside it.

## Build it

    sudo apt install blender python3-numpy python3-scipy python3-pil
    tools/env/build.sh                            everything, about 6 minutes on one core
    tools/env/build.sh pictures signs             one picture
    tools/env/build.sh models icehouse scene      one model, then put everything in its place again
    tools/env/build.sh light strother_truck       the phone's own small truck, after a change to the big one
    tools/env/build.sh check                      count, and look for what is missing
    tools/phone/build.sh <folder for the tool>    afterwards, always: the phone draws smaller copies

A name that does not exist stops the build and lists the ones that do. After a change to `place/atlas.py` paint the sheet **and** build every model that uses it.

`check.py` knows the limits: 1,200,000 triangles, 150 draws and 35.5 MB. Today it is 1,047,000 triangles, 71 draws at most and **35.4 MB, so the next picture needs room made for it first.**

| File | What it makes |
|---|---|
| `scene.py` | where everything stands; writes `scene.txt`, and gathers the plates, door signs and litter into two meshes: `left_behind`, and `gone_later`, which leaves with the trucks |
| `trucks/fleet.py`, `body.py`, `fronts.py`, `cabin.py`, `bed.py`, `wheels.py`, `cargo.py` | four kinds of pickup, Strother's, Truck's own and the water truck, and what lies on them |
| `place/icehouse.py`, `neon.py`, `props.py` | the building, its signs, and the things around it |
| `place/ground.py` | the lot; `height(x, z)` is the one truth about how high the ground is |
| `place/far.py`, `horizon.py` | everything beyond the trucks |
| `place/hands.py`, `litter.py` | what people hold, and what they drop |
| `place/atlas.py` | where each sign and swatch sits on the two shared sheets, `signs.jpg` and `props.jpg` |
| `tex/` | the pictures |
| `kit.py` | shapes, bevels, dust and baked shade for all of them |
| `preview.py` | the finished lot in Blender's own renderer, as a second opinion on the light |

## What the game expects

Metres and degrees. +Z is where Truck starts, -Z is Boone's side, +X is the icehouse. The lines of `scene.txt` are explained in `CONTRACTS.md`. `on=7` means that a thing belongs to the seventh truck and leaves with it. In the colours of a corner red is baked shade, green is how clean it is, blue is how much of the paint's tint it takes.

The game finds these by name, so a new name here needs a change in `src/game/world.cpp` too:

| Name | What the game does with it |
|---|---|
| `strother_truck`, and every model whose name begins with `strother_` | drives away at the end of the story. `strother_window` is the pane that rolls down, `strother_lamp` the lamp over the bed, which goes out as he leaves |
| `horizon_lamps` | the lamps of the oilfield and the town: off by day, a little weaker at sunset |
| `tower_lamps` | the red lamps on the mast, which blink |
| `far_car` | a car on the highway, every 44 seconds from each side |
| `pump_beam`, `pump_arms`, `pump_crank` | the nearer pumpjack nods. The lengths in `place/far.py` (`PIVOT`, `SHAFT`, `PIN`, `TAIL`) stand in `world.cpp` a second time: change both |

Three hours use the same place: night (the story), sunset and day (Versus). Look at a change in all three, and on the phone. What looks fine at night can be a black hole or a glowing card at noon.

    headlights --size 1920x1080 --stills <folder that exists> --from match --fighters thicket,pumpjack --hour 2 --at 2,6

`--hour` is 0 for night, 1 for sunset, 2 for day; `--lite` draws it the way a phone does. `--from intro`, `won`, `failed` and `card` are the films, which come closest to the trucks and the front of the house.

Two things to remember for the phone: it lights corners only, so a large flat face needs corners in the middle too (the concrete in front of the house was black until it had them), and its small trucks in `light/` are built from the same description as the big ones but are files of their own.
