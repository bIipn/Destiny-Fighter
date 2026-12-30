# Headlights: how the parts fit together

The demo is built by several people at once. This page is the agreement between the parts. If something here is wrong, say so; don't quietly build something else.

Read first: `../docs/demo/headlights-design.md` (what the player gets) and scenes 0.4 to 0.6 in `../docs/story/script/00-prologue-payday.md`.

## House rules
- **Own your folder.** Only change files in the folders you were given. Need a change elsewhere? Report it.
- **Never run git commands that change anything.** The lead does all commits.
- C++20, no exceptions, no run-time type info, no global constructors that do real work, no file writes while playing. Everything must also compile with clang for the PS5.
- Shaders: GLSL that works in both 3.30 core and ES 3.00. No geometry shaders, no texture buffers, no 1D textures.
- Assets in `assets/` are what ships. Keep them lean: the whole folder should stay under about 100 MB. No source files (.blend, .tga, .fbx, .wav masters) in the repository.
- Everything we ship must be ours or under a licence that allows commercial use (MIT, Apache, BSD, CC0, CC BY, OFL). Keep the licence line and where it came from.
- No real brands, logos, leagues or people. No song you could name.
- Comments and file names in plain English. Neat code: small files, clear names, no leftovers.

## Units and directions
Metres, seconds, kilograms. Y is up, right-handed. People face **+Z**. Yaw 0 faces +Z; positive yaw turns toward +X. The fight circle is centred on the origin with the ground at y = 0. Quaternions are (x, y, z, w).

## Tools
`dfpack` (convert), `dfview` (preview pictures), `tools/dfio.py` (read and write meshes and clips from Python). The option lists are at the top of `tools/dfpack/dfpack.cpp` and `tools/dfview/dfview.cpp`.

## People
One skeleton for everybody: 81 bones in the order of `kBoneNames` in `src/asset/formats.cpp` (the same order as `BONES` in `dfio.py`). Clips drive the first 53; the 28 face bones stay at rest and faces move with shapes.

`assets/characters/<name>.dfm`, textures `assets/characters/<name>_*.jpg|png`, materials in `assets/materials/characters.txt`.

| Name | Who | Height |
|---|---|---|
| `boone` | the hero | 1.83 m, skeleton frozen by `tools/characters/boone.shape` at scale 1.005 |
| `truck` | the opponent | 1.98 m with beanie, skeleton frozen by `tools/characters/truck.shape` at scale 1.085 |
| `lonnie`, `strother`, `wyatt`, `ofelia` | named cast | see the bible |
| `crowd01` … `crowd14` | the lot (at least four women) | mixed |

