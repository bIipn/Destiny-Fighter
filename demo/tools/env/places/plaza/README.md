# The plaza of Tierra Quemada, Jalisco

A place to fight in: the square of a small town of brickmakers on the night of its feast. Everything here is made by these scripts; nothing is downloaded.
The finished files lie in `assets/env/plaza`, the phone's small copies in `assets/lite/plaza`.

## What is where

The fight is at 0, 0. +X is the church, -X the bandstand, +Z the arcade with the shops, -Z the laurels and the street down to the kilns. The camera starts at the
bandstand and looks at the church. `sizes.py` holds every position; all other scripts take their numbers from there.

| file | makes |
| --- | --- |
| `pictures.py`, `paint/` | all pictures, with the painting helpers in `tools/env/tex`; `atlas.py` says what lies where on the shared ones |
| `build.py`, `parts/` | all models, one file for each part of the town; `parts/tools.py` are the helpers |
| `parts/stand.py` | the food stand, cut paper on the ground, burnt out rockets |
| `parts/guests.py` | the people further back: the onlookers, each caught in one moment of a clip, three to a model, so that a full square costs seven draws |
| `scene.py` | `scene.txt`: what stands where, seats, light of the three hours, fire, smoke, sounds |
| `check.py` | counts the cost and looks for gaps, for things in the circle and for people who stand in a wall |

## Build it from nothing

```sh
cd tools/env/places/plaza
python3.12 pictures.py                                   # needs numpy and Pillow; one picture alone: pictures.py lit
blender -b --factory-startup -P build.py                 # 70 seconds; one part alone: ... -P build.py -- stand guests
python3 scene.py && python3 check.py                     # must end with "all good"
cd ../../../.. && bash tools/phone/build.sh /tmp/phone   # the small copies, under 5.5 MB
```

`guests` reads `assets/characters/crowd06` to `crowd14` and `assets/anim/crowd`: build it again when those change.

## What the game needs by name

- people: `crowd06` to `crowd24`, see the line `people` in `scene.txt`. The first 26 seats are the front row, as many as the game fills.
- sounds: `plaza_night`, `plaza_day`, `plaza_band`, `plaza_generator` (loops), `plaza_rocket`, `plaza_wheel`, `plaza_bell`, `plaza_broom`, `plaza_knife`.
- words of `scene.txt`: `move ... burn=1` (the fire of a wheel is only there while it burns), `sparks`, `smoke`, `view`. A wheel and its sparks share `every`, `lasts` and `phase`.

## Light

Night: a warm work lamp on the pole beside the bandstand and a cold one across from it. When the camera walks round, one of the two always lights the front of the men.
The cold one shines a second time without a shadow (`SOFT`), so that neither man goes black in the other one's shadow.
Numbers: `KEY`, `RIM`, `SOFT`, `EAVE` in `scene.py`. How many triangles a phone draws: `PHONE` there. When a name is taken out of it, delete its `.dfl` before the next build. The limits of the whole place stand at the top of `check.py`.
A lamp with a shadow is dear on a phone in the first picture of a fight: there are six of them at night, four at sunset, none by day, and more would pass 1.4 million triangles.
