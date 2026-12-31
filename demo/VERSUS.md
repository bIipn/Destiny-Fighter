# Versus: how the parts fit together

Two people on one couch, two controllers, any two fighters. One person against the computer works too, and that is what a phone gets. Story stays what it is; both start from the main menu.

This page adds to `CONTRACTS.md` (units, folders, house rules, file formats: read it first). The rules' interface is `src/fight/versus.h` with `src/fight/bout.h`; if this page and those files disagree, the files win.

What it should feel like: you hand a friend the other controller and both of you are laughing within a minute. Easy to start (two hands, a kick, a takedown, a guard), more in it the longer you play (combinations, slips, counters, signature moves). Every fighter has a fair chance against every other. The people look like people you would want to be; the creatures are where it goes wild.

## Fighters
First names only, in every file of this repository. (The console build may show other names from `assets/private/names.txt`, which git ignores.)

| id | Shown as | Height, weight | Look | Style | Signature move |
|---|---|---|---|---|---|
| `everett` | EVERETT | 1.73 m, 84 kg | all muscle: thick neck, big shoulders, chest and arms; brown hair, full beard; orange shorts | Power wrestler: the best takedowns, heavy hooks, a little slow | HAY BALE: grabs you, lifts you over his hip and slams you |
| `nathan` | NATHAN | 1.80 m, 73 kg | long thin arms and legs and a round belly; black hair, goatee and moustache; green shorts | Long-range brawler: longest jab, big overhand, knees in the clinch | LAST CALL: a huge looping right hand from way back |
| `jonathan` | JONATHAN | 1.73 m, 70 kg | compact and athletic; black hair, a proud, thick moustache; oxblood shorts with a cream stripe | Pressure boxer: walks you down, hooks to the body, long combinations | LA CUENTA: left hook to the liver, then the same hand upstairs |
| `billy` | BILLY | 1.57 m, 57 kg | small, quick, wiry; straight black hair, clean-shaven; blue shorts | Counter-puncher: quickest feet and hands, slips and answers | NOW YOU DON'T: goes under and comes up with three |
| `boone` | BOONE | 1.83 m, 84 kg | as in the story | Wrestler with a jab | THE DOUBLE: a double-leg nobody stuffs |
| `truck` | TRUCK | 1.98 m, 127 kg | as in the story | Slugger: slow, hits hardest, takes the most | THE MAILBOX: the wide right |
| `tizon` | TIZÓN | 2.10 m, 320 kg | a giant that climbed out of a flare pit: burnt mesquite and slag, char black and ash grey, with embers glowing in every crack and brighter when it is angry. Broken steer horns, a scorched leather apron, a rig chain for a belt | Brute | PIT FIRE: both fists into the ground, and it shakes |
| `thicket` | BIG THICKET | 2.08 m, 270 kg | the wild man of the East Texas woods: hunched, a crest on the skull, a flat dark ape's face under a heavy brow, arms to the knees; a coat of bark brown and smoke grey with green moss, twigs and a bird's nest in it | Grappler | TIMBER: lifts you overhead and throws you |
| `chupa` | CHUPACABRA | 1.68 m, 55 kg | the goat-sucker of ranch stories: hairless, slate-blue hide, a row of spines down the back, big amber eyes, needle teeth, long fingers | Ambusher | NIGHT POUNCE: a leap from three metres away |
| `sabine` | SABINE JACK | 1.95 m, 220 kg | an old river alligator who learned to stand: long scarred snout, pale belly, a back like a road of broken stone with duckweed on it, a heavy tail, a trotline rope round the middle with rusty hooks and lost lures in it | Swamp wrestler | TAIL SWEEP: spins and takes your legs away |
| `lechuza` | LA LECHUZA | 1.75 m, 64 kg | the witch owl of South Texas: pale heart-shaped face, black eyes, feathers like a cloak, wings for arms with hands at the bend, talons | Diver | NO MOON: a silent swoop, talons first |
| `jack` | JACKALOPE | 1.80 m, 86 kg | a jackrabbit the size of a man, with antlers, a torn ear and a boxer's nose | Kicker | BOTH BARRELS: both back feet at once |
| `pumpjack` | PUMPJACK | 2.10 m, 860 kg | built out of oilfield scrap: a pump jack's horse head for a head, work lamps for eyes, piston arms, rust and faded yellow paint | Machine | FULL STROKE: one slow punch, straight through a guard |
| `marfa` | MARFA | 1.85 m, unknown | what is behind the lights over the desert: thin, tall, see-through skin, five small lights drifting inside | Trickster | LIGHTS OUT: gone, and then behind you |

All creatures are our own designs. None may look or sound like a character from a film, a comic or another game: if somebody could name one, change it.