- Vertex colour: red = baked shade, green = hands, blue = head, alpha = jiggle (255 = none, lower = softer: Truck's belly and beard).
- Materials are named `<name>_body`, `<name>_head`, `<name>_hair` (cut-out), and anything extra like `strother_hat`.
- Normal maps: green points **up** the picture. ORM maps: red = occlusion, green = roughness, blue = metal, except on people (`flags=char`), where blue = bare skin.
- Named cast carry face shapes: all 15 `AA_VI_*` mouth shapes, plus `AK_01`–`05`, `07`–`10`, `19`–`22`, `25`, `28`–`31`, `34`–`37`, `44`–`51` (full names in `dfview` or the facial files). The crowd carries none.

## Clips
`assets/anim/<folder>/<clip>.dfa`. 30 fps is fine for slow things, 60 for anything with a hit in it. Fists are real fists: fingers curled, thumb across. Loops meet cleanly.

**On the feet** (`boone/`, `truck/`, `crowd/`, `scene/`): the character stands on the origin and the opponent is straight ahead at +Z. A fighter's hips are turned (left foot forward for both), but the *fight* is along +Z: straight punches travel along +Z. Travel is separated into the root track (`dfpack --root`); the game supplies its own travel for attacks. The feet need to be believable, not perfect: the game plants them with IK. Every fight clip starts and ends in (or a short blend from) that fighter's `stance`.

Events are times in seconds: `hit` = the moment of contact, `tell` = the back foot digs in, `step` = a foot lands, `slap`, `land`.

**Together** (`pair/<clip>_b.dfa` for Boone and `pair/<clip>_t.dfa` for Truck): 60 fps, both exactly the same length, no root track; positions are relative to the shared anchor described in `src/fight/fight.h`, which also fixes every length and distance. Each clip starts on the last frame of whatever comes before it and ends on the first frame of what comes next, allowing for the anchor moving.

### Clip list
| Folder | Clips |
|---|---|
| `boone/` | `stance` (loop, 4–6 s, alive but small), `stance_tired` (loop), `guard` (loop), `jab`, `right`, `slip_l`, `slip_r`, `slip_b`, `guard_hit`, `hit_l`, `hit_r`, `hit_f`, `hit_heavy_l`, `hit_heavy_r`, `stagger`, `hit_body`, `shoved`, `ko_back`, `ko_front` |
| `truck/` | `stance` (loop), `stance_tired` (loop), `stalk` (loop, walking in with weight), `paw`, `hook`, `wide_right` (`tell`, then `hit`), `wide_right_miss` (same start, then he overbalances), `laugh`, `winded`, `hit_l`, `hit_r`, `hit_f`, `hit_heavy_l`, `hit_heavy_r`, `stagger`, `hit_body`, `shoved`, `ko_back`, `ko_front` |
| `pair/` | `shot` (`land`), `stuff`, `choke_loop`, `choke_out`, `choke_finish`, `clinch_in`, `clinch_loop`, `clinch_out`, `mount_loop`, `rest_loop`, `elbow_l`, `elbow_r` (`hit`), `buck_l`, `buck_r`, `save_l`, `save_r`, `thrown_l`, `thrown_r`, `getup_l`, `getup_r`, `tap_loop` (`slap` ×4), `release`, `late` (`hit`), `ko_ground`, `help_up` (a scene: 5–6 s), `help_refused` (a scene: he knocks the hand away) |
| `crowd/` | loops, 4–10 s each, different enough that forty people never look like one person: `idle_1`–`6`, `talk_1`–`3`, `cheer_1`–`6`, `clap_1`–`2`, `fistpump_1`–`2`, `phone_1`, `drink_1`, `wince_1`–`2` (one-shot, 1.5 s: the whole lot goes "ohhh"), `shove_1` (one-shot, both hands), `sit_1`–`3` (on a hood or bed rail, about 0.95 m up), `f_idle_1`–`3`, `f_cheer_1`–`3`, `f_clap_1`, `f_sit_1` |
| `scene/` | `lonnie_hype_1`–`4` (big gestures to a crowd), `lonnie_talk_1`–`3` (close, fast hands), `lonnie_listen`, `lonnie_tape` (loop, wrapping a hand in front of him), `lonnie_count` (loop, counting bills at hood height), `lonnie_snap` (snaps his fingers once), `boone_sit_tape` (loop, sitting 0.45 m up, hands held out), `boone_sit_ice` (loop, sitting 0.6 m up, a hand to his cheek), `boone_stand` (loop, still), `boone_walk` (loop), `boone_rise` (from `boone_sit_tape` to standing), `truck_stand` (loop, arms loose, big), `truck_hairtie` (rolls something on his right wrist, then fists up), `truck_sit_phone` (loop, sitting 0.75 m up), `strother_seeds` (loop, sitting 0.8 m up, hand to mouth, drops shells), `strother_stop` (hand halfway to his mouth, stops, 3 s), `wyatt_talk`, `wyatt_nod`, `ofelia_talk`, `ofelia_hold` (hand out for the money), `ofelia_arms` (loop, arms folded) |

`assets/anim/clips.txt` lists every clip, one path per line, so nothing has to read a directory.

## The place
Models are `.dfm` files in `assets/env/`, materials in `assets/materials/env.txt`, placement in `assets/env/scene.txt`:

```
mesh  <name> <file.dfm>                               a model
put   <name> x y z yawdeg [scale=1] [tint=r,g,b]       one copy
truck <name> x y z yawdeg tint=r,g,b lamp=warm|white|led power=1.0      a pickup in the ring; the game gives it headlights
lamp  <name> x y z                                    where that model's left headlight is, in the model's own space (the right one mirrors it)
seat  stand|hood|bed|roof|tailgate x y z yawdeg       somewhere a spectator can be
mark  <name> x y z yawdeg                             a staging mark
glow  x y z r g b radius                              a small light with no shadow: neon, a bulb, a phone
flare x y z                                           where the flame burns
```

- Twenty pickups sit nose-in around the circle, bumpers about 7 to 8.5 m from the middle, headlights about 0.9 m up. Pickups face the middle: a pickup model points its nose along its own +Z.
- Spectators stand in the gaps and between bumpers, 5.2 to 6.6 m out, and never fully block a headlight.
- Marks: `boone_start` (0, 0, −1.6), `truck_start` (0, 0, 1.6), `cooler` (Boone sits here to be taped), `tape` (Lonnie faces the cooler), `bumper` (Lonnie stands on it to hype), `ofelia`, `wyatt`, `strother` (his tailgate, outside the light but visible through a gap), `driver` (the man by Strother's door), `corner_boone`, `corner_lonnie`, `corner_truck`, `payoff_lonnie`, `payoff_boone` (Lonnie's water truck, later that night), `payoff_truck` (Truck's own tailgate), `kid` (icehouse roof).

## Sound
`assets/audio/voice.txt` is the one list of lines. `assets/audio/sounds.txt` lists every sound:

```
<name> file1.ogg [file2.ogg ...] gain=1.0 near=2 far=40 [focus] [loop] [vary=0.06]
```

`focus` sounds survive the Read. Names the game will ask for:

| Kind | Names |
|---|---|
| Fight | `punch_light`, `punch_heavy`, `punch_body`, `punch_guard`, `elbow`, `swing_light`, `swing_heavy`, `crunch` (focus; the tell), `step`, `step_heavy`, `scuff`, `cloth`, `grab`, `bodyfall`, `bodyfall_heavy`, `slap_gravel`, `spit`, `shove`, `hood_dent` |
| Bodies | `breath_calm` (loop, focus), `breath_hard` (loop, focus), `breath_truck` (loop, focus), `grunt_boone`, `effort_boone`, `hurt_boone`, `grunt_truck`, `effort_truck`, `hurt_truck`, `choke_boone`, `heart` (loop, focus), `ring` (ears ringing after a big shot) |
| The lot | `crowd_murmur`, `crowd_excited`, `crowd_roar` (loops), `crowd_ooh`, `crowd_cheer`, `crowd_laugh`, `crowd_boo`, `crowd_gasp`, `whistle`, `truck_horn`, `money` |
| The place | `night` (loop: insects, wind, far highway), `flare` (loop: a low far-off burn), `neon` (loop), `engine_idle` (loop), `engine_leave`, `tire_gravel`, `bell` (a rooster alarm on a phone), `seed_crack`, `can_open`, `ice`, `tape_rip`, `window_down`, `window_up`, `finger_snap`, `phone_beep` |
| Interface | `ui_move`, `ui_pick`, `ui_back`, `read_in`, `read_out`, `failed`, `payday` |
| Music | `conjunto_phone` (loop, as heard from a phone in a plastic cup), `title_theme` (loop, 60–90 s), `win_theme` |

## Skeleton for a character's day
The simulation (`src/fight/`) decides what happens. The animation layer (`src/game/`) shows it. The renderer (`src/gfx/`) lights it. Sound (`src/audio/`) follows the events in `fight.h`. None of them reach into each other.
