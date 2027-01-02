# The high yard, Zalbari

A threshing yard above a gorge, where the village trains. Wrestling mats lie on red carpets; to one side is the long stone hall, across from it a knee-high wall with people on it, and behind that nothing but air and white peaks.

| Direction | What is there | Made by |
|---|---|---|
| middle | paving, carpets, mats, tape | `yard.py` |
| -X | the hall: wall, door, tarp with tires, steps, bench, shoes, sign (ЗАЛ) | `hall.py` |
| +X | knee wall, orchards on dry walls, gorge, snow peaks | `yard.py`, `slopes.py`, `far/` |
| -Z | the village going up: houses, balconies with carpets, apricot trays, washing | `village.py` |
| +Z | spring with tin cup (ВОДА), lamp pole, white saloon, hens, houses beside the lane, minaret, sheep pen | `things.py`, `village.py` |

- `ground.py` is the shape of the land, `slopes.py` turns it into terraces. Whatever stands outside asks `ABOVE`, `BELOW` or `LOW` how high the ground is.
- `parts.py` holds the colours, the materials and `finish()`, the last step of every model: shade, wind, and away with all that nobody in the circle can see. `masonry.py` lays stones one by one. `trees.py` has the trees and the grass.
- `textures.py` and `paint.py` paint the pictures. Nothing is taken from outside.
- `far/land.cpp` lets rain carve the mountains, `far/vista.cpp` paints them from the yard for three hours, `far.py` cuts the painting into strips that stand around the yard in three layers.
- `build.py` puts the pieces together. The game draws every material of a model once, so the walls, the hall and the houses are made in one go (`buildings`) and share what throws no shadow: `flats.dfm`, `lit.dfm`, the carpets. Do not join more: the shadow of a model is as fine as the model is small, and one big village darkens its own balconies.
- `scene.py` says where everything stands, and holds the light of the three hours, the lamps, the smoke, the sounds and the view of the postcard.

## Build

    ./build.sh                    everything from nothing (Blender 4, clang++, python3 with numpy, scipy and Pillow; about half an hour, most of it for the mountains)
    ./build.sh models buildings   only these models (the names are in build.py), then scene.txt
    ./build.sh scene              only scene.txt and materials.txt
    ./build.sh check              what it costs, and whether anything is missing or in the way

Afterwards `tools/phone/build.sh` makes the phone's copy and `tools/postcards.sh zalbari` the three cards.

## What the game needs by name

- Hours: `night`, `sunset` (the main one), `day`. The suns in `scene.py` and in `far/vista.cpp` must stay the same.
- Sounds: `zalbari_night`, `zalbari_day`, `zalbari_brook`, `zalbari_bells`, `zalbari_dog`, `zalbari_hammer`, `zalbari_bird`, `zalbari_tarp`, `zalbari_men`. One that is not there stays silent.
- Nothing higher than 25 cm stands within 6.1 m of the middle; people stand from 5.6 m on.