## Controls
| Button | On the feet | In the clinch | On top | Underneath | Held by the neck | Knocked down |
|---|---|---|---|---|---|---|
| Left stick | move | push him about | lean against his bucks | choose the side to throw him | | |
| Square | left hand: jab. Stick at him: hook. L2: to the body | short left | left | | | |
| Triangle | right hand: straight. Stick at him: overhand. L2: to the body. Out of a slip: uppercut | short right | right | | | |
| R1 | low kick. Stick at him: high. L2: to the body | knee | | | | |
| Cross | takedown; clinch when chest to chest; **sprawl** when he shoots | slam him | lie heavy | buck | peel his hands (mash) | get up (mash) |
| Circle, or the right stick | slip, where the stick points | break | get up | | | |
| R2 (hold) | guard | | | cover up | | |
| L1 | signature move, when the bar is full | | | | | |

## Balance
How often the fighter in the row beats the one in the column, in percent; a draw counts half. Two computers play, both at the same good level (a mix of skill 0.5, 0.75 and 1), 240 fights a pair, so luck alone moves a number by about 3. "mashing" is the same fighter against everybody else when two people just press whatever they like.

|  | everett | nathan | jonathan | billy | boone | truck | tizon | thicket | chupa | sabine | lechuza | jack | pumpjack | marfa | all | mashing |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| **everett** | | 53 | 55 | 58 | 52 | 58 | 55 | 51 | 52 | 55 | 53 | 52 | 47 | 50 | **53** | 50 |
| **nathan** | 47 | | 56 | 52 | 54 | 52 | 50 | 52 | 47 | 50 | 59 | 60 | 49 | 60 | **53** | 52 |
| **jonathan** | 45 | 44 | | 49 | 46 | 55 | 50 | 48 | 56 | 57 | 41 | 42 | 60 | 43 | **49** | 51 |
| **billy** | 42 | 48 | 51 | | 47 | 38 | 44 | 44 | 54 | 53 | 46 | 45 | 48 | 47 | **47** | 48 |
| **boone** | 48 | 46 | 54 | 53 | | 47 | 49 | 53 | 55 | 52 | 51 | 57 | 48 | 54 | **51** | 47 |
| **truck** | 42 | 48 | 45 | 62 | 53 | | 46 | 48 | 47 | 53 | 56 | 52 | 48 | 51 | **50** | 52 |
| **tizon** | 45 | 50 | 50 | 56 | 51 | 54 | | 51 | 48 | 54 | 51 | 43 | 54 | 49 | **50** | 53 |
| **thicket** | 49 | 48 | 52 | 56 | 47 | 52 | 49 | | 48 | 51 | 50 | 54 | 48 | 52 | **50** | 49 |
| **chupa** | 48 | 53 | 44 | 46 | 45 | 53 | 52 | 52 | | 60 | 48 | 55 | 54 | 54 | **51** | 49 |
| **sabine** | 45 | 50 | 43 | 47 | 48 | 47 | 46 | 49 | 40 | | 43 | 43 | 47 | 44 | **46** | 53 |
| **lechuza** | 47 | 41 | 59 | 54 | 49 | 44 | 49 | 50 | 52 | 57 | | 48 | 56 | 44 | **50** | 46 |
| **jack** | 48 | 40 | 58 | 55 | 43 | 48 | 57 | 46 | 45 | 57 | 52 | | 64 | 52 | **51** | 49 |
| **pumpjack** | 53 | 51 | 40 | 52 | 52 | 52 | 46 | 52 | 46 | 53 | 44 | 36 | | 51 | **48** | 49 |
| **marfa** | 50 | 40 | 57 | 53 | 46 | 49 | 51 | 48 | 46 | 56 | 56 | 48 | 49 | | **50** | 51 |

- The table: `versus_fight_balance --table 240` (some minutes). `versus_fight_balance` alone takes about a minute and says which goal is missed: how even it is, how fights end, how far somebody with only one trick gets.
- What makes a fighter himself are his numbers in `src/fight/versus_styles.cpp`. After a change there, or to a clip's length: `versus_fight_balance --trim src/fight/versus_styles.cpp`, build, and look again. It only touches `trim` (how strong he is over all) and `EDGE` (what is left between two styles: a few percent more or less damage for that one pair).
- `TAKES` in `src/fight/versus_tuning.h` is the one number for longer or shorter fights.
- `versus_fight_test` plays 1500 fights and checks every step: no jumps, nobody stuck, no button lost, every signature move can be stopped. `versus_fight_watch everett billy 5 0.5` tells one fight in words; add `--mash` for two people mashing.

## Folders
| Part | Folder |
|---|---|
| Rules, computer opponent, balance | `src/fight/versus*`, `tests/versus*` |
| The people | `assets/characters/`, `tools/characters/`, materials in `assets/materials/fighters.txt` |
| Creatures | `assets/characters/`, `tools/creatures/`, materials in `assets/materials/creatures.txt` |
| Moves | `assets/anim/vs/`, `assets/anim/<fighter id>/`, `tools/anim/` |
| Moves for two, and making any two bodies fit | `assets/anim/pair/`, `tools/grapple/`, `src/game/pairfit.*` |
| Sound | `assets/audio/`, `tools/audio/` |
| Second controller on the console | `platform/ps5/` |
| Menus, screens, camera, everything that ties it together | the lead: `src/game/`, `src/gfx/` |

