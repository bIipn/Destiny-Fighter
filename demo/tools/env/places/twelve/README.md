# The Twelve, Silver Mesa Arena, Neon Basin, Nevada

A place to fight in: a cage with twelve sides in the middle of a hall for twenty thousand, on the night of a championship that is called HARD GROUND. League, arena, town and
sponsors are invented. Everything here is made by these scripts; nothing is downloaded. The finished files lie in `assets/env/twelve`, the phone's small copies in `assets/lite/twelve`.

## What is where

The fight is at 0, 0 on the canvas (y = 0); the floor of the hall lies 1.20 m lower. +X is the way in, with its tunnel and the wall of light over it, -X the tables of the officials
and the hanging screen, the corner teams stand at 49 and 229 degrees, two cameras at 7 and 187. Directions count from +Z (0) over +X (90). `sizes.py` holds every size; all other scripts take their numbers from there.

| file | makes |
| --- | --- |
| `people.py` | `fans.png` and `fans_far.png` in the work folder: our own crowd models, photographed from the front and, darker, with an edge of light from behind |
| `pictures.py` | all pictures: canvas, pads, wire, boards, screens, and from the photographs the two sheets of people |
| `build.py`, `parts/` | all models: `ring.py` the cage, `hall.py` floor, tables, way in, truss and lamps, `bowl.py` the seats with their people, boards, screen, telephones |
| `scene.py` | `scene.txt`: what stands where, who stands where, light, glows, what moves, sounds |
| `check.py` | counts the cost, looks for gaps, for things in the circle and for people who stand in something |
| `tools/audio/twelve.py` | the sound of the hall, out of sounds the game already has |

`materials.txt` is written by hand.

## Build it from nothing

```sh
cd tools/env/places/twelve
TWELVE_WORK=/somewhere/with/room ./build.sh          # needs Blender 4, numpy, scipy, Pillow; about five minutes. One step alone: ./build.sh pictures canvas
cd ../../../audio && python3 twelve.py               # the sounds
cd ../.. && tools/phone/build.sh && tools/postcards.sh twelve && build/places_test twelve
```

## Worth knowing

- **Light.** Seven lamps, all of them where a lamp hangs in the truss: one warm and strong (236 degrees), a cooler one across from it that draws the edge of the men, four weak ones and
  one straight above. Their width is below 0, a round beam, so that canvas and men lie in light and everything behind the fence does not. The canvas is painted far darker than it looks
  (bone grey, 0.33): under this light it comes out white without burning, and blood stays red on it.
- **The wire** is `alpha,sheer`: seen through like a veil, so it neither flickers nor hides anybody. The camera stays inside of it.
- **The thousands** are flat people on the rows, sorted into groups that stand with their arms up and groups that sit, with gaps at the stairs. Their light is baked into the corners and halves every ten metres;
  blue on one half of the hall, copper on the other. Above the boards they are only shapes with an edge of light.
- **Who works there** stands on the walkway and has `calm=1` in `scene.txt`; all others cheer. There are 26 places because the game has 26 people to fill them.
- **Pictures are kept square on the phone.** A long thin one would lose its words, so the boards are folded into eight lines and the wall of light into two halves.
