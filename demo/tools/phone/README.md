# The phone's own models

The phone draws the same night as the television, with smaller models: `assets/lite/*.dfl`. The program in this folder makes them from the big ones in `assets/characters` and `assets/env`. Nobody edits a `.dfl` by hand.

    tools/phone/build.sh <folder for the tool>        after any change to a model; only what changed is made again
    <folder>/shrink assets env/pickup_crew --force    one model, even if nothing changed

| What | How it is made smaller |
|---|---|
| people and creatures | two sizes, by how large they stand in the picture, and a plain body for their shadow |
| the trucks | the arena's own small model, and a second one of about 3,800 triangles for a truck that is far enough away (its roof and its posts stay whole, one looks through the windows). Colours count most there: what makes a truck a truck from ten metres is the dark of its grille and wheels |
| stones and pebbles | every facet had corners of its own; now all facets that meet share one, which is a third of the work |
| the rest of the lot | one size |

`src/gfx/lite_mesh.h` describes the file, `src/gfx/lite_world.cpp` puts the lot together and picks the trucks' size (`Sector::far`).

**To look at a change:** `headlights --lite --touch --size 1334x750 --stills <folder that exists> --from fight --at 5,11`. Two fighters for Versus: `--from match --fighters thicket,pumpjack` (an option the program does not know is ignored without a word). The page for the browser has to be built too before a change goes in: its compiler is stricter about missing includes than the others.

`meshoptimizer/` is by Arseny Kapoulkine, MIT licence, see the file in there.