## Models
Same as `CONTRACTS.md`: one skeleton of 81 bones in the usual order, `.dfm`, vertex colours, ORM maps. On top of that:

- **Bone directions stay Boone's.** Only lengths and positions change: `bind_rot` of every body bone must equal `boone.dfm`'s, so that every clip plays on everybody. Rest pose as Boone's. Stand on y = 0, face +Z.
- **Loose parts** (tail, long ears, moustache tips, chains, a loose strap): use the face bones (index 53 to 80), which no clip drives and creatures do not need. Hang them where you like (any earlier bone as parent) and describe them in `assets/characters/<id>.rig`, one line each:
  `chain <name> <bone> <bone> ... stiff=0.5 damp=0.4 heavy=1.0 reach=60`
  First bone nearest the body. The game swings them: `stiff` pulls them back to the rest pose (0 limp, 1 a rod), `heavy` is how much gravity they feel, `reach` the most degrees one joint may bend.
- **Faces:** shapes with the names people have (`AK_25_JawOpen`, `AK_09_EyeBlinkLeft`, `AK_10_EyeBlinkRight`, `AK_01_BrowDownLeft`, …; the full list is in any named person's `.dfm`). The more of them, the more alive. For a creature at least: jaw open, both blinks, brows down, a snarl (`AK_50_NoseSneerLeft`, `AK_51_NoseSneerRight`), mouth smile. The game drives them by the same names.
- **Glow:** `emissive=<file.jpg> glowk=6` on a character's material makes the bright parts of that picture shine by themselves (embers, lamps, lights under the skin). Black everywhere else. The game can pulse it.
- **Budget:** 25 to 45 thousand triangles each; 2048 px for skin that fills the screen, 1024 px for the rest; at most 5 materials; about 5 MB a fighter on disk.
- The phone version is made from these files by `tools/phone/build.sh`.

## Clips
A fighter looks for a clip in this order: `<id>/` , `vs/`, then `boone/` (people and light creatures) or `truck/` (truck, tizon, thicket, sabine, pumpjack). So one common set serves everybody, and anything special goes into the fighter's own folder. 60 fps, events in seconds.

**Common, `vs/`** (made on Boone's body; start and end in `boone/stance`): `hook`, `overhand`, `upper`, `body_l`, `body_r`, `low_kick`, `body_kick`, `high_kick` (each with a `hit` event; the game stretches them so that it falls on the right frame), `hit_leg` (36 frames), `fall_back`, `fall_front` (72 frames, from the stance to lying still), `lie_back`, `lie_front` (loops, 3 s: groggy, trying to lift his head), `rise_back`, `rise_front` (66 frames, up to the stance), `win_1` to `win_4` (3 to 5 s, the end can be held). The jab and the straight right are Boone's.
**Every fighter, `<id>/`**: `stance` (loop, 3 to 6 s: this is his character), `walk` (loop, coming forward), `taunt` (2 to 3 s, for the fighter screen), `win` (3 to 5 s), `sig` (the signature; events `hit`, `hit2`, `hit3` as many as it has).
**For two, `pair/`**: as for Headlights (`_b` is the man who attacks or is on top, `_t` the other), plus `knee_l`, `knee_r` (34 frames, `hit` on frame 14, start and end in `clinch_loop`), `slam` (96 frames, `land` on frame 58, from `clinch_loop` to `mount_loop` with the anchor moved 0.60 m on). The two signatures that grab: `everett/sig_b`, `everett/sig_t`, `thicket/sig_b`, `thicket/sig_t` (numbers in `versus_styles.cpp`).

## Sounds
| Kind | Names |
|---|---|
| Blows | `kick_leg`, `kick_body`, `kick_head`, `knee`, `slam` |
| Each fighter `<id>` | `grunt_<id>`, `effort_<id>`, `hurt_<id>`, `breath_<id>` (loop), `taunt_<id>` (for the fighter screen: a laugh, a roar, a hoot), `win_<id>`, `sig_<id>` (what his signature move sounds like as it comes) |
| The lot | `crowd_down` (somebody hits the ground), `crowd_count` (counting along) |
| Interface | `heat_ready`, `combo`, `versus_theme` (loop, for the fighter screen), `versus_sting` (the two of them face to face), `versus_win` |

Lonnie calls the fights (lines in `voice.txt`, speaker `lonnie`): `vs_name_<id>`, `vs_versus`, `vs_round_1` to `vs_round_3`, `vs_fight` (group, a few versions), `vs_count_1` to `vs_count_10`, `vs_up` (group: he beat the count), `vs_ko` (group), `vs_tap` (group), `vs_decision`, `vs_draw`, `vs_wins` (group, after the name), `vs_break` (group: back on your feet), `vs_combo` (group), `vs_sig` (group).
